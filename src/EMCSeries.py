# Which series a recording belongs to, and which episode it is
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
# The number is taken from the title or from the description, as the channels write it:
# "S02E05", "2x05", "Staffel 2, Folge 5", "T2 Ep.5", "2. \u00e9vad, 5. r\u00e9sz", "(5/12)".

import re
from collections import namedtuple
from functools import lru_cache
from unicodedata import combining, normalize

# key: for comparing, number: None if it is not known, title: name, number and name of the episode
Episode = namedtuple("Episode", "key name season number title")

WITHOUT_NUMBER = 3		# so many movies with the same name are a series, even if no number is known

SEASONS = "season|staffel|saison|temporada|stagione|seizoen|sezon(?:ul|u)?|sezona|s\u00e6son|s\u00e4song|\u00e9vad|s\u00e9rie|s\u00e9ria|kausi|\u0441\u0435\u0437\u043e\u043d|\u03ba\u03cd\u03ba\u03bb\u03bf\u03c2"
EPISODES = "episodes?|folge|\u00e9pisode|episodio|epis\u00f3dio|cap\u00edtulo|capitulo|cap|aflevering|odcinek|epizod(?:a|e)?|episodul|r\u00e9sz|d\u00edl|diel|afsnit|avsnitt|jakso|b\u00f6l\u00fcm|serija|\u0441\u0435\u0440\u0438\u044f|\u0435\u043f\u0456\u0437\u043e\u0434|\u03b5\u03c0\u03b5\u03b9\u03c3\u03cc\u03b4\u03b9\u03bf|ep"
PARTS = "teil|part|parte|partie|cz\u0119\u015b\u0107|osa"


def patterns(words):
	season = rf"(?:\b(?:{SEASONS})\b\W{{0,2}}(?P<s1>\d{{1,2}})\b|\b(?P<s2>\d{{1,2}})\.? ?(?:{SEASONS})\b)"
	episode = rf"(?:\b(?:{words})\b\W{{0,2}}(?P<e1>\d{{1,4}})\b|\b(?P<e2>\d{{1,4}})\. ?(?:{words})\b)"
	return season, episode


SEASON, EPISODE = patterns(EPISODES)
NUMBERED = [re.compile(pattern, re.IGNORECASE) for pattern in (
	r"(?<![^\W_])[ST](?P<s1>\d{1,2})\W{0,3}(?:EP?|F)\.? ?(?P<e1>\d{1,3})(?!\d)",
	r"(?<![^\W_])(?P<s1>\d{1,2})x(?P<e1>\d{2,3})(?![^\W_])",
	SEASON + r"\W{0,4}" + EPISODE,
	EPISODE + r"\W{0,4}" + SEASON)]
ONLY_EPISODE = re.compile(r"(?:^|(?<=[,(\[|/\u2013\u00b7.:-])|(?<=[,(\[|/\u2013\u00b7.:-] ))" + EPISODE, re.IGNORECASE)
IN_TITLE = re.compile(patterns(EPISODES + "|" + PARTS)[1], re.IGNORECASE)
OF_TOTAL = re.compile(r"\((?P<e1>\d{1,3}) ?/ ?(?P<total>\d{1,3})\)")
AT_THE_END = re.compile(r"\((?P<e1>(?!19\d\d|20\d\d)\d{1,4})\)\s*$")
SEASON_IN_TITLE = re.compile(r"(?:(?<![^\W_])[ST](?P<s1>\d{1,2})|\b(?:" + SEASONS + r")\W{0,2}(?P<s2>\d{1,2})|\b(?P<s3>\d{1,2})\. ?(?:" + SEASONS + r"))\)?\s*$", re.IGNORECASE)
EDGES = " \t-\u2013\u2014:,;.|/\\([{_\u00b7\"'"


def seriesKey(name):
	"""The same for "K\u00fcstenwache", "KUSTENWACHE" and "K\u00fcsten-Wache"."""
	return "".join(c for c in normalize("NFKD", name.casefold()) if c.isalnum() and not combining(c))


def findNumber(text, inTitle):
	"""(season or 0, episode, match), or None."""
	if not any(c.isdigit() for c in text):
		return None
	for pattern in NUMBERED + ([IN_TITLE, OF_TOTAL, AT_THE_END] if inTitle else [ONLY_EPISODE, OF_TOTAL]):
		for match in pattern.finditer(text):
			found = match.groupdict()
			number = int(found.get("e1") or found.get("e2"))
			if "total" in found and not 0 < number <= int(found["total"]):
				continue		# a date, for example
			return int(found.get("s1") or found.get("s2") or 0), number, match
	return None


def episodeLabel(season, number):
	return f"S{season:02d}E{number:02d}" if season else f"({number})"


@lru_cache(8192)
def episodeOf(title, description=""):
	"""An Episode, or None if there is no usable title. The number is None if neither the title nor the description has one."""
	if " " not in title:
		title = title.replace("_", " ").replace(".", " ")
	title = title.strip()
	description = " ".join(description.split())[:400]
	season, number, name, text = 0, None, title, description
	found = findNumber(title, True)
	if found:
		season, number, match = found
		name, text = title[:match.start()].strip(EDGES), title[match.end():].strip(EDGES + ")]")
	else:
		found = findNumber(description, False)
		if found:
			season, number, match = found
			before, after = description[:match.start()].strip(EDGES), description[match.end():].strip(EDGES + ")]}")
			text = before or after
			match = None if season else SEASON_IN_TITLE.search(title)
			if match and title[:match.start()].strip(EDGES):
				season, name = int(next(filter(None, match.groups()))), title[:match.start()].strip(EDGES)
	key = seriesKey(name)
	if not key or key.isdigit() and not found:
		return None
	if len(text) > 80:
		text = text[:80].rsplit(" ", 1)[0] + " ..."
	if seriesKey(text) == key:
		text = ""
	full = name
	if number is not None:
		full += " " + episodeLabel(season, number) + ((" " if season else ": ") + text if text else "")
	elif text:
		full += ": " + text
	return Episode(key, name, season, number, full)


def episodeTitle(title, episode):
	"""For the list: a title that already tells more than the name of the series stays as it is."""
	return episode.title if episode and seriesKey(title) == episode.key else title


def withoutName(title, name):
	"""In the folder of a series its name is not needed in every row."""
	rest = title[len(name):].lstrip(" \t-\u2013\u2014:,;.|/_") if title[:len(name)].casefold() == name.casefold() else ""
	return rest or title


def episodeOrder(episode, date):
	"""For sorting, episodes without a number by their date at the end."""
	return (episode.season, episode.number, date) if episode.number is not None else (9999, 0, date)


def isSeries(episodes):
	"""Whether these movies with the same name belong together."""
	return len(episodes) >= (2 if any(episode.number is not None for episode in episodes) else WITHOUT_NUMBER)
