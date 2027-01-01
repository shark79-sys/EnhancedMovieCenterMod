# EMCModShortInfo
# Copyright (C) 2026 shark79. GPL-3.0-or-later, see LICENSE.
#
# The short description of a movie in one line, and its size. Recordings often repeat the title at its beginning.

import re

from Components.Converter.MovieInfo import MovieInfo
from Components.Sources.EMCModServiceEvent import TextEvent


class EMCModShortInfo(MovieInfo):
	def __init__(self, type):
		self.what = type		# ShortDescription, FileSize, or RowSize: the size of a folder
		MovieInfo.__init__(self, "FileSize" if type == "RowSize" else type)

	def getText(self):
		event = self.source.event
		if isinstance(event, TextEvent):
			# A row that is no movie. What MovieInfo tells about a folder differs between the images.
			return {"ShortDescription": event.short, "RowSize": event.size}.get(self.what, "")
		if self.what == "RowSize":
			return ""
		text = MovieInfo.getText(self) or ""
		if self.what != "ShortDescription":
			return text
		name = event and event.getEventName() or ""
		text = re.sub("[\x00-\x1f\x7f-\x9f]+", ", ", text).strip(" ,")
		if name and len(text) > len(name) and text.startswith(name):
			text = text[len(name):].lstrip(" ,.:;|-")
		# "D 2024Altersfreigabe": the line break got lost
		return re.sub(r"(?<=\b\d{4})(?=[A-Z\u00c4\u00d6\u00dc])", ", ", text)

	text = property(getText)
