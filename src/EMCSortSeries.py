# Asks once for every series whether its episodes are moved into a folder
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

from time import monotonic

from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.Sources.List import List
from Screens.Screen import Screen

from . import _
from . import LineSkin

GUARD = 1		# seconds, the question comes by itself and OK may have been meant for the list


class EMCSortSeries(Screen):
	"""Closes with True, False (never ask again) or None (later)."""

	def __init__(self, session, name, count):
		Screen.__init__(self, session)
		self.skin = LineSkin.buildSkin(LineSkin.sortSeriesSkin)
		self.skinName = ["EMCSortSeriesLines"]
		self.opened = monotonic()
		self["question"] = Label(_("Move the series into a folder of its own?"))
		self["series"] = Label(name)
		self["text"] = Label(_("%d episodes. New ones are then moved there by themselves.") % count)
		self["menu"] = List([(_("Yes, move them"), True), (_("No, do not ask again for this series"), False), (_("Later"), None)])
		self["actions"] = ActionMap(["OkCancelActions"], {"ok": self.choose, "cancel": lambda: self.close(None)}, -1)

	def choose(self):
		current = self["menu"].getCurrent()
		if current and monotonic() - self.opened > GUARD:
			self.close(current[1])
