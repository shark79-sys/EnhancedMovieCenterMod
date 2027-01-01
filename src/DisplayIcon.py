# The picture next to the title on the front display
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
#	For more information on the GNU General Public License see:
#	<http://www.gnu.org/licenses/>.
#

from os.path import basename, splitext

from Components.config import config
from Components.Pixmap import Pixmap
from enigma import ePicLoad, eServiceReference, eTimer
from Tools.Directories import fileExists

from .CommonSupport import extAudio, extBlu, extDvd, extPlaylist, extTS, plyAll, plyVLC
from .EMCMountPoints import mountPoints
from . import LineSkin
from .LineSkin import PLUGIN_DIR
from .MovieCenter import cmtBME2, cmtBMEMC, cmtCont, cmtDir, cmtLRec, cmtSearch, cmtSeries, cmtTrash, cmtUp, cmtVLC, findPicon, getProgress, isDirLocked, movieFileCache, vlcDir, vlcSrv


def iconFile(name):
	return PLUGIN_DIR + LineSkin.themed("img_lines_lcd/", name + ".png")


FOLDERS = {
	cmtVLC: "vlc", vlcSrv: "vlc", vlcDir: "vlcdir", cmtLRec: "virtual", cmtCont: "movie_watching", cmtSearch: "search", cmtSeries: "series", cmtUp: "back",
	cmtBME2: "e2bookmark", cmtBMEMC: "emcbookmark"}


def recordingPicon(path):
	"""The channel logo of a recording, or None. The channel is the first line of the .meta file."""
	if splitext(path)[1].lower() not in extTS:
		return None
	try:
		with open(path + ".meta", encoding="utf-8", errors="ignore") as meta:
			ref = meta.readline().strip()
	except OSError:
		return None
	picon = ref and findPicon(eServiceReference(ref).toString())
	return picon if picon and basename(picon) != "picon_default.png" else None


def mediaIcon(ext):
	if ext in plyVLC:
		return "vlc"
	if ext in extAudio:
		return "music"
	if ext in extDvd:
		return "dvd_default"
	if ext in extBlu:
		return "brd_default"
	if ext in extPlaylist:
		return "playlist"
	return "movie_default"


def movieIcon(movies, service, path, length, ext):
	"""The icon that the row has in the list."""
	if movies.recControl.isRecording(path):
		return "movie_rec"
	if movies.recControl.isCutting(path):
		return "movie_cut"
	icon = mediaIcon(ext)
	if icon in ("movie_default", "dvd_default") and config.EMCMod.movie_progress.value:
		progress = getProgress(service, length, isFile=ext not in extDvd)[0]
		if progress >= int(config.EMCMod.movie_finished_percent.value):
			return icon.replace("default", "finished")
		if progress >= int(config.EMCMod.movie_watching_percent.value):
			return icon.replace("default", "watching")
	return icon


def folderIcon(path, ext, sleeping):
	if ext == cmtTrash:
		values = movieFileCache.getCountSizeFromCache(path)
		return "trashcan_full" if values and values[0] else "trashcan"
	if ext == cmtDir and not sleeping and isDirLocked(path):
		return "dir_locked"
	return FOLDERS.get(ext, "dir")


def selectionIcon(movies):
	"""The file with the picture for the selected row of the list."""
	service, path, length, ext, piconpath = [movies.getListEntry(movies.getCurrentIndex())[i] for i in (0, 4, 6, 7, 11)]
	sleeping = config.EMCMod.limit_fileops_noscan.value and mountPoints.isExtHDDSleeping(path, movies)
	if ext not in plyAll:
		return iconFile(folderIcon(path, ext, sleeping))
	if piconpath:
		return piconpath
	if sleeping:
		return iconFile(mediaIcon(ext))
	return recordingPicon(path) or iconFile(movieIcon(movies, service, path, length, ext))


def playerIcon(service):
	path = service.getPath()
	return recordingPicon(path) or iconFile(mediaIcon(splitext(path)[1].lower()))


class DisplayIcon:
	"""For the display screens. A skin without the widget "icon" shows no picture."""

	def __init__(self):
		self["icon"] = Pixmap()
		self.iconFile = None
		self.iconLoader = None

	def showIcon(self, filename):
		icon = self["icon"].instance
		if not icon or filename == self.iconFile:
			return
		self.iconFile = filename
		picture = None
		if filename and fileExists(filename):
			size = icon.size()
			self.iconLoader = ePicLoad()
			self.iconLoader.setPara((size.width(), size.height(), 1, 1, False, 1, "#00" + LineSkin.THEMES[LineSkin.themeName()][1][1:]))
			if self.iconLoader.startDecode(filename, 0, 0, False) == 0:
				picture = self.iconLoader.getData()
		if picture is not None:
			icon.setPixmap(picture)
			self["icon"].show()
		else:
			self["icon"].hide()


class SelectionIcon(DisplayIcon):
	"""Follows the selection in the movie list."""

	def __init__(self, movies):
		DisplayIcon.__init__(self)
		self.iconMovies = movies
		self.iconTimer = eTimer()
		self.iconTimer.callback.append(self.updateIcon)
		movies.onSelectionChanged.append(self.startIconTimer)
		self.onShow.append(self.startIconTimer)
		self.onClose.append(self.endIcon)

	def startIconTimer(self):
		# Not for every row while scrolling
		self.iconTimer.start(150, True)

	def endIcon(self):
		self.iconTimer.stop()
		self.iconTimer.callback.remove(self.updateIcon)
		if self.startIconTimer in self.iconMovies.onSelectionChanged:
			self.iconMovies.onSelectionChanged.remove(self.startIconTimer)

	def updateIcon(self):
		if not self["icon"].instance:
			return
		try:
			filename = selectionIcon(self.iconMovies)
		except Exception as err:
			# An empty list, or a file that has just been removed
			print(f"[EMC] No picture for the display: {err}")
			filename = None
		self.showIcon(filename)
