# The pictures of the glass style
# Copyright (C) 2026 shark79
#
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

# Enigma2 has no round corners and no gradients on every image, so the panels are drawn into a
# picture when a screen is opened for the first time. Every row of it consists of a few parts
# with one colour, that is quick enough in Python. Only the standard library is used.

from hashlib import md5
from math import sqrt
from os import makedirs, replace
from os.path import exists, join
from struct import pack
from zlib import compress, crc32

FOLDER = "/tmp/emcmod-skin"
WHITE = (255, 255, 255)


def rgb(color):
	"""(red, green, blue) of "#rrggbb" or "#aarrggbb"."""
	return tuple(int(color[-6:][i:i + 2], 16) for i in (0, 2, 4))


def mix(first, second, share):
	return tuple(a + (b - a) * share for a, b in zip(first, second))


def pixel(color, alpha):
	return bytes(max(0, min(255, round(value))) for value in color) + bytes((max(0, min(255, round(alpha * 255))),))


def inset(row, height, radius):
	"""How far the round corner reaches into this row."""
	distance = min(row, height - 1 - row) + 0.5
	return radius - sqrt(radius * radius - (radius - distance) ** 2) if distance < radius else 0.0


def writePicture(path, width, height, rows):
	def chunk(kind, data):
		return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))
	data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) \
		+ chunk(b"IDAT", compress(b"".join(b"\0" + row for row in rows), 1)) + chunk(b"IEND", b"")
	# Another screen must never see half a file
	with open(path + ".part", "wb") as output:
		output.write(data)
	replace(path + ".part", path)


def paintBox(line, row, box, color, alpha, light, border):
	"""One row of a panel with round corners and a light edge. line: the row of the picture, is changed."""
	x, y, width, height, radius = box
	row -= y
	if not 0 <= row < height:
		return
	outer = inset(row, height, radius)
	start = int(outer)
	# The edge is bright at the top and fades out
	glow = 0.10 + 0.40 * max(0.0, 1 - row / (height * 0.6))
	edge = pixel(mix(color, WHITE, glow), alpha + (1 - alpha) * glow)
	inside = border <= row < height - border
	left, right = x + start, x + width - start
	corner = None
	if outer != start:
		# The first pixel is only partly covered by the round corner
		share = 1 - (outer - start)
		corner = (line[left * 4:left * 4 + 4], line[right * 4 - 4:right * 4], share)
	line[left * 4:right * 4] = edge * (right - left)
	if inside:
		inner = border + int(round(inset(row - border, height - 2 * border, radius - border)))
		inner = max(inner, start + border)
		if width > 2 * inner:
			line[(x + inner) * 4:(x + width - inner) * 4] = pixel(mix(color, WHITE, light), alpha) * (width - 2 * inner)
	if corner:
		for place, below in ((left, corner[0]), (right - 1, corner[1])):
			# Below a corner of the window is nothing: keep the colour, only the alpha fades
			under = below if below[3] else edge[:3] + b"\0"
			line[place * 4:place * 4 + 4] = bytes(round(b + (e - b) * corner[2]) for b, e in zip(under, edge))


def windowPicture(width, height, cards, lines, colors, alphas, radii, border):
	"""cards: (x, y, width, height), lines: (x, y, width, height). colors, alphas and radii: for the window and for the cards.
	Returns the path of the picture."""
	name = md5(repr((2, width, height, cards, lines, colors, alphas, radii, border)).encode()).hexdigest()
	path = join(FOLDER, name + ".png")
	if exists(path):
		return path
	makedirs(FOLDER, exist_ok=True)
	window, card = map(rgb, colors)
	empty = bytes(width * 4)

	def rows():
		for row in range(height):
			line = bytearray(empty)
			fade = 1 - row / height
			paintBox(line, row, (0, 0, width, height, radii[0]), window, alphas[0], 0.09 * fade, border)
			for box in cards:
				if box[1] <= row < box[1] + box[3]:
					paintBox(line, row, box + (radii[1],), card, alphas[1], 0.05 + 0.09 * fade, border)
			for x, y, w, h in lines:
				if y <= row < y + h:
					line[x * 4:(x + w) * 4] = pixel(mix(card, WHITE, 0.30), alphas[1]) * w
			yield bytes(line)

	writePicture(path, width, height, rows())
	return path


def rowPicture(width, height, top, bottom, below, alpha, radius, border):
	"""The selected row of a list. below, alpha: the look of the card, for the pixels at the corners. Returns the path."""
	name = md5(repr((3, width, height, top, bottom, below, alpha, radius, border)).encode()).hexdigest()
	path = join(FOLDER, name + ".png")
	if exists(path):
		return path
	makedirs(FOLDER, exist_ok=True)
	first, second, card = rgb(top), rgb(bottom), mix(rgb(below), WHITE, 0.09)

	def rows():
		for row in range(height):
			line = bytearray(width * 4)
			paintBox(line, row, (0, 0, width, height, radius), mix(first, second, row / height), 1.0, 0.0, border)
			outer = inset(row, height, radius)
			start = int(outer)
			# This picture is copied and not blended, and a list with columns has filled the row before.
			# So the corners look like the card, and no pixel is left out.
			line[:start * 4] = line[(width - start) * 4:] = pixel(card, alpha) * start
			if outer != start:
				share = 1 - (outer - start)
				for place in (start, width - 1 - start):
					line[place * 4:place * 4 + 4] = pixel(mix(card, tuple(line[place * 4:place * 4 + 3]), share), alpha + (1 - alpha) * share)
			yield bytes(line)

	writePicture(path, width, height, rows())
	return path
