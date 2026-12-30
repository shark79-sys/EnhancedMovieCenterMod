# EMCModShortInfo
# Copyright (C) 2026 shark79. GPL-3.0-or-later, see LICENSE.
#
# The short description of a movie in one line. Recordings often repeat the title at its beginning.

import re

from Components.Converter.MovieInfo import MovieInfo


class EMCModShortInfo(MovieInfo):
	def __init__(self, type):
		MovieInfo.__init__(self, type)

	def getText(self):
		text = MovieInfo.getText(self) or ""
		event = self.source.event
		name = event and event.getEventName() or ""
		text = re.sub("[\x00-\x1f\x7f-\x9f]+", ", ", text).strip(" ,")
		if name and len(text) > len(name) and text.startswith(name):
			text = text[len(name):].lstrip(" ,.:;|-")
		# "D 2024Altersfreigabe": the line break got lost
		return re.sub(r"(?<=\b\d{4})(?=[A-Z\u00c4\u00d6\u00dc])", ", ", text)

	text = property(getText)
