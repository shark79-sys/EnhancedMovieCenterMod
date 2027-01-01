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
# Only if the user has switched it on. A recording is moved when it has ended, and only into a
# folder that already exists, has the name of the series and is on the same disk. So nothing is
# copied. Recordings that were there before are never touched.

import json
import os
import re
from threading import Thread

import NavigationInstance
from Components.config import config
from enigma import ePythonMessagePump

from .CommonSupport import extTS
from .DelayedFunction import DelayedFunction
from .EMCMetaCache import META_DESCRIPTION, META_NAME, nameFromFilename, readMeta
from .EMCMountPoints import mountPoints
from .EMCSeries import episodeOf, seriesKey
from .EMCTasker import emcDebugOut
from .RecordingsControl import RecordEventObserver, getRecording

WAITING_FILE = "/etc/enigma2/emcmod-newepisodes.json"		# the box may be switched off right after a recording
AFTER_RECORDING = 60		# seconds, the image still writes the files next to the recording
AFTER_START = 120
TRY_AGAIN = 600				# the movie is being watched
DEPTH = 4


def findFolder(path, home, trash, episode):
	"""The one folder with the name of the series, or its folder for the season. None if there is none or more than one."""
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
	if len(found) != 1:
		return None
	target, dirs = next(iter(found.items()))
	if episode.season:
		seasons = [name for name in dirs if re.fullmatch(r"\D*0*%d" % episode.season, os.path.basename(name))]
		if len(seasons) == 1:
			target = seasons[0]
	return target


def moveRecording(path, target):
	"""All files of the recording or none."""
	folder, name = os.path.split(path)
	stem = os.path.splitext(name)[0] + "."
	names = [other for other in os.listdir(folder) if other.startswith(stem) and (other == name or os.path.splitext(other)[1].lower() not in extTS)]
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
		self.listeners = []		# called with [(old path, new path)]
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
		if self.waiting:
			self.later(AFTER_START)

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
		if not config.EMCMod.series_sort.value or timer.justplay or timer.state != timer.StateEnded:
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
		if not config.EMCMod.series_sort.value:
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
		if ready:
			self.busy = True
			home = config.EMCMod.movie_homepath.value
			trash = config.EMCMod.movie_trashcan_path.value
			Thread(target=self.run, args=(ready, home, trash and os.path.realpath(trash)), name="EMCSorter", daemon=True).start()

	def run(self, paths, home, trash):
		for path in paths:
			try:
				self.sortRecording(path, home, trash)
			except Exception as err:
				print(f"[EMC] Sorter: {type(err).__name__}: {err}")
		self.pump.send(0)

	def sortRecording(self, path, home, trash):
		if not os.path.isfile(path):
			return
		meta = readMeta(path)
		title = meta and meta[META_NAME] or nameFromFilename(os.path.basename(path))
		episode = episodeOf(title, meta and meta[META_DESCRIPTION] or "")
		if not episode or episode.key in [seriesKey(name) for name in os.path.dirname(path).split("/")[-2:]]:
			return
		target = findFolder(path, home, trash, episode)
		if target and moveRecording(path, target):
			self.moved.append((path, os.path.join(target, os.path.basename(path))))

	def finished(self, _number):
		self.busy = False
		moved, self.moved = self.moved, []
		if not moved:
			return
		from .MovieCenter import movieFileCache
		for old, new in moved:
			emcDebugOut(f"[EMC] Sorter: {old} -> {os.path.dirname(new)}")
			for path in (os.path.dirname(old), os.path.dirname(new)):
				movieFileCache.delPathFromCache(path)
				movieFileCache.delcacheCountSizeListEntriesOnFileOp(path)
		for listener in self.listeners[:]:
			listener(moved)


sorter = EpisodeSorter()
