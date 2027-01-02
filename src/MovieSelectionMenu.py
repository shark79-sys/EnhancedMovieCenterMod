# Modified by shark79, 2026-12-30. See NOTICE for the changes.
#
# Copyright (C) 2011 by Coolman & Swiss-MAD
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
import os
from shlex import quote
import struct

from Components.config import config, configfile
from Components.PluginComponent import plugins
from Components.ActionMap import ActionMap, NumberActionMap
from Components.Sources.List import List
from Components.Sources.StaticText import StaticText
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Screens.LocationBox import LocationBox
from Tools.BoundFunction import boundFunction
from enigma import getDesktop

from .EMCFileCache import movieFileCache
from .EMCTasker import emcTasker, emcDebugOut
from . import _
from .E2Bookmarks import E2Bookmarks
from .EMCBookmarks import EMCBookmarks
from .RogueFileCheck import RogueFileCheck

global extTS, extMedia
from .CommonSupport import extTS, extMedia
from . import LineSkin
from .EMCAutoCover import cleanTitle, searchTitles
from .EMCHelp import EMCHelp, EMCText, tips
from .EMCReport import createReport, lastReport
from .EMCStartup import EMCVersion
from .EMCLibrary import isVirtual
from .EMCUpdate import emcUpdate

cutsParser = struct.Struct('>QI')  # big-endian, 64-bit PTS and 32-bit type

sz_w = getDesktop(0).size().width()

lastIndex = {}		# {page: index}, the menu remembers the place on every page


class MovieMenu(Screen, E2Bookmarks, EMCBookmarks):
	if sz_w == 1920:
		skin = """
		<screen name="EMCMenu" position="center,center" size="840,730" title="EMC menu">
    	<widget source="title" render="Label" position="10,10" size="820,40" font="Regular;35" />
		<widget enableWrapAround="1" position="10,80" render="Listbox" itemHeight="45" scrollbarMode="showOnDemand" size="820,630" source="menu">
            <convert type="StringList" />
        </widget>
	</screen>"""
	else:
		skin = """
		<screen name="EMCMenu" position="center,120" size="620,520" title="EMC menu">
    	<widget source="title" render="Label" position="10,10" size="600,30" font="Regular;24" />
		<widget source="menu" render="Listbox" position="10,60" size="600,450" itemHeight="30" enableWrapAround="1" scrollbarMode="showOnDemand">
			<convert type="StringList" />
		</widget>
	</screen>"""

	def __init__(self, session, menumode, mselection, mlist, service, selections, currentPath, playlist=False, _helplist=None):
		Screen.__init__(self, session)
		LineSkin.applyTo(self, LineSkin.menuSkin)
		self.mode = menumode
		self.mselection = mselection
		self.mlist = mlist
		self.service = service
		self.selections = selections
		self.currentPath = currentPath
		self.plist = playlist
		self.reloadafterclose = False
		self._helplist = _helplist

		self.menu = []
		self.page = None
		self["hint"] = StaticText("")
		if menumode == "normal":
			self["title"] = StaticText("")
			self.functions = {"movie": [], "play": [], "folder": [], "trash": [], "bookmarks": []}
			self.collectFunctions()
			self.showPage("main")

		elif menumode == "plugins":
			self["title"] = StaticText(_("Choose plugin"))
			if self.service is not None:
				for p in plugins.getPlugins(PluginDescriptor.WHERE_MOVIELIST):
					self.menu.append((p.description, boundFunction(self.execPlugin, p)))

		elif menumode == "emcBookmarks":
			self["title"] = StaticText(_("Choose bookmark"))
			bm = self.getEMCBookmarks()
			if bm:
				for line in bm:
					self.menu.append((line, boundFunction(self.close, line)))

		elif menumode == "emcPlaylist":
			self["title"] = StaticText(_("Playlist Options"))
			self.menu.append((_("Show current Playlist"), boundFunction(self.close, "showPlaylist")))
			if service is not None:
				ext = os.path.splitext(service.getPath())[1].lower()
				if ext in extMedia:
					self.menu.append((_("Add to current Playlist"), boundFunction(self.close, "addPlaylist")))
			if self.plist:
				self.menu.append((_("Play current Playlist"), boundFunction(self.close, "playPlaylist")))
				self.menu.append((_("Play random current Playlist"), boundFunction(self.close, "playPlaylistRandom")))
				self.menu.append((_("Delete current Playlist"), boundFunction(self.close, "delPlaylist")))
			self.menu.append((_("Playlist Setup"), boundFunction(self.close, "setupPlaylist")))

		if self.page is None:
			self.menu = [entry + ("", "") for entry in self.menu]
			self["menu"] = List(self.menu)
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"],
			{
				"ok": self.okButton,
				"cancel": self.back,
				"red": self.redButton,
				"blue": self.toggleFavourite,
			})
		self["numbers"] = NumberActionMap(["NumberActions"], {str(number): self.openNumber for number in range(10)})
		self.onShow.append(self.onDialogShow)
		self.onLayoutFinish.append(self.restoreIndex)

	# --- the pages of the menu

	def collectFunctions(self):
		"""The functions that fit to the selected movie or folder, sorted into groups."""
		service, currentPath, mlist = self.service, self.currentPath, self.mlist

		def add(group, name, text, function):
			self.functions[group].append((name, text, function))

		add("movie", "search", _("Search for a movie"), boundFunction(self.close, "search"))

		if os.path.realpath(self.currentPath) != os.path.realpath(config.EMCMod.movie_homepath.value):
			add("folder", "home", _("Movie home"), boundFunction(self.close, "Movie home"))

		if currentPath == config.EMCMod.movie_pathlimit.value:
			add("folder", "dirup", _("Directory up"), boundFunction(self.close, "dirup"))

		add("folder", "reload", _("Reload current directory"), boundFunction(self.close, "reloadwithoutcache"))

		add("play", "playlist", _("Playlist Options"), boundFunction(self.close, "emcPlaylist"))
		if service is not None:
			ext = os.path.splitext(service.getPath())[1].lower()
			if ext in extMedia:
				add("play", "addplaylist", _("Add to current Playlist"), boundFunction(self.close, "addPlaylist"))

		add("play", "playlast", _("Play last"), boundFunction(self.close, "Play last"))

		add("play", "playall", _("Play All"), boundFunction(self.close, "playall"))
		add("play", "shuffle", _("Shuffle All"), boundFunction(self.close, "shuffleall"))

		add("movie", "coversearch", _("Cover search"), boundFunction(self.close, "imdb"))
		add("folder", "coverfolder", _("Cover search for the whole folder"), boundFunction(self.close, "coverfolder"))
		if service is not None:
			path = service.getPath()
			if os.path.isdir(path) and not path == config.EMCMod.movie_trashcan_path.value and not path.endswith(os.sep + '..'):
				add("folder", "foldercover", _("Directory-Cover search"), boundFunction(self.close, "imdbdirectory"))
		if self.selections:
			add("movie", "delete", _("Delete"), boundFunction(self.close, "del", self.selections))
		else:
			add("movie", "delete", _("Delete"), boundFunction(self.close, "del"))

		if config.EMCMod.movie_trashcan_enable.value and os.path.exists(config.EMCMod.movie_trashcan_path.value):
			if service is not None:
				if self.selections:
					add("movie", "deleteforever", _("Delete permanently"), boundFunction(self.close, "delete", self.selections))
				else:
					add("movie", "deleteforever", _("Delete permanently"), boundFunction(self.close, "delete"))
			add("trash", "emptytrash", _("Empty trashcan"), boundFunction(self.emptyTrash))
			add("trash", "trash", _("Go to trashcan"), boundFunction(self.close, "trash"))

		add("movie", "markall", _("Mark all movies"), boundFunction(self.close, "markall"))
		add("folder", "rogue", _("Remove rogue files"), boundFunction(self.remRogueFiles))

		add("movie", "deletecuts", _("Delete cut file(s)"), boundFunction(self.deleteCutFileQ))

		add("folder", "createlink", _("Create link"), boundFunction(self.createLink, currentPath))
		add("folder", "createdir", _("Create directory"), boundFunction(self.createDir, currentPath))

		add("folder", "lock", _("(Un-)Lock Directory"), boundFunction(self.lockDir, currentPath))

		if service is not None:
			if os.path.isfile(service.getPath()):
				# can we use it for both ?
				# selections comes also with one file !!! so we can it use.
				if self.selections:
					add("movie", "copy", _("Copy Files"), boundFunction(self.close, "Copy Movie", self.selections))
					add("movie", "move", _("Move Files"), boundFunction(self.close, "Move Movie", self.selections))
				else:
					add("movie", "copy", _("Copy File"), boundFunction(self.close, "Copy Movie"))
					add("movie", "move", _("Move File"), boundFunction(self.close, "Move Movie"))
			if service.getPath() != config.EMCMod.movie_trashcan_path.value:
				if not service.getPath().endswith("/..") and not service.getPath().endswith("/Latest Recordings"):
					add("movie", "information", _("Download Movie Information"), boundFunction(self.close, "Movie Information"))

		if self.service is not None or self.selections:
			add("movie", "rename", _("Rename selected movie(s)"), boundFunction(self.renameMovies))
			add("movie", "cutmarker", _("Remove cut list marker"), boundFunction(self.remCutListMarker))
			add("movie", "resetmarker", _("Reset marker from selected movie(s)"), boundFunction(self.resMarker))
			show_plugins = True
			if self.selections:
				for service in self.selections:
					ext = os.path.splitext(service.getPath())[1].lower()
					if ext not in extTS:
						show_plugins = False
						break
			else:
				ext = os.path.splitext(self.service.getPath())[1].lower()
				if ext not in extTS:
					show_plugins = False
			if show_plugins:
				# Only valid for ts files: CutListEditor, DVDBurn, ...
				for p in plugins.getPlugins(PluginDescriptor.WHERE_MOVIELIST):
					add("movie", "plugin:" + str(p.name).replace(",", " "), p.description or p.name, boundFunction(self.execPlugin, p))
				# add new TagEditor
				try:
					from Screens.TagEditor import TagEditor
					add("movie", "tags", _("Edit Tags"), boundFunction(self.do_tageditor, self.service))
				except ImportError:
					pass

		add("bookmarks", "e2open", _("Open E2 Bookmark path"), boundFunction(self.close, "openE2Bookmarks"))
		if not self.isE2Bookmark(currentPath):
			add("bookmarks", "e2add", _("Add directory to E2 Bookmarks"), boundFunction(self.addDirToE2Bookmarks, currentPath))
		else:
			add("bookmarks", "e2remove", _("Remove directory from E2 Bookmarks"), boundFunction(self.removeDirFromE2Bookmarks, currentPath))
		if service is not None:
			if self.isE2Bookmark(service.getPath()):
				add("bookmarks", "e2removeselected", _("Remove selected E2 Bookmark"), boundFunction(self.close, "removeE2Bookmark", service))

		add("bookmarks", "emcopen", _("Open EMC Bookmark path"), boundFunction(self.close, "openEMCBookmarks"))
		if not self.isEMCBookmark(currentPath):
			add("bookmarks", "emcadd", _("Add directory to EMC Bookmarks"), boundFunction(self.addDirToEMCBookmarks, currentPath))
		else:
			add("bookmarks", "emcremove", _("Remove directory from EMC Bookmarks"), boundFunction(self.removeDirFromEMCBookmarks, currentPath))
		if service is not None:
			if self.isEMCBookmark(service.getPath()):
				add("bookmarks", "emcremoveselected", _("Remove selected EMC Bookmark"), boundFunction(self.close, "removeEMCBookmark", service))

		add("folder", "sort", _("Set permanent sort"), boundFunction(self.setPermanentSort, currentPath, mlist.actualSort))
		if mlist.hasFolderPermanentSort(currentPath):
			add("folder", "sortremove", _("Remove permanent sort"), boundFunction(self.removePermanentSort, currentPath))
		else:
			path = mlist.hasParentPermanentSort(currentPath)
			if path:
				add("folder", "sortremoveparent", _("Remove permanent sort from parent"), boundFunction(self.removePermanentSort, path))

		if isVirtual(currentPath):
			# There is no such folder on the disk
			names = ("rogue", "createlink", "createdir", "lock", "e2add", "emcadd", "sort")
			for group in self.functions:
				self.functions[group] = [entry for entry in self.functions[group] if entry[0] not in names]

	def favourites(self):
		return [name for name in config.EMCMod.menu_favourites.value.split(",") if name]

	def openPage(self, page):
		return boundFunction(self.showPage, page)

	def openSetup(self, section=None):
		from .EnhancedMovieCenter import EnhancedMovieCenterMenu
		return boundFunction(self.session.open, EnhancedMovieCenterMenu, section)

	def setupPages(self, pages):
		from .EnhancedMovieCenter import sectionTitle
		return [(sectionTitle(section), self.openSetup(section)) for section, level in pages if config.usage.setup_level.index >= level]

	def groups(self):
		return (("movie", _("Movie")), ("play", _("Playback")), ("folder", _("Folder")), ("trash", _("Trashcan")), ("bookmarks", _("Bookmarks")))

	def pageEntries(self, page):
		"""Returns (title, entries), an entry is (text, function, text on the right, name)."""
		yes, no = _("Yes"), _("No")
		if page == "main":
			newVersion = emcUpdate.newVersion()
			return _("Menu"), [
				(_("Functions"), self.openPage("functions")),
				(_("Design"), self.openPage("design")),
				(_("Settings"), self.openPage("settings")),
				(_("Updates"), self.openPage("updates"), _("%s available") % newVersion if newVersion else ""),
				(_("Error report"), self.openPage("report")),
				(_("Help"), self.openPage("help"))]
		if page == "functions":
			known = {name: (text, function) for entries in self.functions.values() for name, text, function in entries}
			entries = [known[name] + (_("Favourite"), name) for name in self.favourites() if name in known]
			return _("Functions"), entries + [(text, self.openPage(group)) for group, text in self.groups() if self.functions[group]]
		if page in self.functions:
			favourites = self.favourites()
			return dict(self.groups())[page], [(text, function, _("Favourite") if name in favourites else "", name) for name, text, function in self.functions[page]]
		if page == "design":
			from .EnhancedMovieCenter import DESIGN_PAGES
			return _("Design"), self.setupPages(DESIGN_PAGES)
		if page == "settings":
			from .EnhancedMovieCenter import SETUP_PAGES
			return _("Settings"), self.setupPages(SETUP_PAGES) + [(_("All settings on one page"), self.openSetup())]
		if page == "updates":
			entries = [(_("Check now"), self.checkUpdate)]
			if emcUpdate.release:
				entries.append((_("What's new"), self.showNews, emcUpdate.release["text"]))
			entries.append((_("Check when EMC is opened"), boundFunction(self.toggleSetting, config.EMCMod.update_check), yes if config.EMCMod.update_check.value else no))
			return _("Updates") + "  -  " + _("Installed version: %s") % EMCVersion, entries
		if page == "report":
			return _("Error report"), [
				(_("Create report"), self.createReport),
				(_("Show last report"), self.showReport),
				(_("Debug output"), boundFunction(self.toggleSetting, config.EMCMod.debug), yes if config.EMCMod.debug.value else no)]
		return _("Help"), [
			(_("Keys and functions"), self.showKeys),
			(_("Tips"), boundFunction(self.session.open, EMCText, _("Tips"), tips())),
			(_("About"), self.showAbout)]

	def showPage(self, page):
		self.rememberIndex()
		self.page = page
		title, entries = self.pageEntries(page)
		numbers = iter("1234567890")
		self.menu = []
		for entry in entries:
			text, function, right, name = (entry + ("", ""))[:4]
			# Functions have a name, everything else opens a page or does something at once
			self.menu.append((str(text), function, "" if name else next(numbers, ""), right or ("" if name or page in ("updates", "report") else ">"), name))
		self["title"].setText(title)
		self["hint"].setText(_("Blue: favourite on / off") if any(entry[4] for entry in self.menu) else "")
		if "menu" in self:
			self["menu"].setList(self.menu)
			self.restoreIndex()
		else:
			self["menu"] = List(self.menu)

	def rememberIndex(self):
		if self.page and "menu" in self:
			lastIndex[self.page] = self["menu"].getIndex() or 0

	def restoreIndex(self):
		if self.page and self.menu:
			self["menu"].setIndex(min(lastIndex.get(self.page, 0), len(self.menu) - 1))

	def back(self):
		if self.page in (None, "main"):
			self.close()
		else:
			self.showPage("functions" if self.page in self.functions else "main")

	def openNumber(self, number):
		for index, entry in enumerate(self.menu):
			if entry[2] == str(number):
				self["menu"].setIndex(index)
				entry[1]()
				break

	def toggleFavourite(self):
		current = self.page and self["menu"].getCurrent()
		if not current or not current[4]:
			return
		favourites = self.favourites()
		if current[4] in favourites:
			favourites.remove(current[4])
		else:
			favourites.append(current[4])
		config.EMCMod.menu_favourites.value = ",".join(favourites)
		config.EMCMod.menu_favourites.save()
		configfile.save()
		self.showPage(self.page)

	def toggleSetting(self, element):
		element.value = not element.value
		element.save()
		configfile.save()
		self.showPage(self.page)

	# --- updates, error report and help

	def checkUpdate(self):
		self["hint"].setText(_("Asking GitHub..."))
		emcUpdate.check(self.updateChecked, self.updateFailed)

	def updateChecked(self):
		if self.page != "updates" or self.session.current_dialog is not self:
			return
		self.showPage("updates")
		if emcUpdate.newVersion():
			emcUpdate.asked = True
			emcUpdate.offer(self.session)
		else:
			self["hint"].setText(_("EMC Mod is up to date."))

	def updateFailed(self):
		if self.page == "updates" and self.session.current_dialog is self:
			self["hint"].setText(_("GitHub cannot be reached. Please check the internet connection."))

	def showNews(self):
		self.session.open(EMCText, _("What's new") + "  -  " + emcUpdate.release["text"], emcUpdate.release["notes"])

	def createReport(self):
		try:
			text = _("The report was saved:") + "\n" + createReport() + "\n\n" + _("Names of movies, addresses and keys are left out. Please read it before you publish it.")
			self.session.open(MessageBox, text, MessageBox.TYPE_INFO)
		except Exception as err:
			emcDebugOut("[EMCMM] createReport exception:\n" + str(err))
			self.session.open(MessageBox, _("The report could not be saved."), MessageBox.TYPE_ERROR)

	def showReport(self):
		self.session.open(EMCText, _("Error report"), lastReport() or _("There is no report yet."))

	def showKeys(self):
		self.session.open(EMCHelp, self._helplist or [])

	def showAbout(self):
		from .EnhancedMovieCenter import EMCAbout, EMCLegal
		self.session.open(EMCText, _("About"), EMCAbout + EMCLegal)

	def redButton(self):
		if self.mode != "emcBookmarks":
			return
		current = self["menu"].getCurrent()
		path = current and current[0]
		if path and self.removeEMCBookmark(path):
			self.menu.remove(current)
			self["menu"].setList(self.menu)
			if (config.EMCMod.bookmarks.value == "Both" or config.EMCMod.bookmarks.value == "EMC") \
				and path == config.EMCMod.movie_homepath.value:
				#TODO Avoid reload
				# Just a remove service will do the job
				self.reloadafterclose = True

	def createDir(self, currentPath):
		self.marked = list(self.mlist.makeSelectionList(False))
		# For the episodes of a series the name of the series is a good start
		name = searchTitles(cleanTitle(self.mlist.getNameOfService(self.marked[0]))[0])[-1] if len(self.marked) > 1 else ""
		self.session.openWithCallback(boundFunction(self.createDirCB, currentPath), VirtualKeyBoard, title=_("Enter name for new directory:"), text=name.replace("/", " "))

	def createDirCB(self, currentPath, name=None):
		name = name and name.strip().strip("/")
		if not name:
			return
		path = os.path.join(currentPath, name)
		if os.path.exists(path):
			self.session.open(MessageBox, _("Directory %s already exists!") % (path), MessageBox.TYPE_ERROR)
			return
		try:
			os.mkdir(path)
			movieFileCache.delPathFromCache(currentPath)
		except OSError as e:
			emcDebugOut("[EMCMM] createDir exception:\n" + str(e))
			self.session.open(MessageBox, _("The directory could not be created."), MessageBox.TYPE_ERROR)
			return
		if self.marked:
			self.session.openWithCallback(boundFunction(self.moveMarked, path), MessageBox, _("Move the marked movies (%s) into the new directory?") % len(self.marked), MessageBox.TYPE_YESNO)
		else:
			self.close("reload")

	def moveMarked(self, path, confirmed=False):
		if confirmed:
			self.close("movetofolder", (path, self.marked))
		else:
			self.close("reload")

	def lockDir(self, currentPath):
		self.hide
		if not os.path.exists(currentPath + '/dir.lock'):
			self.session.openWithCallback(boundFunction(self.lockDirConfirmed, currentPath, False), MessageBox, _("Do you really want to lock the directory %s and all its subfolders?") % (currentPath), MessageBox.TYPE_YESNO)
		else:
			self.session.openWithCallback(boundFunction(self.lockDirConfirmed, currentPath, True), MessageBox, _("The directory %s is already locked. Do you want to unlock it and all its subfolders?") % (currentPath), MessageBox.TYPE_YESNO)

	def lockDirConfirmed(self, currentPath, locked, confirmed):
		if not locked:
			if confirmed:
				emcTasker.shellExecute(f"touch -- {quote(currentPath + '/dir.lock')}")
				movieFileCache.delPathFromCache(currentPath)
				for root, dirs, files in os.walk(currentPath):
					for dir in dirs:
						movieFileCache.delPathFromCache(root + '/' + dir)
						emcTasker.shellExecute(f"touch -- {quote(root + '/' + dir + '/dir.lock')}")
		else:
			if confirmed:
				emcTasker.shellExecute(f"rm -f -- {quote(currentPath + '/dir.lock')}")
				movieFileCache.delPathFromCache(currentPath)
				for root, dirs, files in os.walk(currentPath):
					for dir in dirs:
						movieFileCache.delPathFromCache(root + '/' + dir)
						emcTasker.shellExecute(f"rm -f -- {quote(root + '/' + dir + '/dir.lock')}")

	def createLink(self, path):
		self.session.openWithCallback(
				boundFunction(self.createLinkCB, path),
				LocationBox,
					windowTitle=_("Create link"),
					text=_("Choose directory"),
					currDir=str(path) + "/",
					bookmarks=config.movielist.videodirs,
					autoAdd=False,
					editDir=True,
					inhibitDirs=["/bin", "/boot", "/dev", "/etc", "/lib", "/proc", "/sbin", "/sys", "/usr", "/var"],
					minFree=0)

	def createLinkCB(self, currentPath, linkPath):
		if currentPath == linkPath or linkPath is None:
			self.close(None)
		else:
			try:
				movieFileCache.delPathFromCache(currentPath)
				movieFileCache.delPathFromCache(linkPath)
				name = os.path.basename(linkPath.rstrip('/'))
				cmd = 'ln -s "' + linkPath + '" "' + os.path.join(currentPath, name) + '"'
				if cmd != "":
					association = []
					association.append((self.mselection.reloadList))  # Force list reload after creating the link
					emcTasker.shellExecute(cmd, association)
			except Exception as e:
				emcDebugOut("[EMCMM] createLink exception:\n" + str(e))
			self.close(None)

	def emptyTrash(self):
		self.hide()
		self.session.openWithCallback(
				self.emptyTrashCB,
				MessageBox,
				_("Permanently delete all files in trashcan?"),
				MessageBox.TYPE_YESNO)

	def emptyTrashCB(self, confirmed):
		if confirmed:
			# TODO append callback refreshlist
			#emcTasker.shellExecute("rm -f %s/*"%config.EMCMod.movie_trashcan_path.value)
			self.close("emptytrash")
		else:
			self.close(None)

	def onDialogShow(self):
		self.setTitle(_("Movie Selection Menu"))

	def okButton(self):
		try:
			self["menu"].getCurrent()[1]()
		#except:pass
		except Exception as e:
			import sys
			import traceback
			print("exception ", str(e))
			exc_type, exc_value, exc_traceback = sys.exc_info()
			traceback.print_exception(exc_type, exc_value, exc_traceback, file=sys.stdout)

	def remRogueFiles(self):
		self.hide()
		self.session.openWithCallback(
				self.remRogueFilesCB,
				MessageBox,
				_("Locate rogue files and remove them? (permanently if no trashcan available, may take a minute or so)"),
				MessageBox.TYPE_YESNO)

	def remRogueFilesCB(self, confirmed):
		if confirmed:
			movieFileCache.delPathFromCache(self.currentPath)
			check = RogueFileCheck(self.currentPath)
			path = config.EMCMod.movie_trashcan_enable.value and config.EMCMod.movie_trashcan_path.value
			emcTasker.shellExecute(check.getScript(path))
			self.session.open(MessageBox, check.getStatistics(), MessageBox.TYPE_INFO)
		self.close(None)

	def remCutListMarker(self):
		self.hide()
		self.session.openWithCallback(
				self.remCutListMarkerCB,
				MessageBox,
				_("Remove all cut file marker permanently?"),
				MessageBox.TYPE_YESNO)

	def remCutListMarkerCB(self, confirm):
		if confirm:
			self.close("cutlistmarker")
		else:
			self.close(None)

	def resMarker(self):
		self.hide()
		self.session.openWithCallback(
				self.resMarkerCB,
				MessageBox,
				_("Remove all marker permanently?"),
				MessageBox.TYPE_YESNO)

	def resMarkerCB(self, confirm):
		if confirm:
			try:
				if self.selections:
					for service in self.selections:
						path = service.getPath() + ".cuts"
						self.delMarker(path)
					self.close("resMarker")
				else:
					if self.service:
						path = self.service.getPath() + ".cuts"
						self.delMarker(path)
					self.close()
			except Exception as e:
				print("[EMC] Exception in resMarkerCB: " + str(e))
				self.close()
		else:
			self.close(None)

	def delMarker(self, path):
		f = open(path, 'rb')
		cutlist = []
		while True:
			data = f.read(cutsParser.size)
			if len(data) < cutsParser.size:
				break
			cut, cutType = cutsParser.unpack(data)
			if cutType != 3:
				cutlist.append(data)
		f.close()
		f = open(path, 'wb')
		f.write(b''.join(cutlist))
		f.close()

	def renameMovies(self):
		self.close("rename")

	def execPlugin(self, plugin):
		# Very bad but inspect.getargspec won't work
		# Plugins should always be designed to accept additional parameters!
		try:
			plugin(self.session, self.service, self.selections)
		except:
			plugin(session=self.session, service=self.service)
		#self.close("reload")

	def addDirToE2Bookmarks(self, path):
		if path and self.addE2Bookmark(path) \
			and (config.EMCMod.bookmarks.value == "Both" or config.EMCMod.bookmarks.value == "E2") \
			and path == config.EMCMod.movie_homepath.value:
			#TODO Avoid reload
			# If the custom entry has sortingkeys, maybe an addService will do it
			self.close("reload")
		else:
			self.close(None)

	def removeDirFromE2Bookmarks(self, path):
		if config.EMCMod.movie_delete_validation.value:
			self.session.openWithCallback(
					boundFunction(self.removeDirFromE2BookmarksConfirmed, path),
					MessageBox,
					_("Do you really want to remove your bookmark\n%s?") % (path))
		else:
			self.removeDirFromE2BookmarksConfirmed(path, True)

	def removeDirFromE2BookmarksConfirmed(self, path, confirm):
		if confirm \
			and path and self.removeE2Bookmark(path) \
			and (config.EMCMod.bookmarks.value == "Both" or config.EMCMod.bookmarks.value == "E2") \
			and path == config.EMCMod.movie_homepath.value:
			#TODO Avoid reload
			# Just a remove service will do the job
			movieFileCache.delPathFromCache(path)
			self.close("reload")
		else:
			self.close(None)

	def addDirToEMCBookmarks(self, path):
		if path and self.addEMCBookmark(path) \
			and (config.EMCMod.bookmarks.value == "Both" or config.EMCMod.bookmarks.value == "EMC") \
			and path == config.EMCMod.movie_homepath.value:
			#TODO Avoid reload
			# If the custom entry has sortingkeys, maybe an addService will do it
			movieFileCache.delPathFromCache(path)
			self.close("reload")
		else:
			self.close(None)

	def removeDirFromEMCBookmarks(self, path):
		if config.EMCMod.movie_delete_validation.value:
			self.session.openWithCallback(
					boundFunction(self.removeDirFromEMCBookmarksConfirmed, path),
					MessageBox,
					_("Do you really want to remove your bookmark\n%s?") % (path))
		else:
			self.removeDirFromEMCBookmarksConfirmed(path, True)

	def removeDirFromEMCBookmarksConfirmed(self, path, confirm):
		if confirm \
			and path and self.removeEMCBookmark(path) \
			and (config.EMCMod.bookmarks.value == "Both" or config.EMCMod.bookmarks.value == "EMC") \
			and path == config.EMCMod.movie_homepath.value:
			#TODO Avoid reload
			# Just a remove service will do the job
			movieFileCache.delPathFromCache(path)
			self.close("reload")
		else:
			self.close(None)

	def setPermanentSort(self, path, sort):
		self.mlist.setPermanentSort(path, sort)
		self.close("updatetitle")

	def removePermanentSort(self, path):
		self.mlist.removePermanentSort(path)
		self.close("updatetitle")

	# Overwrite Screen close function
	def close(self, parameter=None, selections=None):
		self.rememberIndex()
		if parameter is None:
			if self.reloadafterclose:
				parameter = "reload"
		# Call baseclass function
		if selections is not None:
			Screen.close(self, parameter, selections)
		else:
			Screen.close(self, parameter)

	def deleteCutFileQ(self):
		self.session.openWithCallback(self.deleteCutFile, MessageBox, _("Do you really want to delete the cut file?\nIf you have selected a directory, all cut files within the folder and its subfolders will be deleted!"))

	def deleteCutFile(self, confirm):
		if confirm:
			if os.path.isdir(self.service.getPath()):
				emcTasker.shellExecute(f"find {quote(self.service.getPath())} -name '*.cuts' -exec rm -f -- {{}} +")
			else:
				file = self.service.getPath() + ".cuts"
				emcTasker.shellExecute(f"rm -f -- {quote(file)}")
				movieFileCache.delPathFromCache(os.path.dirname(self.service.getPath()))
		self.close("reload")

	def do_tageditor(self, service):
		try:
			from Screens.TagEditor import TagEditor
			self.session.open(TagEditor, service=service)
		except ImportError:
			pass
