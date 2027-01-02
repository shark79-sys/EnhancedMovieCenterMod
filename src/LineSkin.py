#
# Skins with two lines or one line per movie for the Enhanced Movie Center. Mod by shark79.
# Colours, grid and frame follow the CronTimer plugin by shark79 (GPL-2.0).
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
# All coordinates are in HD pixels (1280x720) and are scaled to the screen by S().

from os.path import exists
from re import sub
from xml.etree.ElementTree import fromstring, parse, tostring

from enigma import addFont, getDesktop
from skin import parseColor
from Components.config import config

from . import _
from .GlassPicture import rowPicture, windowPicture

try:
	from skin import DISPLAY_SKIN_ID
except ImportError:
	DISPLAY_SKIN_ID = 1

PLUGIN_DIR = "/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/"

MOD = "Mod by shark79"

STYLE_ROWS = "twolines"		# two lines per movie, like the timers in CronTimer
STYLE_COMPACT = "oneline"		# one line per movie, more movies on a page
STYLES = (STYLE_ROWS, STYLE_COMPACT)

# The colours of the themes: window, card, lines, accent, selected row, text, less important text, highlighted text, date
THEMES = {
	"blue": ("#0b1430", "#101c40", "#1f2f5e", "#3d63d8", "#3652b5", "#e9eefc", "#9aa7e8", "#8fb2ff", "#aab6ee"),
	"black": ("#000000", "#0c0d0f", "#2b2d32", "#8b93a1", "#41464f", "#f2f3f5", "#a4a9b3", "#c6ccd8", "#b3b8c2"),
	"grey": ("#1b1f25", "#262b33", "#3c434e", "#7f97b5", "#4c6078", "#f0f2f5", "#aab5c3", "#b9cbe0", "#b9c2cd"),
	"red": ("#16080b", "#220d12", "#4c1d27", "#c8404f", "#8c2937", "#fbeef0", "#d6a2aa", "#ff9da8", "#dcb5ba"),
	"green": ("#06140e", "#0b1f17", "#1b4434", "#2fa877", "#1d7150", "#ecf8f2", "#93c6b0", "#84e2ba", "#a9d3c1")}
BG, CARD, LINE, ACCENT, SEL, TXT, SUB, HILITE, DATE = THEMES["blue"]		# set by useTheme()
KEYTXT = "#cfd8fa"
GREEN, RED, YELLOW, BLUE = "#34c98c", "#e0534e", "#e2b93b", "#4a78f0"

# The width of progress.png and progress_rec.png. Their right end marks the position in the
# gauge, so this has to be the exact width, and at least the width of the gauge.
POINTER_WIDTH = 2600

boldName = None
GLASS = (0.82, 0.92)		# how much of the TV picture is hidden by the window, and by the boxes with the texts
noPictures = False		# set when the pictures of the glass style cannot be written

ONE_LINE = 'wrap="ellipsis"'

W, H = 1180, 660
M, GAP, TOP = 14, 14, 76
BOTTOM = H - 58


def themeName():
	name = config.EMCMod.theme.value
	return name if name in THEMES else "blue"


def windowStyle():
	"""flat or glasstv (glass, the TV picture shines through)."""
	# The pictures for a 4K menu would need too much memory
	return config.EMCMod.window_style.value if getDesktop(0).size().width() <= 2560 and not noPictures else "flat"


def opacity():
	return 1 - int(config.EMCMod.transparency.value) / 100


def showsTv():
	"""Whether the TV picture is behind the list. The small TV window would take it away from there."""
	return windowStyle() == "glasstv" or windowStyle() == "flat" and opacity() < 1


def tvBehind():
	return isActive() and showsTv()


def switchCovers():
	"""There is no small TV window when the TV picture is behind the list, so its place is used for covers.
	This happens once, they can be switched off again. The small TV window gets its place back."""
	cover, state = config.EMCMod.movie_cover, config.EMCMod.cover_tv
	if tvBehind() == (state.value != "no"):
		return
	if tvBehind():
		state.value = "kept" if cover.value else "switched"
		cover.value = True
	else:
		if state.value == "switched":
			cover.value = False
		state.value = "no"
	cover.save()
	state.save()


def useTheme(window=False):
	"""Sets the colours for the screen that is built next."""
	global BG, CARD, LINE, ACCENT, SEL, TXT, SUB, HILITE, DATE, KEYTXT
	BG, CARD, LINE, ACCENT, SEL, TXT, SUB, HILITE, DATE = THEMES[themeName()]
	if window and windowStyle() == "glasstv":
		# The TV picture can be bright, so the darker texts are lighter there
		TXT = "#ffffff"
		SUB, DATE, HILITE = (lighter(color) for color in (SUB, DATE, HILITE))
	KEYTXT = "#cfd8fa" if themeName() == "blue" else SUB


def lighter(color):
	return "#" + "".join(f"{(int(color[i:i + 2], 16) + 255) // 2:02x}" for i in (1, 3, 5))


def seeThrough(color):
	"""The colour for a background: with the transparency in the notation of Enigma2, 00 is not transparent."""
	alpha = round(255 * (1 - opacity())) if windowStyle() == "flat" else 0
	return f"#{alpha:02x}{color[1:]}" if alpha else color


def isActive():
	"""The style belongs to the EMC skins, so it is off when the skin of the image is used."""
	# The original styles exist for HD and Full HD only.
	return config.EMCMod.use_orig_skin.value and (config.EMCMod.skinstyle.value in STYLES or getDesktop(0).size().width() > 1920)


def scale():
	size = getDesktop(0).size()
	return max(0.5, min(size.width() / 1280.0, size.height() / 720.0))


def S(value):
	return int(round(value * scale()))


def imagePath(name):
	width = getDesktop(0).size().width()
	folder = "img_lines/" if width <= 1280 else "img_lines_fhd/" if width <= 1920 else "img_lines_wqhd/" if width <= 2560 else "img_lines_uhd/"
	return PLUGIN_DIR + themed(folder, name)


def themed(folder, name):
	"""The icon in the colour of the theme, if it has one of its own."""
	own = f"{folder}{themeName()}/{name}"
	return own if themeName() != "blue" and exists(PLUGIN_DIR + own) else folder + name


def findImage(name):
	"""The image of this style, or None when it is not active or has no such image."""
	if isActive():
		path = imagePath(name)
		if exists(path):
			return path
	return None


def themeColor(element, color):
	"""The colour of the theme, unless the user has chosen another one in the setup."""
	return color if element.value == element.default else element.value


ROW_ICONS = {"folder": "dir", "new": "movie_unwatched", "started": "movie_watching", "watched": "movie_finished"}


def movieColors():
	"""The colours of the titles as in the movie list."""
	return {kind: parseColor(color) for kind, color in (
		("folder", TXT),
		("new", themeColor(config.EMCMod.color_unwatched, TXT)),
		("started", themeColor(config.EMCMod.color_watching, YELLOW)),
		("watched", themeColor(config.EMCMod.color_finished, GREEN)))}


def colorValue(color):
	"""The colour as a number, for the rows of a list."""
	return int(color[1:], 16)


def scrollbar():
	# Unknown attributes are only logged, the names differ between the images
	return f'scrollbarSliderForegroundColor="{ACCENT}" scrollbarSliderBorderColor="{LINE}" scrollbarBackgroundColor="{CARD}"'


class SkinBuilder:
	def __init__(self, width=W, height=H, glass=True):
		useTheme(glass)
		self.width, self.height, self.parts = width, height, []
		self.glass = glass and windowStyle() != "flat"
		self.cards, self.lines = [], []		# they become part of the glass picture

	def add(self, xml):
		self.parts.append(xml)

	def bar(self, x, y, w, h, color):
		if self.glass and color == LINE:
			self.lines.append((S(x), S(y), max(1, S(w)), max(1, S(h))))
			return
		# Enigma2 creates eLabels after the named widgets. Without zPosition -1 they would cover them.
		self.add(f'<eLabel position="{S(x)},{S(y)}" size="{max(1, S(w))},{max(1, S(h))}" backgroundColor="{color}" zPosition="-1" />')

	def card(self, x, y, w, h):
		if self.glass:
			self.cards.append((S(x), S(y), S(w), S(h)))
			return
		self.bar(x, y, w, h, LINE)
		self.bar(x + 1, y + 1, w - 2, h - 2, seeThrough(CARD))

	def border(self):
		"""The line around the window, the glass picture has one of its own."""
		if self.glass:
			return
		w, h = self.width, self.height
		self.bar(0, 0, w, 2, ACCENT)
		self.bar(0, 2, 1, h - 2, LINE)
		self.bar(w - 1, 2, 1, h - 2, LINE)
		self.bar(0, h - 1, w, 1, LINE)

	def attributes(self, x, y, w, h, font, color, extra):
		if ONE_LINE in extra:
			# Long text ends with dots. Images that do not know "ellipsis" wrap it, and the
			# box is just high enough for the first line.
			line = min(h, font * 11 // 8 + 1)
			if 'valign="center"' in extra:
				y += (h - line) // 2
				extra = extra.replace('valign="center"', "")
			h = line
		if "halign" not in extra:
			extra += ' halign="left"'		# buttons are centered otherwise
		return f'position="{S(x)},{S(y)}" size="{S(w)},{S(h)}" font="Regular;{S(font)}" foregroundColor="{color}" transparent="1" zPosition="1" {extra}'

	def text(self, name, x, y, w, h, font, color=None, extra=""):
		self.add(f'<widget name="{name}" {self.attributes(x, y, w, h, font, color or TXT, extra)} />')

	def label(self, source, converters, x, y, w, h, font, color=None, extra="", render="Label"):
		convert = "".join(f'<convert type="{kind}">{args}</convert>' for kind, args in converters)
		self.add(f'<widget source="{source}" render="{render}" {self.attributes(x, y, w, h, font, color or TXT, extra)}>{convert}</widget>')

	def listbox(self, what, x, y, w, h, extra="", convert=""):
		"""what: name="..." or source="..." render="Listbox" """
		look = 'transparent="1"' if self.glass else f'backgroundColor="{seeThrough(CARD)}"'
		self.add(f'<widget {what} position="{S(x)},{S(y)}" size="{S(w)},{h}" {look} foregroundColor="{TXT}" '
			f'backgroundColorSelected="{SEL}" foregroundColorSelected="#ffffff" scrollbarMode="showOnDemand" {scrollbar()} enableWrapAround="1" zPosition="1" {extra}>{convert}</widget>')

	def rows(self, x, y, w, h, itemHeight, what, extra="", convert=""):
		"""A list that shows whole rows only. itemHeight is in real pixels."""
		if self.glass:
			extra += f' selectionPixmap="{rowPicture(S(w), itemHeight, ACCENT, SEL, CARD, GLASS[1], S(9), S(1))}"'
		self.listbox(what, x, y, w, S(h) // itemHeight * itemHeight, f'itemHeight="{itemHeight}" {extra}', convert)

	def image(self, name, x, y, w, h, z=1):
		self.add(f'<ePixmap pixmap="{imagePath(name)}" position="{S(x)},{S(y)}" size="{S(w)},{S(h)}" alphatest="blend" zPosition="{z}" />')

	def pixmap(self, name, x, y, w, h, extra='zPosition="1"'):
		self.add(f'<widget name="{name}" position="{S(x)},{S(y)}" size="{S(w)},{S(h)}" alphatest="blend" {extra} />')

	def frame(self, clock=True):
		w = self.width
		self.border()
		self.label("Title", [], 22, 12, w - (270 if clock else 44), 44, 26, TXT, 'valign="center" wrap="ellipsis"')
		if clock:
			self.label("global.CurrentTime", [("ClockToText", "Format:%a %d.%m.   %H:%M")], w - 242, 12, 220, 44, 20, SUB, 'halign="right" valign="center"')
		self.bar(M, 66, w - 2 * M, 1, LINE)

	def footer(self, keys, slots=0, reserve=0):
		"""keys: list of (widget name, colour) or (widget name, image, image width)."""
		y = self.height - 50
		self.bar(M, y, self.width - 2 * M, 1, LINE)
		slot = (self.width - 2 * M) // (slots or len(keys))
		for index, key in enumerate(keys):
			x = M + index * slot
			if len(key) == 2:
				if key[1]:
					self.bar(x + 6, y + 18, 14, 14, key[1])
				if key[0] is None:
					continue
				indent = 30
			else:
				self.image(key[1], x + 4, y + 13, key[2], 24)
				indent = key[2] + 14
			room = slot - indent - 6 - (reserve if index == len(keys) - 1 else 0)
			self.text(key[0], x + indent, y + 6, room, 38, 20, KEYTXT, 'valign="center" wrap="ellipsis"')

	def xml(self, name, position="center,center", background=None):
		# Some images set a picture of their own for a screen, and crash if the skin has no place for it
		self.add('<widget name="Image" position="0,0" size="0,0" alphatest="blend" conditional="Image" transparent="1" />')
		width, height, parts = S(self.width), S(self.height), "".join(self.parts)
		if self.glass:
			background = "#ff000000"
			# The TV picture is not blurred, so the glass is not very transparent. The transparency setting is only for the normal windows.
			picture = windowPicture(width, height, tuple(self.cards), tuple(self.lines), (BG, CARD), GLASS, (S(17), S(12)), S(1))
			# Copied and not blended: there is nothing below, and the picture knows how much of the TV is visible
			parts = f'<ePixmap pixmap="{picture}" position="0,0" size="{width},{height}" zPosition="-2" />' + parts
		return (f'<screen name="{name}" position="{position}" size="{width},{height}" backgroundColor="{background or seeThrough(BG)}" '
			f'flags="wfNoBorder" title=" ">{parts}</screen>')


COLOR_KEYS = [("key_red", RED), ("key_green", GREEN), ("key_yellow", YELLOW), ("key_blue", BLUE)]


def movieList(sb, x, y, w, h, compact):
	size = config.EMCMod.text_size.value
	# title, date, height of a row, icon, picon, then the places of title, date, name and info of a folder, bar
	font, small, row, icon, piconWidth, piconHeight, titleY, dateY, folderY, infoY, barY = {
		(True, "small"): (17, 14, 30, 27, 38, 23, 4, 6, 4, 6, 11),
		(True, "normal"): (20, 17, 36, 32, 46, 28, 5, 7, 5, 7, 14),
		(True, "large"): (25, 20, 45, 40, 58, 35, 6, 10, 6, 10, 18),
		(False, "small"): (18, 14, 46, 34, 54, 33, 3, 26, 11, 14, 19),
		(False, "normal"): (22, 17, 56, 42, 66, 40, 4, 32, 14, 18, 24),
		(False, "large"): (28, 21, 72, 50, 84, 51, 4, 41, 18, 23, 32)}[(compact, size if size in ("small", "large") else "normal")]
	rowHeight = S(row)
	iconX = 8
	barWidth = 90 if compact else 110
	right = w - 24						# room for the scroll bar
	titleX = S(iconX) + S(icon) + 5		# EMC puts the names of folders there, so the movies follow
	if compact:
		dateWidth = {"small": 135, "large": 195}.get(size, 160)
		dateX = right - dateWidth
		barX = dateX - barWidth - 8
	else:
		dateWidth = 320 if size == "large" else 260
		dateX = None					# below the title
		barX = right - barWidth
	titleWidth = S(barX) - titleX - S(12)
	infoWidth = 240 if size == "large" else 200
	values = {
		"CoolFont": f"Regular;{S(font)}",
		"CoolSelectFont": f"Regular;{S(font)}",
		"CoolDateFont": f"Regular;{S(small)}",
		"CoolIconPos": S(iconX),
		"CoolIconHPos": (rowHeight - S(icon)) // 2,
		"CoolIconSize": f"{S(icon)},{S(icon)}",
		"CoolSelNumTxtWidth": S(icon),
		"CoolMoviePos": titleX,
		"CoolMovieHPos": S(titleY),
		"CoolMovieSize": titleWidth,
		"CoolFolderSize": S(right - infoWidth) - titleX - 10,
		"CoolFolderHPos": S(folderY),
		"CoolCSPos": S(right - infoWidth),
		"CoolDirInfoWidth": S(infoWidth),
		"CoolDirInfoHPos": S(infoY),
		"CoolDatePos": S(dateX) if compact else titleX,
		"CoolDateHPos": S(dateY),
		"CoolDateWidth": S(dateWidth),
		"CoolDateAlign": "right" if compact else "left",
		"CoolDateBelowTitle": 0 if compact else 1,
		"CoolBarPos": S(barX),
		"CoolBarHPos": S(barY) + 2,		# EMC subtracts 2
		"CoolBarSizeSa": f"{S(barWidth)},{S(9)}",
		"CoolProgressPos": S(barX + barWidth - 64),
		"CoolProgressWidth": S(64),
		"CoolPiconPos": titleX,
		"CoolPiconHPos": (rowHeight - S(piconHeight)) // 2,
		"CoolPiconWidth": S(piconWidth),
		"CoolPiconHeight": S(piconHeight),
		"CoolMoviePiconPos": titleX + S(piconWidth + 10),
		"CoolMoviePiconSize": titleWidth - S(piconWidth + 10),
		"CoolTitleColor": 1,
		"CoolDateColor": 0,
		"CoolHighlightColor": 1,
		"DateColor": DATE,
		"DefaultColor": TXT,
		"UnwatchedColor": themeColor(config.EMCMod.color_unwatched, TXT),
		"WatchingColor": themeColor(config.EMCMod.color_watching, YELLOW),
		"FinishedColor": themeColor(config.EMCMod.color_finished, GREEN),
		"RecordingColor": themeColor(config.EMCMod.color_recording, "#ff7b76"),
		"FrontColorSel": themeColor(config.EMCMod.color_highlight, "#ffffff"),
	}
	sb.rows(x, y, w, h, rowHeight, 'name="list"', " ".join(f'{key}="{value}"' for key, value in values.items()))


def selectionSkin():
	sb = SkinBuilder()
	sb.frame()
	height = BOTTOM - TOP
	listWidth = 740
	sb.card(M, TOP, listWidth, height)
	movieList(sb, M + 6, TOP + 6, listWidth - 12, height - 12, config.EMCMod.skinstyle.value == STYLE_COMPACT)
	sb.text("wait", M + 6, TOP + 6, listWidth - 12, height - 12, 24, SUB, 'halign="center" valign="center"')

	x = M + listWidth + GAP
	width = W - M - x
	sb.card(x, TOP, width, height)
	x += 14
	width -= 28
	# Mini TV, and the cover on top of it
	behind = showsTv()
	pigHeight = width * 9 // 16 if not behind or config.EMCMod.movie_cover.value else 0
	y = TOP + 14
	if not behind:
		sb.add(f'<widget source="session.VideoPicture" render="Pig" position="{S(x)},{S(y)}" size="{S(width)},{S(pigHeight)}" backgroundColor="#ff000000" zPosition="1" />')
	# It covers the TV picture as long as a cover is shown
	cover = 'transparent="1"' if behind else f'backgroundColor="{CARD if sb.glass else BG}"'
	sb.add(f'<widget name="CoverBgLbl" position="{S(x)},{S(y)}" size="{S(width)},{S(pigHeight)}" {cover} zPosition="2" />')
	coverHeight = max(pigHeight, 60) - 8
	coverWidth = coverHeight * 2 // 3
	sb.pixmap("Cover", x + (width - coverWidth) // 2, y + 4, coverWidth, coverHeight, 'zPosition="3"')
	y += pigHeight + 10 if pigHeight else 0
	# Recordings and video files
	sb.label("Service", [("EMCModShortInfo", "Name")], x, y, width, 30, 22, TXT, 'wrap="ellipsis"')
	third = width // 3
	# A folder has the same place for its name, its size and what is in it
	sb.label("Service", [("EMCModShortInfo", "FolderName")], x, y, width - 100, 30, 22, TXT, 'wrap="ellipsis"')
	sb.label("Service", [("EMCModShortInfo", "FolderSize")], x + width - 94, y + 5, 94, 24, 17, SUB, 'halign="right"')
	sb.label("Service", [("EMCModShortInfo", "FolderInfo")], x, y + 34, width, 24, 17, YELLOW, 'wrap="ellipsis"')
	sb.add(f'<widget source="Service" render="EMCModFolderList" position="{S(x)},{S(y + 66)}" size="{S(width)},{S(BOTTOM - 8 - y - 66)}" transparent="1" zPosition="1" />')
	sb.label("Service", [("ServiceTime", "StartTime"), ("EMCModClockToText", "Format:%a %d.%m.%Y")], x, y + 33, third + 24, 24, 17, SUB)
	sb.label("Service", [("ServiceTime", "Duration"), ("EMCModClockToText", "Format:%Hh:%Mmin")], x + third + 24, y + 33, third - 24, 24, 17, SUB, 'halign="center"')
	sb.label("Service", [("EMCModShortInfo", "FileSize")], x + 2 * third, y + 33, width - 2 * third, 24, 17, SUB, 'halign="right"')
	sb.label("Service", [("MovieInfo", "RecordServiceName")], x, y + 60, width, 24, 17, HILITE, 'wrap="ellipsis"')
	sb.label("Service", [("EMCModShortInfo", "ShortDescription")], x, y + 86, width, 24, 17, YELLOW, 'wrap="ellipsis"')
	textY = y + 114
	font, line = (19, 26) if sb.glass else (17, 24)		# larger in front of the TV picture
	sb.label("Service", [("EventName", "ExtendedDescription")], x, textY, width, (BOTTOM - 8 - textY) // line * line - 1, font, TXT, render="EMCModScrollText")
	# Music. EMC fills either these or the ones above.
	sb.text("name", x, y, width, 60, 22, TXT)
	for index, name in enumerate(("artistAT", "albumAT", "genreAT", "runtimeAT")):
		rowY = y + 70 + index * 30
		sb.text(name, x, rowY, 100, 26, 17, SUB)
		sb.text(name + "txt", x + 104, rowY, width - 104, 26, 17, TXT, 'wrap="ellipsis"')
	sb.text("date", x, y + 196, width - 110, 26, 17, SUB)
	sb.text("size", x + width - 106, y + 196, 106, 26, 17, SUB, 'halign="right"')

	sb.footer(COLOR_KEYS, reserve=62)
	from .EMCStartup import EMCVersion
	first, second = MOD.rsplit(" ", 1)
	for text, y in ((first, H - 48), (second, H - 33), ("v" + EMCVersion, H - 18)):
		sb.add(f'<eLabel text="{text}" position="{S(W - 90)},{S(y)}" size="{S(70)},{S(16)}" font="Regular;{S(12)}" foregroundColor="{SUB}" halign="right" valign="center" transparent="1" zPosition="2" />')
	return sb.xml("EMCSelectionLines")


JUMP_KEYS = (7, 4, 1, 3, 6, 9)


def playerSkin():
	width, height = 1280, 218
	sb = SkinBuilder(width, height, glass=False)
	x, y, w, h = 20, 24, 1240, 174
	sb.bar(x, y, w, h, LINE)
	sb.bar(x + 1, y + 1, w - 2, h - 2, seeThrough(BG))
	sb.bar(x, y, w, 2, ACCENT)
	# Cover, or the EMC logo behind it
	sb.image("emc.png", x + 21, y + 38, 98, 98, 0)
	sb.add(f'<widget source="session.RecordState" render="Pixmap" pixmap="{imagePath("rec.png")}" position="{S(x + w - 176)},{S(y + 21)}" size="{S(18)},{S(18)}" alphatest="blend" zPosition="2">'
		'<convert type="ConditionalShowHide">Blink</convert></widget>')
	sb.pixmap("Cover", x + 14, y + 8, 106, 159)

	left = x + 140
	right = x + w - 22
	sb.label("session.CurrentService", [("ServiceName", "Name")], left, y + 12, right - left - 170, 36, 26, TXT, 'wrap="ellipsis" valign="center"')
	sb.label("global.CurrentTime", [("EMCModClockToText", "Format:%H:%M:%S")], right - 120, y + 12, 120, 36, 22, SUB, 'halign="right" valign="center"')
	sb.bar(left, y + 54, right - left, 1, LINE)

	sb.text("chapterLabel", left + 110, y + 58, right - left - 220, 22, 16, SUB, 'halign="center"')
	# The quick jumps, above the middle of the bar
	cell, gap, middleGap = 100, 4, 16
	jumpX = (left + right) // 2 - (len(JUMP_KEYS) * cell + 4 * gap + middleGap) // 2
	for index, key in enumerate(JUMP_KEYS):
		if index == len(JUMP_KEYS) // 2:
			jumpX += middleGap - gap
		sb.add(f'<widget name="jumpMark{key}" position="{S(jumpX)},{S(y + 60)}" size="{S(cell)},{S(22)}" backgroundColor="{ACCENT}" zPosition="0" />')
		sb.text(f"jumpKey{key}", jumpX + 4, y + 60, 20, 22, 13, HILITE, 'halign="center" valign="center"')
		sb.text(f"jumpText{key}", jumpX + 24, y + 60, cell - 26, 22, 15, SUB, 'halign="center" valign="center"')
		jumpX += cell + gap
	timeY = y + 80
	sb.label("Service", [("EMCModServicePosition", "Position,ShowHours")], left, timeY, 100, 30, 20, TXT, 'valign="center"')
	sb.label("Service", [("EMCModServicePosition", "Remaining,Negate,ShowHours")], right - 100, timeY, 100, 30, 20, TXT, 'halign="right" valign="center"')
	# The whole length, with a caption: it looks like a clock that stands still otherwise
	middle = (left + right) // 2
	caption = _("Runtime:").replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
	sb.add(f'<eLabel text="{caption}" position="{S(middle - 204)},{S(y + 107)}" size="{S(200)},{S(24)}" font="Regular;{S(17)}" foregroundColor="{SUB}" halign="right" transparent="1" zPosition="1" />')
	sb.label("Service", [("EMCModServicePosition", "Length,ShowHours")], middle + 4, y + 107, 200, 24, 17, SUB)
	gaugeX, gaugeWidth = left + 110, right - left - 220
	# The gauge draws its pointer 10 real pixels high around the middle, see ePositionGauge.
	barHeight = max(10, S(7))
	barY = S(timeY + 15) - barHeight // 2
	sb.add(f'<eLabel position="{S(gaugeX)},{barY}" size="{S(gaugeWidth)},{barHeight}" backgroundColor="{LINE}" zPosition="-1" />')
	offset = (barHeight - 10) // 2
	for z, picture, converter in ((1, "progress_rec.png", "EMCModRecordPosition"), (2, "progress.png", "EMCModServicePosition")):
		sb.add(f'<widget source="Service" render="PositionGauge" pointer="{imagePath(picture)}:{POINTER_WIDTH},{offset}" position="{S(gaugeX)},{barY}" '
			f'size="{S(gaugeWidth)},{barHeight}" transparent="1" zPosition="{z}"><convert type="{converter}">Gauge</convert></widget>')
	# Cut marks
	sb.add(f'<widget source="Service" render="PositionGauge" position="{S(gaugeX)},{barY - 5}" size="{S(gaugeWidth)},{barHeight + 10}" transparent="1" zPosition="3">'
		'<convert type="EMCModServicePosition">Gauge</convert></widget>')

	sb.bar(left, y + 134, right - left, 1, LINE)
	lineY = y + 141
	# From "Service", which is refreshed every second: the event with the video size can be missed
	badges = (
		("dolby.png", (("IsMultichannel", None),), 0),
		("format.png", (("IsWidescreen", None),), 1),
		("hd.png", (("VideoWidth", "720,1980"),), 2),
		("uhd.png", (("VideoWidth", "2160,3840"),), 2),
	)
	for picture, checks, slot in badges:
		value, limits = checks[0]
		check = f'<convert type="ValueRange">{limits}</convert>' if limits else ""
		sb.add(f'<widget source="Service" render="Pixmap" pixmap="{imagePath(picture)}" position="{S(left + slot * 62)},{S(lineY)}" size="{S(54)},{S(24)}" alphatest="blend" zPosition="1">'
			f'<convert type="ServiceInfo">{value}</convert>{check}<convert type="ConditionalShowHide" /></widget>')
	sb.text("audioLabel", left + 200, lineY, 240, 26, 18, KEYTXT, 'wrap="ellipsis"')
	sb.text("subtitleLabel", left + 450, lineY, 240, 26, 18, KEYTXT, 'wrap="ellipsis"')
	sb.add(f'<widget name="anglePix" pixmap="{imagePath("view.png")}" position="{S(left + 700)},{S(lineY)}" size="{S(24)},{S(24)}" alphatest="blend" zPosition="1" />')
	sb.text("angleLabel", left + 732, lineY, 150, 26, 18, KEYTXT, 'wrap="ellipsis"')
	sb.label("Service", [("ServiceInfo", "VideoWidth")], right - 140, lineY, 62, 26, 18, SUB, 'halign="right"')
	sb.add(f'<widget source="Service" render="FixedLabel" text="x" position="{S(right - 78)},{S(lineY)}" size="{S(16)},{S(26)}" font="Regular;{S(18)}" foregroundColor="{SUB}" halign="center" transparent="1" zPosition="1">'
		'<convert type="ServiceInfo">VideoWidth</convert><convert type="ValueRange">1,99999</convert><convert type="ConditionalShowHide" /></widget>')
	sb.label("Service", [("ServiceInfo", "VideoHeight")], right - 62, lineY, 62, 26, 18, SUB)
	return sb.xml("EMCMediaCenterLines", f"0,{S(720 - height)}", "#ffffffff")


def configFrame():
	"""A list of settings, and a box for the help text below it. Returns the builder and the box."""
	sb = SkinBuilder()
	sb.frame()
	helpHeight = 112
	listHeight = BOTTOM - TOP - helpHeight - 10
	sb.card(M, TOP, W - 2 * M, listHeight)
	sb.rows(M + 6, TOP + 6, W - 2 * M - 12, listHeight - 12, S(36), 'name="config"', f'font="Regular;{S(20)}" secondfont="Regular;{S(20)}"')
	y = BOTTOM - helpHeight
	sb.card(M, y, W - 2 * M, helpHeight)
	return sb, (M + 18, y + 8, W - 2 * M - 36, helpHeight - 16)


def setupSkin():
	sb, box = configFrame()
	sb.label("help", [], *box, 19, DATE, 'valign="center"')
	sb.footer([("key_red", RED), ("key_green", GREEN), ("key_blue", BLUE)])
	return sb.xml("EnhancedMovieCenterMenuLines")


def saveAndCancel(sb, keyboard=False):
	# These screens belong to the image, their keys are sources and not widgets
	sb.footer([(None, RED), (None, GREEN), (None, None), (None, BLUE if keyboard else None)])
	slot = (W - 2 * M) // 4
	for index, name in ((0, "key_red"), (1, "key_green")) + (((3, "key_blue"),) if keyboard else ()):
		sb.label(name, [], M + index * slot + 30, H - 44, slot - 36, 38, 20, KEYTXT, 'valign="center" wrap="ellipsis"')
	# The place for the window with the letters of the number keys
	sb.add(f'<widget name="HelpWindow" position="{S(W - 420)},{S(BOTTOM - 260)}" size="1,1" conditional="HelpWindow" transparent="1" zPosition="1" />')


def pluginSetupSkin():
	"""For the setup pages that EMC opens with the Setup screen of the image."""
	sb, (x, y, w, h) = configFrame()
	sb.text("description", x, y, w, h - 28, 19, DATE, 'valign="center"')
	sb.text("footnote", x, y + h - 26, w, 26, 17, YELLOW)
	saveAndCancel(sb)
	sb.add(f'<widget source="VKeyIcon" render="Pixmap" pixmap="{imagePath("text.png")}" position="{S(W - M - 60)},{S(H - 37)}" size="{S(54)},{S(24)}" alphatest="blend" conditional="VKeyIcon" zPosition="1">'
		'<convert type="ConditionalShowHide" /></widget>')
	return sb.xml("EMCPluginSetupLines")


def renameSkin():
	sb, box = configFrame()
	sb.text("Path", *box, 19, DATE, 'valign="center"')
	saveAndCancel(sb, True)
	return sb.xml("MovieRetitleLines")


def templated(rowHeight, columns, fonts):
	"""columns: (index of the text, x, width, font, colour, right), in the units of this file."""
	entries = ", ".join(f"MultiContentEntryText(pos=({S(x)}, 0), size=({S(w)}, {rowHeight}), font={font}, flags=RT_HALIGN_{'RIGHT' if right else 'LEFT'}|RT_VALIGN_CENTER, "
		f"text={index}, color=0x{color[1:]}, color_sel=0xffffff)" for index, x, w, font, color, right in columns)
	sizes = ", ".join(f'gFont("Regular", {S(size)})' for size in fonts)
	return f'<convert type="TemplatedMultiContent">{{"template": [{entries}], "fonts": [{sizes}], "itemHeight": {rowHeight}}}</convert>'


def menuSkin():
	"""The entries are (text, function, number, text on the right, ...)."""
	sb = SkinBuilder(740, 612)
	sb.border()
	sb.label("title", [], 22, 12, 696, 44, 26, TXT, 'valign="center" wrap="ellipsis"')
	sb.bar(M, 66, 740 - 2 * M, 1, LINE)
	sb.card(M, TOP, 740 - 2 * M, 492)
	columns = [(2, 14, 30, 1, HILITE, False), (0, 50, 470, 0, TXT, False), (3, 525, 140, 1, SUB, True)]
	sb.rows(M + 6, TOP + 6, 740 - 2 * M - 12, 480, S(40), 'source="menu" render="Listbox"', "", templated(S(40), columns, (21, 18)))
	sb.label("hint", [], 22, 572, 696, 34, 17, SUB, 'valign="center" wrap="ellipsis"')
	return sb.xml("EMCMenuLines")


def nextEpisodePosition(aboveInfoBar):
	return S(850), S(396 if aboveInfoBar else 578)


def nextEpisodeSkin():
	"""A small box over the running movie."""
	w, h = 400, 112
	sb = SkinBuilder(w, h, glass=False)
	sb.border()
	sb.text("question", 16, 10, 300, 26, 17, SUB, 'valign="center" wrap="ellipsis"')
	sb.text("seconds", w - 86, 10, 70, 26, 17, HILITE, 'halign="right" valign="center"')
	sb.text("episode", 16, 38, w - 32, 30, 20, TXT, 'valign="center" wrap="ellipsis"')
	for key, answer, x, color in (("ok", "yes", 16, ACCENT), ("exit", "no", 190, LINE)):
		sb.bar(x, 76, 64, 24, color)
		sb.text(key, x, 76, 64, 24, 15, "#ffffff", 'halign="center" valign="center"')
		sb.text(answer, x + 74, 76, 94, 24, 16, TXT, 'valign="center" wrap="ellipsis"')
	x, y = nextEpisodePosition(False)
	return sb.xml("EMCNextEpisodeLines", f"{x},{y}").replace("<screen ", '<screen zPosition="20" ', 1)


def sortSeriesSkin():
	"""The question whether a series gets a folder."""
	w, h = 620, 276
	sb = SkinBuilder(w, h)
	sb.border()
	sb.text("question", 28, 16, w - 56, 34, 22, TXT, 'valign="center" wrap="ellipsis"')
	sb.text("series", 28, 52, w - 56, 30, 20, HILITE, 'valign="center" wrap="ellipsis"')
	sb.text("text", 28, 82, w - 56, 26, 17, DATE, 'valign="center" wrap="ellipsis"')
	sb.bar(28, 118, w - 56, 1, LINE)
	sb.rows(20, 130, w - 40, 126, S(42), 'source="menu" render="Listbox"', "", templated(S(42), [(0, 14, w - 68, 0, TXT, False)], (20,)))
	return sb.xml("EMCSortSeriesLines")


def helpSkin():
	sb = SkinBuilder()
	sb.frame()
	height = H - M - TOP
	sb.card(M, TOP, W - 2 * M, height)
	columns = [(0, 14, 790, 0, TXT, False), (1, 810, 290, 0, HILITE, True)]
	sb.rows(M + 6, TOP + 6, W - 2 * M - 12, height - 12, S(36), 'source="menu" render="Listbox"', "", templated(S(36), columns, (20,)))
	return sb.xml("EMCHelpLines")


def textSkin():
	sb = SkinBuilder()
	sb.frame()
	height = H - M - TOP
	sb.card(M, TOP, W - 2 * M, height)
	sb.text("text", M + 18, TOP + 14, W - 2 * M - 36, height - 28, 21, TXT)
	return sb.xml("EMCTextLines")


def playlistSkin():
	width, height = 900, 600
	sb = SkinBuilder(width, height)
	sb.frame()
	sb.card(M, TOP, width - 2 * M, height - 58 - TOP)
	# The rows of this list have a fixed height in EMC, only the colours and widths come from the skin
	rowHeight = max(30, S(24))
	sb.rows(M + 6, TOP + 6, width - 2 * M - 12, height - 58 - TOP - 12, rowHeight, 'name="playlist"',
		f'posFont="Regular;{S(20)}" nameFont="Regular;{S(20)}" posWidth="{S(44)}" nameWidth="{S(750)}" posColor="{SUB}" posColorSel="#ffffff" nameColor="{TXT}" nameColorSel="#ffffff"')
	sb.footer([("cancel", RED), ("save", GREEN), ("delete", YELLOW), ("deleteall", BLUE)])
	return sb.xml("EMCPlaylistLines")


def fileBrowserSkin():
	width, height = 900, 600
	sb = SkinBuilder(width, height)
	sb.frame()
	sb.card(M, TOP, width - 2 * M, height - 58 - TOP)
	sb.rows(M + 6, TOP + 6, width - 2 * M - 12, height - 58 - TOP - 12, S(30), 'name="filelist"')
	sb.footer([("cancel", RED), ("open", GREEN)], 4)
	return sb.xml("EMCFileBrowserLines")


def coverSearchSkin():
	sb = SkinBuilder()
	sb.frame()
	height = BOTTOM - TOP
	leftWidth = 260
	sb.card(M, TOP, leftWidth, height)
	x, w = M + 16, leftWidth - 32
	sb.text("info", x, TOP + 8, w, 26, 18, HILITE, 'halign="center" wrap="ellipsis"')
	sb.pixmap("poster", x, TOP + 40, w, w * 3 // 2)
	for index, name in enumerate(("exist", "no_poster", "download")):
		sb.text(name, x, TOP + 394 + index * 28, w, 26, 18, TXT)
	x = M + leftWidth + GAP
	w = W - M - x
	sb.card(x, TOP, w, height)
	sb.text("m_info", x + 14, TOP + 8, w - 28, 32, 22, TXT, 'valign="center" wrap="ellipsis"')
	sb.bar(x + 10, TOP + 46, w - 20, 1, LINE)
	sb.rows(x + 6, TOP + 52, w - 12, height - 52 - 44, S(30), 'name="menulist"')
	sb.text("done_msg", x + 14, BOTTOM - 38, w - 28, 30, 18, YELLOW, 'halign="right" valign="center"')
	sb.footer([("ButtonRedText", RED), ("ButtonGreenText", GREEN), ("Manage Cover", YELLOW), ("Setup", "menu.png", 54), ("Single search", "ok.png", 54)])
	return sb.xml("EMCImdbScanLines")


def coverSelectSkin():
	sb = SkinBuilder()
	sb.frame()
	bottom = BOTTOM
	height = bottom - TOP
	leftWidth = 290
	sb.card(M, TOP, leftWidth, height)
	x, w = M + 16, leftWidth - 32
	sb.pixmap("poster", x, TOP + 16, w, w * 3 // 2)
	sb.text("info", x, TOP + 16 + w * 3 // 2 + 10, w, 100, 19, YELLOW, 'halign="center" valign="center"')
	x = M + leftWidth + GAP
	w = W - M - x
	sb.card(x, TOP, w, height)
	sb.text("m_info", x + 14, TOP + 8, w - 28, 32, 22, TXT, 'valign="center" wrap="ellipsis"')
	sb.bar(x + 10, TOP + 46, w - 20, 1, LINE)
	sb.rows(x + 6, TOP + 52, w - 12, height - 58, S(30), 'name="menulist"')
	sb.footer([(None, None), ("ButtonGreenText", GREEN), (None, None)])
	return sb.xml("getCoverLines")


def movieInfoSkin():
	width, height = 1000, 640
	sb = SkinBuilder(width, height)
	sb.frame()
	bottom = height - 58
	leftWidth = 250
	sb.card(M, TOP, leftWidth, bottom - TOP)
	x, w = M + 16, leftWidth - 32
	sb.pixmap("previewcover", x, TOP + 16, w, w * 3 // 2)
	starWidth, starHeight = (200, 20) if scale() >= 1.5 else (218, 22)
	starX = M + (leftWidth - starWidth) // 2
	starY = TOP + 16 + w * 3 // 2 + 14
	sb.add(f'<widget name="starsbg" pixmap="{imagePath("starsbar_empty.png")}" position="{S(starX)},{S(starY)}" size="{S(starWidth)},{S(starHeight)}" alphatest="blend" zPosition="1" />')
	sb.add(f'<widget name="stars" pixmap="{imagePath("starsbar_filled.png")}" position="{S(starX)},{S(starY)}" size="{S(starWidth)},{S(starHeight)}" transparent="1" zPosition="2" />')
	sb.text("rating", x, starY + 30, 90, 26, 17, SUB)
	sb.text("ratingtxt", x + 90, starY + 30, w - 90, 26, 17, TXT, 'halign="right"')

	x = M + leftWidth + GAP
	w = width - M - x
	sb.card(x, TOP, w, bottom - TOP)
	sb.text("movie_name", x + 14, TOP + 8, w - 28, 32, 20, HILITE, 'valign="center" wrap="ellipsis"')
	sb.bar(x + 10, TOP + 46, w - 20, 1, LINE)
	factsY = bottom - 108
	sb.rows(x + 6, TOP + 52, w - 12, bottom - TOP - 58, S(34), 'name="previewlist"', f'font="Regular;{S(20)}"')
	sb.text("contenttxt", x + 14, TOP + 54, w - 28, factsY - TOP - 62, 19, TXT)
	sb.bar(x + 10, factsY - 2, w - 20, 1, LINE)
	for index, name in enumerate(("runtime", "genre", "country", "release")):
		rowY = factsY + 4 + index * 25
		sb.text(name, x + 14, rowY, 180, 24, 17, SUB)
		sb.text(name + "txt", x + 200, rowY, w - 214, 24, 17, TXT, 'wrap="ellipsis"')
	sb.footer([("setup", "menu.png", 54), ("save", "ok.png", 54)], 3)
	# Green covers OK when the movie information can be saved
	slot = (width - 2 * M) // 3
	sb.add(f'<widget name="key_green" pixmap="{imagePath("key_green.png")}" position="{S(M + slot + 4)},{S(height - 37)}" size="{S(54)},{S(24)}" alphatest="blend" zPosition="3" />')
	return sb.xml("MovieInfoTMDbLines")


def buildSkin(build):
	global noPictures
	try:
		return build()
	except OSError as err:
		print(f"[EMC] No glass style: {err}")
		noPictures = True
		return build()


def applyTo(screen, build):
	"""Give the screen this look when the style is active. Call it after the screen has set its skinName."""
	if isActive():
		screen.skin = buildSkin(build)
		# A name of its own, or the skin of the image would replace it
		screen.skinName = [fromstring(screen.skin).attrib["name"]]


def boldFont():
	"""The bold font of the display screens. Not every image has one, so it comes with EMC."""
	global boldName
	if boldName is None:
		boldName = "Regular"
		try:
			filename = PLUGIN_DIR + "fonts/OpenSans-Bold.ttf"
			if exists(filename):
				addFont(filename, "EMCModBold", 100, 0, 0)
				boldName = "EMCModBold"
		except Exception as err:
			print(f"[EMC] No bold font: {err}")
	return boldName


def themedDisplay(xml):
	"""The file has the colours of the blue theme."""
	if themeName() == "blue":
		return xml
	useTheme()
	for blue, color in (("#101c40", CARD), ("#3d63d8", ACCENT), ("#2b3f7d", LINE), ("#6f93ff", ACCENT), ("#e9eefc", TXT), ("#9aa7e8", SUB), ("#8fb2ff", HILITE)):
		xml = xml.replace(blue, color)
	return sub(r'img_lines_fhd/(\w+\.png)', lambda image: themed("img_lines_fhd/", image.group(1)), xml)


def displaySkin(name):
	"""The front display screen with this name that has the size of the display, or None.

	Enigma2 has only one id for the display of a box, so the id in the file cannot tell the sizes apart."""
	try:
		size = getDesktop(DISPLAY_SKIN_ID).size()
		wanted = f"{size.width()},{size.height()}"
		for screen in parse(PLUGIN_DIR + "CoolSkin/EMCMediaCenter_LCD.xml").getroot().iter("screen"):
			if screen.attrib.get("name") == name and screen.attrib.get("size", "").replace(" ", "") == wanted:
				screen.attrib.pop("id", None)
				screen.attrib["name"] = name + "Lines"
				return themedDisplay(tostring(screen, encoding="unicode")).replace("EMCModBold;", boldFont() + ";")
	except Exception as err:
		print(f"[EMC] No front display skin: {err}")
	return None


def applyToDisplay(screen, name):
	"""With this style the display screen of EMC comes first, otherwise the one of the image."""
	screen.skinName = [name]
	skin = displaySkin(name)
	if skin:
		screen.skin = skin
		if isActive():
			screen.skinName = [name + "Lines"]
