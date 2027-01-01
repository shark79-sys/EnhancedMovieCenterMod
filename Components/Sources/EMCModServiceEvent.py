# Copyright (C) 2011 betonme
#
# In case of reuse of this source code please do not remove this copyright.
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

from Components.Element import cached
from Components.Sources.ServiceEvent import ServiceEvent


class EMCModServiceEvent(ServiceEvent):
	def __init__(self, servicecenter):
		ServiceEvent.__init__(self)
		self.servicecenter = servicecenter

	@cached
	def getInfo(self):
		return self.service and self.servicecenter and self.servicecenter.info(self.service)

	info = property(getInfo)

	# For rows of the list that are no movie
	textEvent = None

	@cached
	def getShownEvent(self):
		return self.textEvent or ServiceEvent.event.fget(self)

	event = property(getShownEvent)


class TextEvent:
	"""Texts of our own in the place of the texts of a movie."""

	def __init__(self, name, short="", text="", size="", rows=None):
		"""rows: for a folder, what is in it: [(kind, title, text below)], see EMCModFolderList"""
		self.name, self.short, self.text, self.size, self.rows = name, short, text, size, rows

	def getEventName(self):
		return self.name

	def getShortDescription(self):
		return self.short

	def getExtendedDescription(self):
		return self.text

	def __getattr__(self, name):
		if name.startswith("get"):
			return lambda *args: None
		raise AttributeError(name)
