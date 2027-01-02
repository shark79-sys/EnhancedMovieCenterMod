# All movies in all folders, for "Continue watching" and the search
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
# The folders are read in a thread of their own, the list never waits for them. After the
# first time only folders whose time has changed are read again.

import os
from math import ceil
from struct import iter_unpack
from threading import Lock, Thread
from time import mktime, strptime, time
from traceback import print_exc
from unicodedata import combining, normalize

from Components.config import config
from enigma import ePythonMessagePump

from .CommonSupport import extBlu, extIfo, extMedia, extTS, extVideo
from .EMCMetaCache import META_DESCRIPTION, META_LENGTH, META_NAME, nameFromFilename, readMeta
from .EMCMountPoints import mountPoints
from .EMCSeries import episodeOf, episodeOrder, episodeTitle, isSeries, seriesKey

# The last part of the path of the folders that do not exist on the disk
CONTINUE = "Continue Watching"
SEARCH = "Search Results"
LATEST = "Latest Recordings"
SERIES = ".emcseries"	# behind the name of the series

CUT_LAST, CUT_LENGTH = 3, 5
READ_AGAIN = 900		# seconds, some file systems do not update the time of a folder
SETTLE = 3				# seconds, a folder that was changed a moment ago may change again within the same time stamp
LETTERS = str.maketrans({"ø": "o", "đ": "d", "ł": "l", "æ": "ae", "œ": "oe", "ı": "i", "ð": "d", "þ": "th"})
UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"})


def sortKey(text):
	"""For sorting and searching: small letters without accents, so that "Ä" is next to "A"."""
	if text.isascii():
		return text.lower()
	return "".join(c for c in normalize("NFKD", text.casefold().translate(LETTERS)) if not combining(c))


def searchKey(title):
	"""A title can be found with "ü", "u" and "ue"."""
	key = sortKey(title)
	other = sortKey(normalize("NFC", title).casefold().translate(UMLAUTS))
	return key if other == key else key + "\n" + other


def isVirtual(path, *names):
	"""Whether this is one of the folders that do not exist on the disk."""
	if not path:
		return False
	name = os.path.basename(path)
	name = SERIES if name.endswith(SERIES) else name
	return name in (names or (CONTINUE, SEARCH, LATEST, SERIES)) and not os.path.isdir(path)


def folderOnDisk(path):
	"""The episodes of a series are in the folder where the series is shown."""
	return os.path.dirname(path) if isVirtual(path, SERIES) else path


class Folder:
	def __init__(self, path):
		self.path = path		# as it is shown, the library knows the folders by their real path
		self.time, self.read = None, 0
		self.dirs = []			# (path, real path)
		self.movies = []		# (path, name, extension), like the lists of the MovieCenter
		self.names = set()		# the files next to the movies
		self.titles = {}		# {path: (title, key, Episode or None)}
		self.dates = {}			# {path: time of the recording or of the file}
		self.other = False		# there is something else to play, music for example


class EMCLibrary:
	def __init__(self):
		self.folders = {}
		self.cuts = {}			# {path of the movie: (time and size of the cut file, last position, length)}
		self.started = []		# (path, name, extension, title, seconds left, time when it was played, date), the last played first
		self.contents = {}		# {path of a folder: ([(title, seconds left: 0 if watched, None if not begun, date)], folders, other files)}
		self.left = {}			# {path of a movie: seconds left, 0 if watched, None if not begun}
		self.episodes = {}		# {path of a movie: Episode}, only with a known number
		self.series = {}		# {key of the series: [(season, number, path, name, extension)]}
		self.loose = []			# [(key, folder, name, paths, enough for a folder)] of the series without a folder of their own
		self.looseRead = 0		# how often this was looked up
		self.seriesFolders = set()		# the keys of all folder names
		self.latest = None		# number of the latest recordings
		self.ready = False		# the folders were read at least once
		self.text, self.hits = "", []
		self.lastText, self.found = "", False
		self.listeners = []		# called with True when a search has ended, otherwise with False
		self.lock = Lock()
		self.running, self.wanted, self.wantedText = False, False, None
		self.pump = ePythonMessagePump()
		self.pump.recv_msg.get().append(self.finished)
		self.result = None
		self.errors = {}		# {part: last error}, for the error report

	# --- in the thread of Enigma2

	def update(self, roots, skip, text=None):
		"""Reads what is new. With a text it is searched afterwards.
		skip(path, searching): a function that tells which folders are left out."""
		with self.lock:
			self.roots, self.skip, self.wanted = list(dict.fromkeys(roots)), skip, True
			if text is not None:
				self.wantedText = text
			if self.running:
				return
			self.running = True
		Thread(target=self.run, name="EMCLibrary", daemon=True).start()

	def cancelSearch(self):
		with self.lock:
			self.wantedText = None

	def searching(self):
		return self.wantedText is not None

	def finished(self, _number):
		with self.lock:
			result, self.result = self.result, None
		if result is None:
			# Only the contents of the folders are new
			for listener in self.listeners[:]:
				listener(False)
			return
		self.started, self.latest, search = result
		self.ready = True
		if search:
			self.lastText, self.found = search[0], bool(search[1])
			if self.found:
				# Otherwise the last hits stay, they can still be in the list
				self.text, self.hits = search
		for listener in self.listeners[:]:
			listener(search is not None)

	def forget(self, paths):
		"""Movies that were renamed: their titles are read again."""
		for path in {os.path.realpath(os.path.dirname(path)) for path in paths}:
			self.folders.pop(path, None)

	def timeLeft(self, path):
		for entry in self.started:
			if entry[0] == path:
				return entry[4]
		return None

	# --- in the thread of the library

	def run(self):
		while True:
			with self.lock:
				if not self.wanted:
					self.running = False
					return
				self.wanted = False
				roots, skip, text = self.roots, self.skip, self.wantedText
			searching = text is not None
			folders = self.attempt("folders", lambda: self.readFolders(roots, skip, searching), self.folders)
			search = (text, self.attempt("search", lambda: self.search(folders, text), [])) if searching else None
			if searching:
				# The search looks into more folders than the rest
				folders = self.attempt("skip", lambda: {real: folder for real, folder in folders.items() if folder.path in roots or not skip(folder.path, False)}, folders)
			started = self.attempt("started", lambda: self.findStarted(folders), self.started)
			latest = self.attempt("latest", lambda: self.countLatest(folders), self.latest)
			with self.lock:
				if text is not None and self.wantedText != text:
					# Cancelled, or another text was entered meanwhile
					search = None
				if search:
					self.wantedText = None
				if self.result and not search:
					search = self.result[2]
				self.result = (started, latest, search)
			self.pump.send(0)
			# Afterwards, because the titles of all movies are needed for it
			if config.EMCMod.folder_preview.value or config.EMCMod.series_group.value:
				contents = self.attempt("contents", lambda: self.listContents(folders), None)
				if contents is not None:
					self.contents, self.left = contents
					self.pump.send(0)
			if config.EMCMod.next_episode.value != "off":
				self.episodes, self.series = self.attempt("episodes", lambda: self.findEpisodes(folders), (self.episodes, self.series))
			if config.EMCMod.series_sort.value != "off":
				self.loose = self.attempt("loose", lambda: self.findLoose(folders), [])
				self.looseRead += 1
				self.pump.send(0)

	def attempt(self, name, function, otherwise):
		"""An error in one part must not stop the others."""
		try:
			result = function()
			self.errors.pop(name, None)
			return result
		except Exception as err:
			self.errors[name] = f"{type(err).__name__}: {err}"
			print(f"[EMC] Library, {name}: {err}")
			print_exc()
			return otherwise

	def report(self):
		"""For the error report, without names."""
		folders = list(self.folders.values())
		yield f"folders: {len(folders)}, movies: {sum(len(folder.movies) for folder in folders)}, started: {len(self.started)}"
		yield f"last search: {len(self.hits) if self.found else 0} hits" if self.lastText else "last search: none"
		for name, error in self.errors.items():
			yield f"error, {name}: {error}"

	def readFolders(self, roots, skip, searching):
		trash = config.EMCMod.movie_trashcan_path.value and os.path.realpath(config.EMCMod.movie_trashcan_path.value)
		if trash and (os.path.realpath(config.EMCMod.movie_homepath.value) + "/").startswith(trash + "/"):
			trash = ""		# a wrong setting, this would be all movies
		automounts = mountPoints.hasAutomounts()
		todo, seen = [(root, os.path.realpath(root)) for root in roots], {}
		for path, real in todo:
			if real in seen or trash and (real + "/").startswith(trash + "/"):
				continue
			if path not in roots and skip(path, searching):
				continue
			if automounts and mountPoints.isIdleAutomount(real):
				continue		# not mounted only for this
			folder = self.readFolder(path, real)
			if folder:
				seen[real] = folder
				todo.extend(folder.dirs)
		self.folders = dict(seen)
		return seen

	def readFolder(self, path, real):
		try:
			changed = os.stat(path).st_mtime_ns
		except OSError:
			return None
		now = time()
		known = self.folders.get(real)
		if known and known.path == path and known.time == changed and 0 <= now - known.read < READ_AGAIN:
			return known
		folder = Folder(path)
		try:
			with os.scandir(path) as entries:
				for entry in entries:
					name = entry.name
					if name.startswith("."):
						continue
					ext = os.path.splitext(name)[1].lower()
					try:
						isDir = entry.is_dir()
					except OSError:
						continue
					if isDir:
						movie = self.discFolder(path, name)
						if movie:
							folder.movies.append(movie)
						else:
							folder.dirs.append((entry.path, os.path.realpath(entry.path) if entry.is_symlink() else real + "/" + name))
					elif ext in extVideo and ext not in extBlu and ext not in extIfo:
						folder.movies.append((entry.path, name, ext))
					elif ext in (".cuts", ".meta"):
						folder.names.add(name)
					if ext in extMedia and not isDir:
						folder.other = folder.other or ext not in extVideo or ext in extBlu or ext in extIfo
		except OSError as err:
			print(f"[EMC] Library: {err}")
			return None
		folder.time = changed if now - changed / 1e9 > SETTLE else None
		folder.read = now
		if known and known.path == path:
			# A .meta file that was written again has changed the time of the folder only if it is new
			folder.titles = {} if known.names != folder.names else known.titles
			if known.movies == folder.movies:
				folder.dates = known.dates
		return folder

	def discFolder(self, path, name):
		"""A folder with a DVD or Blu-ray is one movie."""
		base = f"{path}/{name}"
		if config.EMCMod.check_dvdstruct.value:
			for sub in ("", "/VIDEO_TS", "/DVD/VIDEO_TS"):
				if os.path.isfile(f"{base}{sub}/VIDEO_TS.IFO"):
					return base + sub, name, ".ifo"
		if config.EMCMod.check_blustruct.value:
			for sub in ("/BDMV", "/BRD/BDMV"):
				if os.path.isfile(f"{base}{sub}/index.bdmv"):
					return base + sub, name, ".bdmv"
		return None

	def titleOf(self, folder, movie):
		"""(title, search key, Episode or None)"""
		path, name, ext = movie
		known = folder.titles.get(path)
		if known is None:
			title, meta = "", None
			if ext in extTS:
				meta = readMeta(path) if name + ".meta" in folder.names else None
				title = meta and meta[META_NAME] or nameFromFilename(name)
			elif name + ".ts.meta" in folder.names:
				# The title that was entered with "Rename"
				meta = readMeta(path + ".ts")
				title = meta and meta[META_NAME]
			if not title or title == name:
				title = name if ext in (".ifo", ".bdmv") else os.path.splitext(name)[0]
				if " " not in title:
					title = title.replace("_", " ").replace(".", " ")
			elif title.lower().endswith(ext):
				title = title[:-len(ext)]
			known = folder.titles[path] = (title, searchKey(title.replace("_", " ").replace(".", " ")), episodeOf(title, meta and meta[META_DESCRIPTION] or ""))
		return known

	def search(self, folders, text):
		words = sortKey(text).split()
		hits = []
		if words:
			for folder in folders.values():
				for movie in folder.movies:
					key = self.titleOf(folder, movie)[1]
					if all(word in key for word in words):
						hits.append(movie)
		return hits

	def countLatest(self, folders):
		limit = int(config.EMCMod.latest_recordings_limit.value)
		if not config.EMCMod.latest_recordings.value:
			return None
		count, now = 0, time()
		home = os.path.realpath(config.EMCMod.movie_homepath.value)
		for path, folder in folders.items():
			if path != home and not path.startswith(home.rstrip("/") + "/"):
				continue
			for movie, _name, ext in folder.movies:
				if ext not in extTS:
					continue
				if limit != -1:
					try:
						if os.stat(movie).st_mtime < now - limit:
							continue
					except OSError:
						continue
				count += 1
		return count

	def readCuts(self, path):
		"""(time, last position, length) in seconds, or None."""
		try:
			st = os.stat(path + ".cuts")
			signature = (st.st_mtime_ns, st.st_size)
			known = self.cuts.get(path)
			if known and known[0] == signature:
				return st.st_mtime, known[1], known[2]
			with open(path + ".cuts", "rb") as cuts:
				data = cuts.read()
		except OSError:
			return None
		last = length = 0
		for pts, what in iter_unpack(">QI", data[:len(data) // 12 * 12]):
			if what == CUT_LAST:
				last = pts // 90000
			elif what == CUT_LENGTH:
				length = pts // 90000
		self.cuts[path] = (signature, last, length)
		return st.st_mtime, last, length

	def progressOf(self, folder, movie):
		"""(time, last position, length, percent), or None if the movie was never played."""
		path, name, ext = movie
		cuts = self.readCuts(path) if name + ".cuts" in folder.names else None
		if not cuts:
			return None
		played, last, length = cuts
		if last and not length and ext in extTS:
			meta = readMeta(path)
			length = meta and meta[META_LENGTH] // 90000
		# The same numbers as for the bar in the list: 98 % is the end, 90 minutes if the length is not known, rounded up
		length = length or 5400
		return played, last, length, min(100, ceil(last * 100 / (length * 0.98)))

	def dateOf(self, folder, movie):
		path, name, _ext = movie
		date = folder.dates.get(path)
		if date is None:
			try:
				# The name of a recording begins with its date
				date = mktime(strptime(name[:13], "%Y%m%d %H%M"))
			except (ValueError, OverflowError):
				try:
					date = os.stat(path).st_mtime
				except OSError:
					date = 0
			folder.dates[path] = date
		return date

	def listContents(self, folders):
		"""What is in the folders, for the text on the right. None if something else has to be done first."""
		begun, done = int(config.EMCMod.movie_watching_percent.value), int(config.EMCMod.movie_finished_percent.value)
		trash = config.EMCMod.movie_trashcan_path.value and os.path.realpath(config.EMCMod.movie_trashcan_path.value)
		contents, lefts = {}, {}
		for real, folder in folders.items():
			movies = []
			for movie in sorted(folder.movies, key=lambda movie: self.dateOf(folder, movie), reverse=True):
				if self.wanted:
					return None
				progress = self.progressOf(folder, movie)
				left = None		# not watched yet
				if progress and progress[3] >= max(begun, 1):
					left = 0 if progress[3] >= done else max(1, int(progress[2] - progress[1]))
				lefts[movie[0]] = left
				movies.append((self.titleOf(folder, movie)[0], left, self.dateOf(folder, movie)))
			dirs = sorted((os.path.basename(path) for path, where in folder.dirs if where != trash), key=sortKey)
			contents[folder.path] = contents[real] = (movies, dirs, folder.other)
		return contents, lefts

	def findEpisodes(self, folders):
		episodes, series = {}, {}
		for folder in folders.values():
			for movie in folder.movies:
				path, name, ext = movie
				episode = self.titleOf(folder, movie)[2]
				if episode and episode.number is not None:
					episodes[path] = episode
					series.setdefault(episode.key, []).append((episode.season, episode.number, path, name, ext))
		return episodes, series

	def findLoose(self, folders):
		"""Series with episodes that are not in a folder of their own, the same as the rows of the list."""
		loose = []
		home = os.path.realpath(config.EMCMod.movie_homepath.value)
		self.seriesFolders = {seriesKey(os.path.basename(real)) for real in folders}
		for real, folder in folders.items():
			names = [seriesKey(name) for name in real.split("/")[-2:]]
			series = {}
			for movie in folder.movies:
				if movie[2] in (".ifo", ".bdmv") or os.path.islink(movie[0]):
					continue
				episode = self.titleOf(folder, movie)[2]
				if episode and episode.key not in names:
					series.setdefault(episode.key, []).append((episodeOrder(episode, 0), movie[0], episode))
			for key, found in series.items():
				if len(found) == len(folder.movies) and real != home:
					continue		# a folder for this series with another name
				found.sort(key=lambda entry: entry[:2])
				loose.append((key, folder.path, found[0][2].name, [path for _order, path, _episode in found], isSeries([episode for _order, _path, episode in found])))
		return loose

	def nextEpisode(self, path):
		"""(path, name, extension, Episode) of the episode after this one, in all folders, or None."""
		episode = self.episodes.get(path)
		if not episode:
			return None
		folder = os.path.dirname(path)
		later = [entry for entry in self.series.get(episode.key, []) if entry[:2] > (episode.season, episode.number) and bool(entry[0]) == bool(episode.season)]
		# If it was recorded twice: the one in the same folder
		for _season, _number, path, name, ext in sorted(later, key=lambda entry: (entry[:2], os.path.dirname(entry[2]) != folder, entry[2])):
			if os.path.exists(path):
				return path, name, ext, self.episodes[path]
		return None

	def episodeName(self, path, episode):
		"""The title of the episode as the list shows it."""
		folder = self.folders.get(os.path.realpath(os.path.dirname(path)))
		known = folder and folder.titles.get(path)
		return episodeTitle(known[0], episode) if known else episode.title

	def findStarted(self, folders):
		if not config.EMCMod.continue_watching.value:
			return []
		oldest = time() - int(config.EMCMod.continue_days.value) * 86400
		begun, done = int(config.EMCMod.movie_watching_percent.value), int(config.EMCMod.movie_finished_percent.value)
		ignore = 10 if config.EMCMod.movie_ignore_firstcuts.value else 0
		started = []
		for folder in folders.values():
			for movie in folder.movies:
				path, name, ext = movie
				cuts = self.progressOf(folder, movie)
				if not cuts or cuts[1] <= ignore or cuts[0] < oldest:
					continue
				played, last, length, percent = cuts
				if percent < max(begun, 1) or percent >= done:
					continue
				started.append((path, name, ext, self.titleOf(folder, movie)[0], max(0, int(length - last)), played, self.dateOf(folder, movie)))
		return sorted(started, key=lambda entry: entry[5], reverse=True)


library = EMCLibrary()
