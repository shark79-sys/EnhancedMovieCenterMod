# The keys for the quick jumps and how far they jump, in the info bar of the player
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

from Components.config import config
from Components.Label import Label
from enigma import eServiceReference, eTimer
from skin import parseColor

from . import _
from . import LineSkin

KEYS = LineSkin.JUMP_KEYS	# in the order of the row
SHOWN = 3000		# milliseconds, as long as the pressed key is marked


def widthText(seconds):
	return _("%d s") % seconds if seconds < 60 or seconds % 60 else _("%d min") % (seconds // 60)


def jumpWidths():
	"""{key: seconds}, as set in the image. Empty if the image does not have these settings."""
	widths = {}
	for name, back, forward in (("13", 1, 3), ("46", 4, 6), ("79", 7, 9)):
		try:
			seconds = int(getattr(config.seek, "selfdefined_" + name).value)
		except (AttributeError, KeyError, TypeError, ValueError):
			return {}
		widths[back], widths[forward] = -seconds, seconds
	return widths


class JumpKeys:
	"""For the player, in front of InfoBarSeek in the list of its base classes."""

	def __init__(self):
		self.jumpKey = None
		for key in KEYS:
			self[f"jumpMark{key}"] = Label("")
			self[f"jumpKey{key}"] = Label("")
			self[f"jumpText{key}"] = Label("")
			self[f"jumpMark{key}"].hide()
		self.jumpColors = [parseColor(color) for color in (LineSkin.HILITE, LineSkin.SUB, "#ffffff")]
		self.jumpTimer = eTimer()
		self.jumpTimer.callback.append(self.unmarkJump)
		self.onShow.append(self.showJumpKeys)
		self.onClose.append(self.jumpTimer.stop)

	def showJumpKeys(self):
		# A DVD shows the chapter in this place
		dvd = self.service and self.service.type == eServiceReference.idServiceDVD
		widths = {} if dvd else jumpWidths()
		for key in KEYS:
			seconds = widths.get(key)
			self[f"jumpKey{key}"].setText(str(key) if seconds else "")
			self[f"jumpText{key}"].setText(("+ " if seconds > 0 else "\u2212 ") + widthText(abs(seconds)) if seconds else "")
			for name in ("jumpKey", "jumpText"):
				if seconds:
					self[f"{name}{key}"].show()
				else:
					self[f"{name}{key}"].hide()
			if not seconds:
				self[f"jumpMark{key}"].hide()

	def markJump(self, key):
		if self.jumpKey is not None and self.jumpKey != key:
			self.colorJump(self.jumpKey, False)
		self.jumpKey = key
		self.colorJump(key, True)
		self.jumpTimer.start(SHOWN, True)

	def unmarkJump(self):
		if self.jumpKey is not None:
			self.colorJump(self.jumpKey, False)
			self.jumpKey = None

	def colorJump(self, key, marked):
		if marked:
			self[f"jumpMark{key}"].show()
		else:
			self[f"jumpMark{key}"].hide()
		for name, color in (("jumpKey", 0), ("jumpText", 1)):
			label = self[f"{name}{key}"].instance
			if label:
				label.setForegroundColor(self.jumpColors[2 if marked else color])

	def doSeekRelative(self, pts):
		"""All jumps come here, also those of the other keys."""
		if not (self.service and self.service.type == eServiceReference.idServiceDVD):
			for key, seconds in jumpWidths().items():
				if pts and pts == seconds * 90000:
					self.markJump(key)
					break
		super().doSeekRelative(pts)
