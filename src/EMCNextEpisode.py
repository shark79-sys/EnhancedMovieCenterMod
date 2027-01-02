# The small question for the next episode while the movie is still running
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

from Components.ActionMap import ActionMap
from Components.config import config
from Components.Label import Label
from enigma import eServiceReference, ePoint, eTimer
from Screens.Screen import Screen

from . import _
from . import LineSkin
from .EMCLibrary import library
from .EMCProgramme import programmeOf
from .MovieCenter import getPlayerService
from .RecordingsControl import getRecording

SECONDS = 15
BACK = 60 * 90000		# so far before the end the question comes again
NEAR = 10 * 90000


class EMCNextEpisode(Screen):
	"""Only shows something. The keys belong to the player, so that all others still work."""

	def __init__(self, session):
		Screen.__init__(self, session)
		self.skin = LineSkin.buildSkin(LineSkin.nextEpisodeSkin)
		self.skinName = ["EMCNextEpisodeLines"]
		self["question"] = Label(_("Play the next episode?"))
		self["seconds"] = Label("")
		self["episode"] = Label("")
		self["ok"] = Label("OK")
		self["yes"] = Label(_("Yes"))
		self["exit"] = Label("EXIT")
		self["no"] = Label(_("No"))

	def update(self, seconds, aboveInfoBar):
		self["seconds"].setText(_("%d s") % seconds)
		if self.instance:
			self.instance.move(ePoint(*LineSkin.nextEpisodePosition(aboveInfoBar)))


class NextEpisode:
	"""For the player: starts the movie at the programme and asks for the next episode at its end."""

	def __init__(self):
		self.nextBox = None
		self.nextService = None		# the episode in the box, None if the box is closed
		self.nextSeconds = 0
		self.nextAtEnd = False		# the movie is over, there is nothing left to play
		self.nextAsked = False
		self.nextProgramme = (None, None, None)		# (what it was made from, start, end)
		self.programmeEnded = False		# played beyond the end of the programme
		self.beforeEnd = False
		self.startWanted = None		# (pts, tries)
		# "hold" keeps the pressed key away from the player, which would close
		self["NextEpisodeActions"] = ActionMap(["EMCModNextEpisodeActions"], {
			"ok": lambda: self.closeNextEpisode(True),
			"cancel": lambda: self.closeNextEpisode(False),
			"hold": lambda: None}, -10)
		self["NextEpisodeActions"].setEnabled(False)
		self.nextTimer = eTimer()
		self.nextTimer.callback.append(self.checkEpisode)
		self.nextTimer.start(1000)
		self.onClose.append(self.leaveNextEpisode)

	def leaveNextEpisode(self):
		self.nextTimer.stop()
		self.hideNextEpisode()
		if self.nextBox:
			self.session.deleteDialog(self.nextBox)
			self.nextBox = None

	def resetNextEpisode(self):
		"""Another movie begins."""
		self.hideNextEpisode()
		self.nextAsked = self.programmeEnded = self.beforeEnd = False
		self.nextProgramme = (None, None, None)
		self.startWanted = None

	def programme(self):
		"""(start, end), from the marks of this recording."""
		if not self.service or self.service.type != eServiceReference.idDVB:
			return None, None
		path, length = self.service.getPath(), self.getSeekLength()
		# The length grows while it is being recorded
		key = (path, bool(length), tuple(self.cut_list))
		if self.nextProgramme[0] != key:
			self.nextProgramme = (key, *programmeOf(path, self.cut_list, length, self.CUT_TYPE_MARK, self.CUT_TYPE_SAVEDLAST))
		return self.nextProgramme[1:]

	def startAt(self, pts):
		self.doSeek(pts)
		self.startWanted = (pts, 2)

	def checkEpisode(self):
		"""Every second."""
		if not self.service or getattr(self, "is_closing", True):
			return
		position = self.getSeekPlayPosition()
		if self.startWanted and position and not self.isPaused():
			# Some images ignore a jump as long as the movie has not really begun
			pts, tries = self.startWanted
			if position < pts - NEAR and tries:
				self.doSeek(pts)
				self.startWanted = (pts, tries - 1)
			else:
				self.startWanted = None
			return
		if self.nextService:
			self.countDown(position)
			return
		if self.nextAtEnd or not position or not library.episodes.get(self.service.getPath()):
			return
		end = self.programme()[1]
		if end is None or getRecording(self.service.getPath()):
			return
		if position < end:
			self.beforeEnd, self.programmeEnded = True, False
			if position < end - BACK:
				self.nextAsked = False
		elif self.beforeEnd:
			self.programmeEnded = True
			if not self.nextAsked and self.execing and not self.playall and self.playcount + 1 >= len(self.playlist):
				self.askNextEpisode(False)

	def isPaused(self):
		return self.seekstate == self.SEEK_STATE_PAUSE

	def askNextEpisode(self, atEnd):
		"""Returns whether the question is shown."""
		if self.nextService:
			self.nextAtEnd = self.nextAtEnd or atEnd		# the movie ended while the question was shown
			return True
		if self.nextAsked:
			return False
		found = config.EMCMod.next_episode.value != "off" and self.service and library.nextEpisode(self.service.getPath())
		if not found:
			return False
		path, _name, ext, episode = found
		self.nextAsked, self.nextAtEnd = True, atEnd
		self.nextService, self.nextSeconds = getPlayerService(path, library.episodeName(path, episode), ext), SECONDS
		if not self.nextBox:
			self.nextBox = self.session.instantiateDialog(EMCNextEpisode)
		self.nextBox["episode"].setText(library.episodeName(path, episode))
		self.nextBox.update(SECONDS, self.shown)
		self.nextBox.show()
		self["NextEpisodeActions"].setEnabled(True)
		return True

	def countDown(self, position):
		if self.nextAtEnd:
			if not self.endReached:
				# Somebody has jumped back
				self.hideNextEpisode()
				return
		else:
			end = self.programme()[1]
			if end is not None and position and position < end:
				self.hideNextEpisode()
				return
		if not self.execing:
			# The movie list or a menu is open
			self.nextBox.hide()
			return
		self.nextBox.show()
		if self.nextAtEnd or not self.isPaused():
			self.nextSeconds -= 1
		if self.nextSeconds <= 0:
			self.closeNextEpisode(config.EMCMod.next_episode.value == "play")
		else:
			self.nextBox.update(self.nextSeconds, self.shown)

	def hideNextEpisode(self):
		self.nextService, self.nextAtEnd = None, False
		if self.nextBox:
			self.nextBox.hide()
		self["NextEpisodeActions"].setEnabled(False)

	def closeNextEpisode(self, answer):
		service, atEnd = self.nextService, self.nextAtEnd
		if service:
			self.hideNextEpisode()
			self.nextEpisodeAnswered(service, answer, atEnd)
