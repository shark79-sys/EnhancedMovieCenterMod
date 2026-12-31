# Fits a title into the lines of the front display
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
#	For more information on the GNU General Public License see:
#	<http://www.gnu.org/licenses/>.
#

from unicodedata import east_asian_width, normalize

from Components.Converter.Converter import Converter
from Components.Element import cached

# Width of the bold letters from space to ~ in percent of the font size, with some reserve added below
WIDTHS = (
	26, 29, 47, 65, 57, 90, 75, 27, 34, 34, 54, 57, 29, 32, 29, 41,
	57, 57, 57, 57, 57, 57, 57, 57, 57, 57, 29, 29, 57, 57, 57, 48,
	90, 69, 67, 64, 74, 56, 55, 72, 77, 33, 33, 66, 56, 94, 81, 80,
	63, 80, 66, 55, 58, 76, 65, 97, 67, 62, 58, 33, 41, 33, 57, 41,
	36, 60, 63, 51, 63, 59, 39, 56, 66, 31, 31, 62, 31, 98, 66, 62,
	63, 63, 45, 50, 43, 66, 57, 86, 58, 57, 49, 39, 55, 39, 57)
RESERVE = 1.02
WIDE = "©®¼½¾ÆßæŉŒœΉΌΏΜΦΨπφψωώϑϖЉЊЖМФШЩЫЮжиймфшщъыюљњѝѠѡѤѥѨѩѬѭѰѱѸѹѼѽѾѿ҈҉ҊҋҖҗҢңҥҦҧҴҵҷҼҽҾҿӁӂӆӉӊӍӎӔӕӜӝӣӥӸӹԂԃԄԅԈԉԊԋԏԓ"


def letterWidth(letter):
	base = normalize("NFD", letter)[:1]
	if " " <= base <= "~":
		return WIDTHS[ord(base) - 32] * RESERVE
	if east_asian_width(letter) in "WF":
		return 105
	if letter in WIDE:
		return 125 if letter.isupper() else 100
	return 84 if letter.isupper() else 70


def textWidth(text):
	return sum(map(letterWidth, text))


def fitTitle(text, width, count):
	"""Breaks the text into at most count lines. What does not fit is replaced by three dots."""
	lines = []
	line = ""
	words = text.split()
	while words:
		word = words.pop(0)
		longer = f"{line} {word}" if line else word
		if textWidth(longer) <= width:
			line = longer
		elif line:
			lines.append(line)
			line = ""
			words.insert(0, word)
		else:
			# One word that is longer than the line
			end = len(word) - 1
			while end > 1 and textWidth(word[:end]) > width:
				end -= 1
			lines.append(word[:end])
			words.insert(0, word[end:])
		if len(lines) == count:
			break
	if len(lines) < count:
		return "\n".join(lines + [line] if line else lines)
	if words:
		last = lines[-1]
		rest = f"{last}{'' if len(last.split()) == 1 and not text.split().count(last) else ' '}{' '.join(words)}"
		while rest and textWidth(rest + "...") > width:
			rest = rest[:-1]
		lines[-1] = rest.rstrip(" -,:") + "..."
	return "\n".join(lines)


class EMCModTitle(Converter):
	"""Argument: width of the box in percent of the font size, number of lines"""

	def __init__(self, type):
		Converter.__init__(self, type)
		self.width, self.count = [int(value) for value in type.split(",")]

	@cached
	def getText(self):
		return fitTitle(self.source.text or "", self.width, self.count)

	text = property(getText)
