#
# Automatic cover download for the Enhanced Movie Center.
#
# Copyright (C) 2026 shark79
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
# One movie after the other is searched on themoviedb.org while the movie list is open. A cover is
# only taken if the title fits, and existing files are never overwritten. The search runs in a
# thread, everything else in the main thread of Enigma2.

from collections import deque
from difflib import SequenceMatcher
from json import dump, load
from os import remove, replace
from os.path import basename, exists, isfile, splitext
from re import findall, search, sub
from time import time
from unicodedata import combining, normalize

from twisted.internet import reactor
from twisted.internet.threads import deferToThread

from Components.config import config
from Components.Language import language

STATE_FILE = "/etc/enigma2/emcmod-autocover.json"
RETRY_DAYS = 14		# before a movie without a result is searched again
PAUSE = 1		# seconds between two movies
ERROR_PAUSE = 600		# seconds to wait when the server cannot be reached
SEARCH_URL = "https://api.themoviedb.org/3/search/multi"
IMAGE_URL = "https://image.tmdb.org/t/p/%s%s"
DEFAULT_KEY = bytes.fromhex("38373839636664336662616237646363663132363963336437643836376166666"[:-1]).decode()



def apiKey():
	"""The key for themoviedb.org: the one of the user, or the one that comes with EMC."""
	return config.EMCMod.imdb.tmdb_key.value.strip() or DEFAULT_KEY


GENRES = r"(?i)\s(Kom[oö]e?die|Trag[iö]e?kom[oö]e?die|Liebesfilm|Liebeskom[oö]e?die|Drama|Thriller|Krimi|Actionfilm|Horrorfilm|Western|Spielfilm|Fernsehfilm|TV-Film|Comedy)$"


def plain(text):
	"""Only lower case letters and digits, without accents, to compare titles."""
	text = normalize("NFKD", text.replace("ß", "ss").lower())
	return "".join(char for char in text if char.isalnum() and not combining(char))


def cleanTitle(title):
	"""(title, year) without what does not belong to the name of a movie."""
	found = search(r"\((19\d\d|20\d\d)\)", title)
	title = sub(r"\[[^\]]*\]|\([^)]*\)", " ", title)
	title = sub(r"(?i)\bS\d{1,2} ?E\d{1,3}\b.*", " ", title)
	title = title.replace("_ ", ": ").replace("_", " ")
	if " " not in title.strip():
		title = title.replace(".", " ")
	return sub(r"\s+", " ", title).strip(" -:.,"), int(found.group(1)) if found else 0


def searchTitles(title):
	"""The whole title first, then without a genre at the end, then the part before the subtitle, like the name of a series."""
	titles = [title]
	# File names like "Sommer in Rom Komoedie"
	short = sub(GENRES, "", title).strip(" -:.,")
	if short != title and len(plain(short)) > 3:
		titles.append(short)
	head = sub(r"(: | - | \u2013 ).*", "", title).strip()
	if head not in titles and len(plain(head)) > 3:
		titles.append(head)
	return titles


def yearFromMeta(stem, ext):
	"""Recordings often have a description like "Komoedie, D 2024"."""
	try:
		with open(stem + ext + ".meta", encoding="utf-8", errors="ignore") as source:
			years = findall(r"\b[A-Z][A-Za-z/]{0,20},? ?((?:19|20)\d\d)(?!\d)", source.read(4096).split("\n")[2])
			return int(years[0]) if years else 0
	except (OSError, IndexError):
		return 0


def bestMatch(results, title, year, exact):
	wanted = plain(title)
	matches = []
	for entry in results:
		if entry.get("media_type") not in ("movie", "tv") or not entry.get("poster_path"):
			continue
		names = [plain(entry.get(key) or "") for key in ("title", "name", "original_title", "original_name")]
		score = max((1.0 if name == wanted else 0 if exact or not name else SequenceMatcher(None, name, wanted).ratio()) for name in names)
		if score < 0.88:
			continue
		date = (entry.get("release_date") or entry.get("first_air_date") or "")[:4]
		sameYear = bool(year and date.isdigit() and abs(int(date) - year) <= 1)
		matches.append((sameYear, score, entry))
	# The server sorts by popularity, and max() keeps the first one of equal entries
	return max(matches, key=lambda x: x[:2])[2] if matches else None


def coverLanguages(first=None):
	"""The languages for the search, without doubles."""
	return list(dict.fromkeys(filter(None, (first, language.getLanguage()[:2], config.EMCMod.imdb.language.value, "en"))))


def searchMovies(text, lang):
	"""Movies and series with this name. Runs in a thread. Raises an exception on errors."""
	from requests import get  # Importing requests takes seconds on a slow receiver.
	answer = get(SEARCH_URL, params={"api_key": apiKey(), "query": text, "language": lang}, timeout=(5, 10))
	answer.raise_for_status()
	return [entry for entry in answer.json().get("results") or [] if entry.get("media_type") in ("movie", "tv") and entry.get("poster_path")]


def findCovers(title, languages, limit):
	"""Covers to choose from: list of (name, year, "movie" or "tv", path of the picture). Runs in a thread."""
	text, year = cleanTitle(title)
	covers = {}
	for name in searchTitles(text):
		if len(plain(name)) < 1:
			continue
		for lang in languages:
			for entry in searchMovies(name, lang):
				date = (entry.get("release_date") or entry.get("first_air_date") or "")[:4]
				covers.setdefault(entry["poster_path"], (entry.get("title") or entry.get("name") or "?", date, entry["media_type"], entry["poster_path"]))
			if limit and len(covers) >= limit:
				break
		if limit and len(covers) >= limit:
			break
	covers = list(covers.values())
	if year:
		covers.sort(key=lambda cover: cover[1] != str(year))
	return covers[:limit] if limit else covers


def loadPicture(picture, size):
	from requests import get  # Importing requests takes seconds on a slow receiver.
	answer = get(IMAGE_URL % (size, picture), timeout=(5, 15))
	answer.raise_for_status()
	return answer.content


def saveDescription(stem, text):
	if text and not exists(stem + ".txt"):
		with open(stem + ".txt", "w", encoding="utf-8") as output:
			output.write(text)


def fetchCover(title, path, languages, size, description=False):
	"""Runs in a thread. True: saved, False: nothing found. Raises an exception on errors."""
	stem, ext = splitext(path)
	target = stem + ".jpg"
	title, year = cleanTitle(title)
	if len(plain(title)) < 2:
		return False
	year = year or yearFromMeta(stem, ext)
	for number, text in enumerate(searchTitles(title)):
		for lang in languages:
			entry = bestMatch(searchMovies(text, lang), text, year if number == 0 else 0, number > 0)
			if entry:
				picture = loadPicture(entry["poster_path"], size)
				if not picture.startswith(b"\xff\xd8"):
					return False
				if exists(target):
					return False
				part = target + ".part"
				try:
					with open(part, "wb") as output:
						output.write(picture)
					replace(part, target)
				except OSError:
					if exists(part):
						remove(part)
					raise
				if description:
					saveDescription(stem, entry.get("overview"))
				print(f"[EMC] AutoCover: '{basename(path)}' -> '{entry.get('title') or entry.get('name')}'")
				return True
	return False


class AutoCover:
	def __init__(self):
		self.queue = deque()
		self.busy = None
		self.timer = None
		self.waitUntil = 0
		self.listener = None		# called with the path of a movie that got its cover
		self.state = None

	# --- what was searched already

	def loadState(self):
		if self.state is None:
			self.state = {"missing": {}, "blocked": []}
			try:
				with open(STATE_FILE, encoding="utf-8") as source:
					data = load(source)
				limit = time() - RETRY_DAYS * 86400
				self.state["missing"] = {key: when for key, when in data["missing"].items() if when > limit}
				self.state["blocked"] = list(data["blocked"])
			except (OSError, ValueError, KeyError, TypeError, AttributeError):
				pass
		return self.state

	def saveState(self):
		try:
			with open(STATE_FILE + ".part", "w", encoding="utf-8") as output:
				dump(self.state, output)
			replace(STATE_FILE + ".part", STATE_FILE)
		except OSError as err:
			print(f"[EMC] AutoCover: {err}")

	def block(self, coverPath):
		"""The user has deleted this cover, so it was a wrong one. Do not download it again."""
		stem = splitext(coverPath)[0]
		blocked = self.loadState()["blocked"]
		if stem not in blocked:
			blocked.append(stem)
			del blocked[:-1000]
			self.saveState()

	# --- the queue

	def isWanted(self, path, hasCover):
		state = self.loadState()
		stem = splitext(path)[0]
		return stem not in state["missing"] and stem not in state["blocked"] and isfile(path) and not hasCover(path)

	def request(self, movies, hasCover, first=False):
		"""movies: list of (title, path). hasCover: function that tells whether a movie has a cover."""
		self.hasCover = hasCover
		known = {path for title, path in self.queue}
		if first:
			for movie in movies:
				if movie[1] in known:
					self.queue.remove(next(x for x in self.queue if x[1] == movie[1]))
				if movie[1] != self.busy:
					self.queue.appendleft(movie)
		else:
			self.queue.extend(movie for movie in movies if movie[1] not in known and movie[1] != self.busy)
		if self.busy is None and self.timer is None:
			self.work()

	def stop(self):
		self.queue.clear()
		self.listener = None

	def work(self):
		self.timer = None
		while self.queue and time() >= self.waitUntil:
			title, path = self.queue.popleft()
			if self.isWanted(path, self.hasCover):
				self.busy = path
				job = deferToThread(fetchCover, title, path, coverLanguages(), config.EMCMod.imdb.preferred_coversize.value)
				job.addCallbacks(self.done, self.failed)
				return
		if self.queue:
			self.queue.clear()		# the server was not reachable a moment ago

	def next(self):
		self.busy = None
		self.timer = reactor.callLater(PAUSE, self.work)

	def done(self, saved):
		path = self.busy
		if saved:
			if self.listener:
				try:
					self.listener(path)
				except Exception as err:
					print(f"[EMC] AutoCover: {err}")
		else:
			self.loadState()["missing"][splitext(path)[0]] = int(time())
			self.saveState()
		self.next()

	def failed(self, failure):
		print(f"[EMC] AutoCover: '{self.busy}': {failure.getErrorMessage()}")
		self.waitUntil = time() + ERROR_PAUSE
		self.next()


autoCover = AutoCover()
