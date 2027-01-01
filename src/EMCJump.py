# Adapted jump width: with every change of the direction the jumps get smaller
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

from time import time

from Components.config import config
from Components.Label import Label
from Screens.Screen import Screen
from enigma import eTimer
from skin import parseColor

from . import _
from . import LineSkin

WIDTHS = {"60": (60, 30, 15, 8, 4), "120": (120, 60, 30, 15, 8), "240": (240, 120, 60, 30, 15)}
AGAIN = 12			# seconds without a jump, then it starts with the first width
SHOWN = 3000		# milliseconds
END = 5				# seconds before the end of the movie that are never skipped


def widthText(seconds):
	return _("%d min") % (seconds // 60) if seconds >= 60 else _("%d s") % seconds


class JumpWidth:
	def __init__(self):
		self.step, self.direction, self.last = 0, 0, 0

	def widths(self):
		return WIDTHS[config.EMCMod.jump_first.value]

	def next(self, direction):
		"""The seconds to jump, direction is 1 or -1."""
		now = time()
		if not 0 <= now - self.last < AGAIN:
			self.step = 0
		elif direction != self.direction:
			self.step = min(self.step + 1, len(self.widths()) - 1)
		self.last, self.direction = now, direction
		return self.widths()[self.step]


class EMCJumpBox(Screen):
	"""The small box above the info bar."""

	def __init__(self, session):
		Screen.__init__(self, session)
		self.skin = LineSkin.buildSkin(LineSkin.jumpSkin)
		self.skinName = ["EMCJumpLines"]
		self["text"] = Label("")
		self["caption"] = Label(_("Jump width"))
		for index in range(5):
			self[f"width{index}"] = Label("")
		self.colors = [parseColor(color) for color in (LineSkin.CARD, LineSkin.SUB, LineSkin.ACCENT, "#ffffff")]
		self.timer = eTimer()
		self.timer.callback.append(self.hide)
		self.onClose.append(self.timer.stop)

	def showJump(self, jump):
		text = widthText(jump.widths()[jump.step])
		self["text"].setText("\u00bb " + _("%s forward") % text if jump.direction > 0 else "\u00ab " + _("%s back") % text)
		for index, seconds in enumerate(jump.widths()):
			cell = self[f"width{index}"]
			cell.setText(widthText(seconds))
			if cell.instance:
				back, front = self.colors[2:] if index == jump.step else self.colors[:2]
				cell.instance.setBackgroundColor(back)
				cell.instance.setForegroundColor(front)
		self.show()
		self.timer.start(SHOWN, True)
