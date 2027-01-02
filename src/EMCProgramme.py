# Where the programme begins and ends in a recording that has lead time and run-out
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

import os
from bisect import bisect_left

from .EMCMetaCache import META_CREATED, META_LENGTH, readMeta

PTS = 90000
MINUTE = 60 * PTS


def bcd(byte):
	return (byte >> 4) * 10 + (byte & 15)


def readEvent(path):
	"""(start in Unix time, duration in seconds) of the programme from the .eit file, or None."""
	try:
		with open(os.path.splitext(path)[0] + ".eit", "rb") as eit:
			data = eit.read(12)
	except OSError:
		return None
	if len(data) < 10:
		return None
	days = (data[2] << 8 | data[3]) - 40587		# Modified Julian Date
	start = days * 86400 + bcd(data[4]) * 3600 + bcd(data[5]) * 60 + bcd(data[6])
	duration = bcd(data[7]) * 3600 + bcd(data[8]) * 60 + bcd(data[9])
	return (start, duration) if days > 0 and 0 < duration < 86400 else None


def nearest(marks, wanted, tolerance):
	index = bisect_left(marks, wanted)
	found = min(marks[max(0, index - 1):index + 1], key=lambda mark: abs(mark - wanted), default=None)
	return found if found is not None and abs(found - wanted) <= tolerance else None


def findProgramme(marks, length, start=None, duration=None):
	"""(mark at the start, mark at the end) of the programme, each None if it is not known.

	Enigma2 sets a mark whenever the programme changes during a recording. These marks have no
	name and look like the ones set by the user, so the duration of the programme tells which two
	belong together. start is where the programme should begin in the recording. All in pts."""
	marks = sorted({mark for mark in marks if 0 < mark < (length or mark + 1)})
	if not duration:
		# Nothing is known about the programme: only if there is no doubt
		if len(marks) == 2 and length and marks[0] < length / 2 < marks[1]:
			return marks[0], marks[1]
		return None, None
	best = None
	for index, first in enumerate(marks):
		last = nearest(marks[index + 1:], first + duration, max(5 * MINUTE, duration // 10))
		if last is not None:
			# The image may have saved another time as the begin of the recording, so this counts less
			wrong = abs(last - first - duration) + (min(abs(first - start), 20 * MINUTE) / 2 if start is not None else 0)
			if best is None or wrong < best[0]:
				best = wrong, first, last
	if best:
		return best[1:]
	if start is None:
		return None, None
	first = nearest(marks, start, 5 * MINUTE) if start > 0 else None
	last = nearest(marks, start + duration, 5 * MINUTE)
	return first, last if last != first else None


def programmeOf(path, cutList, length, markType, savedType):
	"""(start, end) of the programme in the recording, from its marks and the event that was saved with it."""
	saved = {pts for pts, what in cutList if what == savedType}		# EMC sets a mark there too
	marks = [pts for pts, what in cutList if what == markType and pts is not None and pts not in saved]
	if not marks:
		return None, None
	meta, event = readMeta(path), readEvent(path)
	length = length or meta and meta[META_LENGTH] or 0
	start = duration = None
	if event:
		duration = event[1] * PTS
		if meta and meta[META_CREATED]:
			start = (event[0] - meta[META_CREATED]) * PTS
	return findProgramme(marks, length, start, duration)
