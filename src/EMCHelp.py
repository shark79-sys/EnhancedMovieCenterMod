# The pages with help and other texts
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

# A page of its own, so the help looks and works the same with every image.

from gettext import dgettext
from xml.etree.ElementTree import parse

from Components.ActionMap import ActionMap
from Components.ScrollLabel import ScrollLabel
from Components.Sources.List import List
from Screens.Screen import Screen

from . import _
from . import LineSkin

CONTEXT = "EMCModPluginMovieSelectionActions"
KEY_NAMES = {
	"PLAYPAUSE": "PLAY/PAUSE", "CHANNELUP": "CH+", "CHANNELDOWN": "CH-", "PREVIOUS": "|<", "NEXT": ">|",
	"VIDEO": "VIDEO/PVR", "TEXT": "TXT", "RADIO": "RADIO", "RECORD": "REC"}
# The same function on a second key that the usual remote controls do not have
HIDDEN = ("KEY_HOME", "KEY_ESC", "KEY_ENTER", "KEY_FILE", "KEY_MEDIA", "KEY_PVR", "KEY_EPG")


def keysOfActions():
	"""{action: "RED (long)"} from our own key map."""
	# The image has translations for the names of these keys
	names = {key: dgettext("enigma2", key.capitalize()) for key in ("RED", "GREEN", "YELLOW", "BLUE", "UP", "DOWN", "LEFT", "RIGHT")}
	keys = {}
	for context in parse(LineSkin.PLUGIN_DIR + "keymap.xml").getroot().iter("map"):
		if context.get("context") != CONTEXT:
			continue
		for key in context.iter("key"):
			if key.get("id") in HIDDEN:
				continue
			name = key.get("id").replace("KEY_", "")
			name = names.get(name) or KEY_NAMES.get(name, name)
			if "l" in key.get("flags", ""):
				name = _("%s long") % name
			keys.setdefault(key.get("mapto"), []).append(name)
	return {action: ", ".join(dict.fromkeys(texts)) for action, texts in keys.items()}


class EMCHelp(Screen):
	"""All keys of the movie list, only to read."""

	def __init__(self, session, helpList):
		Screen.__init__(self, session)
		self.skin = LineSkin.buildSkin(LineSkin.helpSkin)
		self.skinName = ["EMCHelpLines"]
		keys = keysOfActions()
		entries = []
		for _actionMap, context, actions in helpList:
			for action, text in actions:
				if callable(text):
					text = text()
				if context == CONTEXT and text and text != "-" and action in keys:
					entries.append((str(text), keys[action]))
		self["menu"] = List(entries)
		self["actions"] = ActionMap(["OkCancelActions"], {"ok": lambda: None, "cancel": self.close}, -1)
		self.onLayoutFinish.append(lambda: self.setTitle(_("Keys and functions")))


class EMCText(Screen):
	"""A page with a longer text."""

	def __init__(self, session, title, text):
		Screen.__init__(self, session)
		self.skin = LineSkin.buildSkin(LineSkin.textSkin)
		self.skinName = ["EMCTextLines"]
		self["text"] = ScrollLabel(text)
		self["actions"] = ActionMap(["OkCancelActions", "DirectionActions"], {
			"ok": self.close, "cancel": self.close,
			"up": self["text"].pageUp, "down": self["text"].pageDown,
			"left": self["text"].pageUp, "right": self["text"].pageDown}, -1)
		self.onLayoutFinish.append(lambda: self.setTitle(title))


def tips():
	return "\n\n".join((
		_("Mark several movies with the VIDEO key. Copy, move, delete and cover search then work for all of them."),
		_("A folder for a series: mark the episodes, then choose \"Create directory\" in the menu. EMC offers to move the marked movies into it."),
		_("Wrong or no cover: choose \"Cover search\" in the menu. With the green key you can change the search text."),
		_("The functions you use most can be placed at the top of the menu: select the function in its group and press the blue key."),
		_("The keys 1 to 9 open an entry of the menu directly."),
		_("An error? Create an error report in the menu and attach the file to your post in the forum.")))
