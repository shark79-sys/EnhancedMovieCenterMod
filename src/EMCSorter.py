# Moves the new recordings of a series into the folder of this series
# Copyright (C) 2027 shark79
#
#	This program is free software: you can redistribute it and/or modify
#	it under the terms of the GNU General Public License as published by
#	the Free Software Foundation, either version 3 of the License, or
#	(at your option) any later version.
#
#	This program is distributed in the hope that it will be useful,
#	but WITHOUT ANY WARRANTY; without even the implied warranty of
#	MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#	GNU General Public License for more details.
#
#	For more information on the GNU General Public License see:
#	<http://www.gnu.org/licenses/>.
#
# Only if the user has said yes to the series, or has chosen "Automatic". A new recording is moved
# when it has ended, the others when the movie list is opened. The folder has the name of the series
# and is on the same disk, so nothing is copied. It is made next to the recordings if there is none.

import json
import os
import re
from threading import Thread

import NavigationInstance
from Components.config import config
from enigma import ePythonMessagePump

from .CommonSupport import extTS, extVideo
from .DelayedFunction import DelayedFunction
from .EMCMetaCache import META_DESCRIPTION, META_NAME, nameFromFilename, readMeta
from .EMCMountPoints import mountPoints
from .EMCSeries import episodeOf, seriesKey
from .EMCTasker import emcDebugOut
from .RecordingsControl import RecordEventObserver, getRecording

SERIES_FILE = "/etc/enigma2/emcmod-series.json"		# the answers: {"move": [keys], "leave": [keys]}
WAITING_FILE = "/etc/enigma2/emcmod-newepisodes.json"		# the box may be switched off right after a recording
AFTER_RECORDING = 60		# seconds, the image still writes the files next to the recording
AFTER_START = 120
TRY_AGAIN = 600				# the movie is being watched
DEPTH = 4


def findFolder(path, home, trash, episode):
	"""The folder with the name of the series, or its folder for the season. None if there is none.
	If there is more than one it has to be next to the recording, otherwise nobody knows which one is meant."""
	folder = os.path.dirname(path)
	device = os.stat(folder).st_dev
	found = {}
	todo = [(os.path.realpath(root), 0) for root in dict.fromkeys((home, folder)) if root]
	seen = set()
	for where, depth in todo:
		if where in seen or where == trash or mountPoints.isIdleAutomount(where):
			continue
		seen.add(where)
		try:
			if os.stat(where).st_dev != device:
				continue		# moving would be copying
			with os.scandir(where) as entries:
				dirs = [entry.path for entry in entries if not entry.name.startswith(".") and entry.is_dir(follow_symlinks=False)]
		except OSError:
			continue
		if depth and seriesKey(os.path.basename(where)) == episode.key:
			found[where] = dirs
		elif depth < DEPTH:
			todo.extend((name, depth + 1) for name in dirs)
	if len(found) > 1:
		found = {where: dirs for where, dirs in found.items() if os.path.dirname(where) == os.path.realpath(folder)}
		if len(found) != 1:
			raise FileExistsError("more than one folder for the series")
	if not found:
		return None
	target, dirs = next(iter(found.items()))
	if episode.season:
		seasons = [name for name in dirs if re.fullmatch(r"\D*0*%d" % episode.season, os.path.basename(name))]
		if len(seasons) == 1:
			target = seasons[0]
	return target


def makeFolder(path, name):
	"""The folder for a series, next to its recordings."""
	name = " ".join(re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", name).split()).strip(" .")
	if not name or len(name.encode()) > 200:
		return None
	target = os.path.join(os.path.dirname(path), name)
	os.mkdir(target)
	return target


def moveRecording(path, target):
	"""All files of the recording or none."""
	folder, name = os.path.split(path)
	stem = os.path.splitext(name)[0] + "."
	names = [other for other in os.listdir(folder) if other.startswith(stem)]
	# "Movie.2.mkv" and its files do not belong to "Movie.mkv"
	others = tuple(os.path.splitext(other)[0] + "." for other in names if other != name and os.path.splitext(other)[1].lower() in extVideo and os.path.splitext(other)[0] + "." != stem)
	names = [other for other in names if other == name or os.path.splitext(other)[1].lower() not in extVideo and not (others and other.startswith(others))]
	if name not in names or any(os.path.lexists(os.path.join(target, other)) for other in names):
		return False
	done = []
	try:
		for other in names:
			os.rename(os.path.join(folder, other), os.path.join(target, other))
			done.append(other)
	except OSError as err:
		print(f"[EMC] Sorter: {err}")
		for other in done:
			os.rename(os.path.join(target, other), os.path.join(folder, other))
		return False
	return True


class EpisodeSorter:
	def __init__(self):
		self.waiting = []
		self.moved = []
		self.failed = 0
		self.asked = False		# the user has just asked for it, so an error is told
		self.afterMovie = False		# the list is opened again after a movie, no questions then
		self.move, self.leave = set(), set()
		self.listeners = []		# called with [(old path, new path)] and the number of the recordings that could not be moved
		self.observer = self.timer = None
		self.busy = False
		self.pump = ePythonMessagePump()
		self.pump.recv_msg.get().append(self.finished)

	def start(self):
		self.observer = RecordEventObserver(self.recordingChanged)
		try:
			with open(WAITING_FILE, encoding="utf-8") as source:
				self.waiting = [path for path in json.load(source) if isinstance(path, str)]
		except (OSError, ValueError, TypeError):
			pass
		try:
			with open(SERIES_FILE, encoding="utf-8") as source:
				answers = json.load(source)
			self.move, self.leave = set(answers["move"]), set(answers["leave"])
		except (OSError, ValueError, TypeError, KeyError):
			pass
		if self.waiting:
			self.later(AFTER_START)

	def answer(self, key, move):
		"""The user has decided what to do with this series."""
		(self.move if move else self.leave).add(key)
		(self.leave if move else self.move).discard(key)
		try:
			with open(SERIES_FILE, "w", encoding="utf-8") as target:
				json.dump({"move": sorted(self.move), "leave": sorted(self.leave)}, target)
		except OSError as err:
			emcDebugOut(f"[EMC] Sorter: {err}")

	def question(self, loose):
		"""The first series nobody has decided about: (key, folder, name, paths, enough), or None."""
		if config.EMCMod.series_sort.value != "ask":
			return None
		return next((entry for entry in loose if entry[4] and entry[0] not in self.move and entry[0] not in self.leave), None)

	def sortSeries(self, loose, folders, asked=False):
		"""Moves the episodes that are already there, if the user wants that."""
		mode = config.EMCMod.series_sort.value
		if self.busy or mode == "off":
			return
		jobs = []
		for key, _folder, _name, paths, enough in loose:
			if (key in self.move or mode == "auto" and enough) and (enough or key in folders):
				if key not in self.move:
					self.answer(key, True)
				jobs += [(path, key, enough) for path in paths if not self.inUse(path)]
		self.startJobs(jobs, asked)

	def save(self):
		try:
			if self.waiting:
				with open(WAITING_FILE, "w", encoding="utf-8") as target:
					json.dump(self.waiting, target)
			elif os.path.exists(WAITING_FILE):
				os.remove(WAITING_FILE)
		except OSError as err:
			emcDebugOut(f"[EMC] Sorter: {err}")

	def later(self, seconds):
		if self.timer and self.timer.exists():
			self.timer.cancel()
		self.timer = DelayedFunction(seconds * 1000, self.sort)

	def recordingChanged(self, timer):
		if config.EMCMod.series_sort.value == "off" or timer.justplay or timer.state != timer.StateEnded:
			return
		path = getattr(timer, "Filename", None)
		if path and path + ".ts" not in self.waiting:
			self.waiting.append(path + ".ts")
			self.save()
			self.later(AFTER_RECORDING)

	def inUse(self, path):
		if getRecording(path):
			return True
		playing = NavigationInstance.instance.getCurrentlyPlayingServiceReference()
		return bool(playing) and playing.getPath() == path

	def sort(self):
		if config.EMCMod.series_sort.value == "off":
			self.waiting = []
			self.save()
			return
		if self.busy:
			self.later(AFTER_RECORDING)
			return
		ready = [path for path in self.waiting if not self.inUse(path)]
		self.waiting = [path for path in self.waiting if path not in ready]
		if self.waiting:
			self.later(TRY_AGAIN)
		self.save()
		self.startJobs([(path, None, False) for path in ready])

	def startJobs(self, jobs, asked=False):
		"""jobs: [(path, key of the series if it is known, whether a folder may be made)]"""
		if not jobs:
			return
		self.busy, self.asked, self.failed = True, asked, 0
		home = config.EMCMod.movie_homepath.value
		trash = config.EMCMod.movie_trashcan_path.value
		Thread(target=self.run, args=(jobs, home, trash and os.path.realpath(trash), config.EMCMod.series_sort.value), name="EMCSorter", daemon=True).start()

	def run(self, jobs, home, trash, mode):
		for path, key, create in jobs:
			try:
				done = self.sortRecording(path, key, create, home, trash, mode)
			except Exception as err:
				print(f"[EMC] Sorter: {type(err).__name__}: {err}")
				done = False
			if not done:
				self.failed += 1
		self.pump.send(0)

	def sortRecording(self, path, key, create, home, trash, mode):
		"""False if it should have been moved and was not."""
		if not os.path.isfile(path):
			return True
		ext = os.path.splitext(path)[1].lower()
		meta = readMeta(path) if ext in extTS else readMeta(path + ".ts")
		title = meta and meta[META_NAME] or nameFromFilename(os.path.basename(path))
		if title.lower().endswith(ext):
			title = title[:-len(ext)]
		episode = episodeOf(title, meta and meta[META_DESCRIPTION] or "")
		if not episode or key and episode.key != key or episode.key in [seriesKey(name) for name in os.path.dirname(path).split("/")[-2:]]:
			return True
		if not key and episode.key not in self.move and (mode != "auto" or episode.number is None):
			return True		# a new recording, and nobody has asked for it
		target = findFolder(path, home, trash, episode)
		made = not target and create
		if made:
			target = makeFolder(path, episode.name)
		if not target:
			return not create
		if moveRecording(path, target):
			self.moved.append((path, os.path.join(target, os.path.basename(path))))
			return True
		if made:
			os.rmdir(target)
		return False

	def finished(self, _number):
		self.busy = False
		moved, self.moved = self.moved, []
		failed, self.asked = self.failed if self.asked else 0, False
		if not moved and not failed:
			return
		from .MovieCenter import movieFileCache
		for old, new in moved:
			emcDebugOut(f"[EMC] Sorter: {old} -> {os.path.dirname(new)}")
			for path in (os.path.dirname(old), os.path.dirname(new)):
				movieFileCache.delPathFromCache(path)
				movieFileCache.delcacheCountSizeListEntriesOnFileOp(path)
		for listener in self.listeners[:]:
			listener(moved, failed)


sorter = EpisodeSorter()
