# Modified by shark79, 2026-12-31. See NOTICE for the changes.
# Copyright (C) 2011 by Coolman & Swiss-MAD
# Copyright (C) 2014 by einfall
# Copyright (C) 2023 by jbleyel & Mr.Servo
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
from os import remove
from os.path import exists, realpath, sep
from re import sub, IGNORECASE
from shutil import move
from time import time
from twisted.internet import defer
from twisted.internet.threads import deferToThread

from enigma import ePicLoad, gPixmapPtr, eListboxPythonMultiContent, eTimer, gFont, getDesktop, RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER

from Components.ActionMap import HelpableActionMap
from Components.config import config, ConfigSelection, ConfigText, ConfigYesNo, ConfigSubsection
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryText
from Components.Pixmap import Pixmap
from Components.AVSwitch import AVSwitch
from Screens.Screen import Screen
from Screens.Setup import Setup
from Screens.LocationBox import LocationBox
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Tools.BoundFunction import boundFunction
from Tools.Directories import fileExists
from .CommonSupport import extVideoPattern
from .DelayedFunction import DelayedFunction
from .MovieCenter import getMovieNameWithoutExt, getNoPosterPath
from . import LineSkin
from .configlistext import withMargin
from .EMCAutoCover import autoCover, cleanTitle, coverLanguages, fetchCover, findCovers, loadPicture
from . import _

sz_w = getDesktop(0).size().width()

config.EMCMod.imdb = ConfigSubsection()
config.EMCMod.imdb.language = ConfigSelection(default='en', choices=[('en', _('English')), ('de', _('German')), ('it', _('Italian')), ('es', _('Spanish')), ('fr', _('French')), ('pt', _('Portuguese')), ('cs', _('Czech'))])
config.EMCMod.imdb.savetotxtfile = ConfigYesNo(default=False)
config.EMCMod.imdb.results = ConfigSelection(default='10', choices=[('0', _('no limit')), '3', '5', '10', '25', '50'])
config.EMCMod.imdb.singlesearch_foldercoverpath = ConfigSelection(default='0', choices=[('0', _('.../foldername/foldername.jpg')), ('1', _('.../foldername.jpg')), ('2', _('.../foldername/folder.jpg'))])
config.EMCMod.imdb.preferred_coversize = ConfigSelection(default="w185", choices=["w92", "w154", "w185", "w300", "w320", "w342", "w500", "w780", "original"])
config.EMCMod.imdb.tmdb_key = ConfigText(default="", fixed_size=False, visible_width=40)


def coverPath(title, path, isFolder=False):
	"""Where the cover of this movie or folder belongs."""
	if isFolder:
		if config.EMCMod.imdb.singlesearch_foldercoverpath.value == '1':
			return path + '.jpg'
		if config.EMCMod.imdb.singlesearch_foldercoverpath.value == '2':
			return f"{path}{sep}folder.jpg"
		return f"{path}{sep}{title}.jpg"
	return sub(extVideoPattern + "$", '.jpg', path, flags=IGNORECASE)


def errorText(failure):
	response = getattr(failure.value, "response", None)
	if getattr(response, "status_code", 0) == 401:
		return _("themoviedb.org does not accept the key. Please check your own TMDB key in the cover search setup.")
	return _("themoviedb.org cannot be reached. Please check the internet connection.")


class imdblist(MenuList):
	def __init__(self, list):
		MenuList.__init__(self, list, False, eListboxPythonMultiContent)
		self.l.setFont(0, gFont("Regular", 14))
		self.l.setFont(1, gFont("Regular", 16))
		self.l.setFont(2, gFont("Regular", 18))
		self.l.setFont(3, gFont("Regular", 20))
		self.l.setFont(4, gFont("Regular", 22))
		self.l.setFont(5, gFont("Regular", 24))
		self.l.setFont(6, gFont("Regular", 28))
		self.l.setFont(7, gFont("Regular", 54))
		self.l.setFont(8, gFont("Regular", 60 if sz_w >= 3840 else 40))


class EMCImdbScan(Screen):
	if sz_w == 1920:
		skin = """
			<screen position="center,110" size="1800,930" title="EMC Cover search">
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/red.png" position="10,5" size="300,70" alphatest="blend"/>
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/green.png" position="310,5" size="300,70" alphatest="blend"/>
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/yellow.png" position="610,5" size="300,70" alphatest="blend"/>
				<widget backgroundColor="#9f1313" font="Regular;30" halign="center" name="ButtonRedText" position="10,5" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" size="300,70" transparent="1" valign="center" zPosition="1" />
				<widget backgroundColor="#1f771f" font="Regular;30" halign="center" name="ButtonGreenText" position="310,5" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" size="300,70" transparent="1" valign="center" zPosition="1" />
				<widget backgroundColor="#a08500" font="Regular;30" halign="center" name="Manage Cover" position="610,5" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" size="300,70" transparent="1" valign="center" zPosition="1" />
				<widget font="Regular;34" halign="right" position="1650,25" render="Label" size="120,40" source="global.CurrentTime">
				    <convert type="ClockToText">Default</convert>
				</widget>
				<widget font="Regular;34" halign="right" position="1240,25" render="Label" size="400,40" source="global.CurrentTime" >
				    <convert type="ClockToText">Date</convert>
				</widget>
				<eLabel backgroundColor="#818181" position="10,80" size="1780,1" />
				<widget name="info" position="10,90" size="400,32" halign="center" font="Regular;28"/>
				<widget name="poster" position="10,130" size="400,600" alphatest="blend"/>
				<widget name="m_info" position="440,90" size="1350,40" font="Regular;34" halign="center" valign="center" foregroundColor="yellow"/>
				<widget name="menulist" position="440,140" size="1350,675" itemHeight="45" scrollbarMode="showOnDemand" enableWrapAround="1"/>
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/menu.png" position="10,880" size="80,40" alphatest="blend"/>
				<widget name="Setup" position="110,882" size="380,40" font="Regular;30" valign="center" />
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/ok.png" position="510,880" size="80,40" alphatest="blend"/>
				<widget name="Single search" position="610,882" size="280,40" font="Regular;30" valign="center" />
				<widget name="exist" position="10,740" size="400,35" font="Regular;30"/>
				<widget name="no_poster" position="10,780" size="400,35" font="Regular;30"/>
				<widget name="download" position="10,820" size="400,35" font="Regular;30"/>
				<widget name="done_msg" position="930,850" size="860,70" font="Regular;30" halign="right" foregroundColor="yellow" valign="bottom"/>
			</screen>"""
	else:
		skin = """
	    		<screen position="center,80" size="1200,610" title="EMC Cover search">
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/red.png" position="10,5" size="200,40" alphatest="blend"/>
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/green.png" position="210,5" size="200,40" alphatest="blend"/>
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/yellow.png" position="410,5" size="200,40" alphatest="blend"/>
				<widget name="ButtonRedText" position="10,5" size="200,40" zPosition="1" font="Regular;20" halign="center" valign="center" backgroundColor="#9f1313" transparent="1" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" />
				<widget name="ButtonGreenText" position="210,5" size="200,40" zPosition="1" font="Regular;20" halign="center" valign="center" backgroundColor="#1f771f" transparent="1" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" />
				<widget name="Manage Cover" position="410,5" size="200,40" zPosition="1" font="Regular;20" halign="center" valign="center" backgroundColor="#a08500" transparent="1" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" />
				<widget source="global.CurrentTime" render="Label" position="1130,12" size="60,25" font="Regular;22" halign="right">
					<convert type="ClockToText">Default</convert>
				</widget>
				<widget source="global.CurrentTime" render="Label" position="820,12" size="300,25" font="Regular;22" halign="right">
					<convert type="ClockToText">Format:%A %d. %B</convert>
				</widget>
				<eLabel position="10,50" size="1180,1" backgroundColor="#818181" />
				<widget name="info" position="20,55" size="220,55" halign="center" valign="center" font="Regular;22"/>
				<widget name="poster" position="20,120" size="220,330" alphatest="blend"/>
				<widget name="m_info" position="270,55" size="920,55" font="Regular;24" halign="center" valign="center" foregroundColor="yellow"/>
				<widget name="menulist" position="270,120" size="920,420" itemHeight="30" scrollbarMode="showOnDemand" enableWrapAround="1"/>
				<widget name="exist" position="10,470" size="220,25" font="Regular;20"/>
				<widget name="no_poster" position="10,500" size="220,25" font="Regular;20"/>
				<widget name="download" position="10,530" size="220,25" font="Regular;20"/>
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/menu.png" position="20,570" size="60,30" alphatest="blend"/>
				<widget name="Setup" position="100,571" size="200,30" font="Regular;22" valign="center" />
				<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/ok.png" position="320,570" size="60,30" alphatest="blend"/>
				<widget name="Single search" position="400,571" size="190,30" font="Regular;22" valign="center" />
				<widget name="done_msg" position="590,548" size="600,50" font="Regular;20" halign="right" foregroundColor="yellow" valign="bottom"/>
			</screen>"""

	def __init__(self, session, data, folder=False):
		Screen.__init__(self, session, data)
		LineSkin.applyTo(self, LineSkin.coverSearchSkin)
		self.m_list = data
		self.isFolder = folder
		self["actions"] = HelpableActionMap(self, "EMCModimdb",
		{
			"EMCEXIT": self.exit,
			"EMCOK": self.ok,
			"EMCGreen": self.imdb,
			"EMCRed": self.red,
			"EMCYellow": self.verwaltung,
			"EMCRedLong": self.redLong,
			"EMCMenu": self.config,
		}, -1)

		self["ButtonGreen"] = Pixmap()
		self["ButtonGreenText"] = Label(_("Search"))
		self["ButtonRed"] = Pixmap()
		self["ButtonRedText"] = Label(_("Delete"))
		self["poster"] = Pixmap()
		self.menulist = []
		self["menulist"] = imdblist([])
		self["info"] = Label("")
		self["m_info"] = Label("")
		self["genre"] = Label("")
		self["download"] = Label("")
		self["exist"] = Label("")
		self["no_poster"] = Label("")
		self["done_msg"] = Label("")
		self["info"].setText("")
		self["Manage Cover"] = Label(_("Manage Cover"))
		self["Setup"] = Label(_("Setup"))
		self["Single search"] = Label(_("Choose cover"))
		self.no_image_poster = getNoPosterPath()
		self.check = False
		self["menulist"].onSelectionChanged.append(self.showInfo)
		self.running = False
		self.failure = None
		self.picload = ePicLoad()
		self.onLayoutFinish.append(self.layoutFinished)

	def layoutFinished(self):
		self.framebufferscale = AVSwitch().getFramebufferScale()
		self.lang = config.EMCMod.imdb.language.value
		self.listWidth = self["menulist"].instance.size().width()
		self.listHeight = self["menulist"].instance.size().height()
		self.itemHeight = self["menulist"].l.getItemSize().height()
		self.setTitle(_("EMC Cover search"))
		if self.isFolder:
			del self["actions"].actions['EMCGreen']
			del self["actions"].actions['EMCYellow']
			self["ButtonGreenText"].setText(" ")
			self["Manage Cover"].setText(" ")
		# The list is there from the start, so a cover can be chosen without the search for all
		self.verwaltung()

	def verwaltung(self):
		self.menulist = []
		self.count_movies = len(self.m_list)
		self.vm_list = self.m_list[:]
		count_existing = 0
		count_na = 0

		#for each in sorted(self.vm_list):
		for each in self.vm_list:
			(title, path) = each
			path = coverPath(title, path, self.isFolder)
			title = getMovieNameWithoutExt(title)
			if exists(path):
				count_existing += 1
				self.menulist.append(self.imdb_show(title, path, _("Exist"), "", title))
			else:
				count_na += 1
				self.menulist.append(self.imdb_show(title, path, _("N/A"), "", title))

		if self.menulist:
			self["menulist"].l.setList(self.menulist)
			self["menulist"].l.setItemHeight(self.itemHeight)
			self.check = True
			self.showInfo()
			self["done_msg"].setText((_("Total") + ": %s - " + _("Exist") + ": %s - " + _("N/A") + ": %s") % (self.count_movies, count_existing, count_na))

	def showInfo(self):
		check = self["menulist"].getCurrent()
		if check is None:
			return
		if self.check:
			m_title = self["menulist"].getCurrent()[0][0]
			m_poster_path = self["menulist"].getCurrent()[0][1]
			m_genre = self["menulist"].getCurrent()[0][3]
			if exists(m_poster_path):
				DelayedFunction(500, self.poster_resize(m_poster_path))
			else:
				DelayedFunction(500, self.poster_resize(self.no_image_poster))

			self["m_info"].setText(m_title)

	def no_cover(self):
		if exists(self.no_image_poster):
			DelayedFunction(500, self.poster_resize(self.no_image_poster))

	def imdb(self):
		"""Searches a cover for every movie of the list that has none."""
		if self.running:
			return
		self.running = True
		self.no_cover()
		self["done_msg"].show()
		self["done_msg"].setText(_("Searching..."))
		self.counter_download = 0
		self.counter_exist = 0
		self.counter_no_poster = 0
		self.menulist = []
		self.count_movies = len(self.m_list)
		self.started = time()
		self.check = False
		languages = coverLanguages(config.EMCMod.imdb.language.value)
		size = config.EMCMod.imdb.preferred_coversize.value
		description = config.EMCMod.imdb.savetotxtfile.value
		limiter = defer.DeferredSemaphore(tokens=2)
		wanted = []
		for title, path in self.m_list:
			title = getMovieNameWithoutExt(title)
			cover = coverPath(title, path)
			if exists(cover):
				self.counter_exist += 1
				self.menulist.append(self.imdb_show(title, cover, _("Exist"), "", title))
			else:
				wanted.append((title, path, cover))
		self.open = len(wanted)
		self.showResults()
		for title, path, cover in wanted:
			limiter.run(self.search, title, path, languages, size, description).addCallbacks(boundFunction(self.searched, title, cover), boundFunction(self.notSearched, title, cover))

	def search(self, *movie):
		# Nothing more is asked after the page was closed
		return deferToThread(fetchCover, *movie) if self.running else None

	def searched(self, title, cover, saved):
		if saved:
			self.counter_download += 1
		else:
			self.counter_no_poster += 1
		self.addResult(title, cover, _("new") if saved else _("N/A"))

	def notSearched(self, title, cover, failure):
		print(f"[EMC] Cover search: '{title}': {failure.getErrorMessage()}")
		self.failure = errorText(failure)
		self.counter_no_poster += 1
		self.addResult(title, cover, _("N/A"))

	def addResult(self, title, cover, text):
		if not self.running:
			return
		self.open -= 1
		self.menulist.append(self.imdb_show(title, cover, text, "", title))
		self.showResults()

	def showResults(self):
		self["info"].setText(("TMDB: %s " + _("from") + " %s") % (len(self.menulist), self.count_movies))
		self["no_poster"].setText(_("No Cover: %s") % self.counter_no_poster)
		self["exist"].setText(_("Exist: %s") % self.counter_exist)
		self["download"].setText(_("Download: %s") % self.counter_download)
		self["menulist"].l.setList(self.menulist)
		self["menulist"].l.setItemHeight(self.itemHeight)
		self.check = True
		if self.open == 0:
			self.running = False
			if self.failure:
				self["done_msg"].setText(self.failure)
				self.failure = None
			else:
				self["done_msg"].setText(_("Finished. New covers: %s") % self.counter_download)
			self.showInfo()

	def exit(self):
		self.check = False
		self.running = False
		if self.picload:
			del self.picload
		self.close()

	def red(self):
		if self.check:
			m_poster_path = self["menulist"].getCurrent()[0][1]
			if exists(m_poster_path):
				if m_poster_path == self.no_image_poster:
					print("EMC no_poster.jpg kann nicht geloescht werden.")
				else:
					try:
						remove(m_poster_path)
						autoCover.block(m_poster_path)
						self.verwaltung()
						self.no_cover()
						self["done_msg"].setText(_("%s removed.") % m_poster_path)
					except:
						self["done_msg"].setText(_("%s not removed. Write protect?") % m_poster_path)

	def redLong(self):
		pass

	def ok(self):
		if self.check and self.menulist:
			m_title = self["menulist"].getCurrent()[0][0]
			m_poster_path = self["menulist"].getCurrent()[0][1]
			data_list = [(m_title, m_poster_path)]
			self.session.openWithCallback(self.setupFinished2, getCover, data_list)

	### Cover resize ###
	def poster_resize(self, poster_path):
		if fileExists(poster_path):
			self["poster"].instance.setPixmap(gPixmapPtr())
			size = self["poster"].instance.size()
			self.picload.setPara((size.width(), size.height(), self.framebufferscale[0], self.framebufferscale[1], False, 1, "#00000000"))
			result = self.picload.startDecode(poster_path, 0, 0, False)
			if result == 0:
				ptr = self.picload.getData()
				if ptr is not None:
					self["poster"].instance.setPixmap(ptr)
					self["poster"].show()

	def config(self):
		self.session.openWithCallback(self.setupFinished, CoverSearchSetup)

	def setupFinished(self, result=False):
		print("EMC iMDB Config Saved.")
		if result:
			if self.isFolder:
				self.verwaltung()  # if foldercoverpath settings is changed
			self["done_msg"].show()
			self["done_msg"].setText(_("Settings have been Saved."))

	def setupFinished2(self, result):
		print("EMC iMDB single search done.")
		if result:
			self.verwaltung()
			self["done_msg"].show()
			self["done_msg"].setText(_("Cover is Saved."))

	def imdb_show(self, title, pp, elapsed, genre, search_title):
		res = [(title, pp, elapsed, genre, search_title)]
		screenWidth = getDesktop(0).size().width()
		if screenWidth >= 3840:
			f, gF = (3, 8)
		elif screenWidth >= 2560:
			f, gF = (2, 8)
		elif screenWidth >= 1920:
			f, gF = (1.5, 6)
		else:
			f, gF = (1, 4)
		h = self.itemHeight
		w = self.listWidth - 15 if self.count_movies * h > self.listHeight else self.listWidth  # place for scrollbar
		# Centered text is placed by the height of its letters, so title and result would not be on one line
		y = max(0, (h - {4: 30, 6: 38, 8: 82 if screenWidth >= 3840 else 55}[gF]) // 2)
		res.append(MultiContentEntryText(pos=(5, y), size=(int(w - 165 * f), h - y), font=gF, text=search_title, flags=RT_HALIGN_LEFT))
		res.append(MultiContentEntryText(pos=(int(w - 150 * f), y), size=(int(140 * f), h - y), font=gF, text=elapsed, flags=RT_HALIGN_RIGHT))
		return res


class CoverSearchSetup(Setup):
	def __init__(self, session):
		Setup.__init__(self, session, "CoverSearchSetup", plugin="Extensions/EMCMod", PluginLanguageDomain="EMCMod")
		LineSkin.applyTo(self, LineSkin.pluginSetupSkin)
		withMargin(self["config"].l)
		self["config"].list = self["config"].list

	def keySave(self):
		self.saveAll()
		self.close(True)

	def closeRecursive(self):
		self.closeConfigList(())


class getCover(Screen):
	if sz_w == 1920:
		skin = """
		<screen position="center,110" size="1800,930" title="EMC Cover Selecter">
		<widget name="m_info" position="10,10" size="1780,40" font="Regular;35" halign="center" foregroundColor="yellow"/>
		<eLabel backgroundColor="#818181" position="10,60" size="1780,1" />
		<widget name="poster" position="10,80" size="400,600" alphatest="blend"/>
		<widget name="menulist" position="440,80" size="1350,810" itemHeight="45" scrollbarMode="showOnDemand" enableWrapAround="1"/>
		<widget name="info" position="10,700" size="400,140" font="Regular;30" halign="center" valign="center" foregroundColor="yellow"/>
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/green.png" position="60,850" size="300,70" alphatest="blend"/>
		<widget name="ButtonGreenText" position="60,850" size="300,70" font="Regular;28" halign="center" valign="center" transparent="1" zPosition="1"/>
		</screen>"""
	else:
		skin = """
   		<screen position="center,80" size="1200,610" title="EMC Cover Selecter">
		<widget name="m_info" position="10,5" size="1180,30" font="Regular;24" halign="center" valign="center" foregroundColor="yellow"/>
		<eLabel backgroundColor="#818181" position="10,40" size="1180,1" />
		<widget name="poster" position="20,50" size="220,330" alphatest="blend"/>
		<widget name="menulist" position="270,50" size="920,540" itemHeight="30" scrollbarMode="showOnDemand" enableWrapAround="1"/>
		<widget name="info" position="10,400" size="220,110" font="Regular;20" halign="center" valign="center" foregroundColor="yellow"/>
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/green.png" position="20,555" size="200,40" alphatest="blend"/>
		<widget name="ButtonGreenText" position="20,555" size="200,40" font="Regular;18" halign="center" valign="center" transparent="1" zPosition="1"/>
		</screen>"""

	def __init__(self, session, data):
		Screen.__init__(self, session, data)
		LineSkin.applyTo(self, LineSkin.coverSelectSkin)

		self["actions"] = HelpableActionMap(self, "EMCModimdb",
		{
			"EMCEXIT": self.exit,
			"EMCOK": self.ok,
			"EMCGreen": self.changeText,
			"EMCMenu": self.openSetup,
		}, -1)

		(title, o_path) = data.pop()
		self.searchText = cleanTitle(getMovieNameWithoutExt(title))[0] or title
		self.m_title = title
		self.o_path = o_path
		self["m_info"] = Label(title)
		self["ButtonGreenText"] = Label(_("Change search text"))
		self.menulist = []
		self["menulist"] = imdblist([])
		self["poster"] = Pixmap()
		self["info"] = Label("")
		self["menulist"].onSelectionChanged.append(self.showInfo)
		self.check = False
		self.path = "/tmp/emcmod-cover.jpg"
		self.loaded = None			# the picture that self.path holds
		self.saveWhenLoaded = False
		self.searchNumber = 0
		self.picload = ePicLoad()
		# Not for every line while scrolling
		self.pictureTimer = eTimer()
		self.pictureTimer.callback.append(self.loadCover)
		self.onLayoutFinish.append(self.layoutFinished)

	def layoutFinished(self):
		self.framebufferscale = AVSwitch().getFramebufferScale()
		self.listWidth = self["menulist"].instance.size().width()
		self.listHeight = self["menulist"].instance.size().height()
		self.itemHeight = self["menulist"].l.getItemSize().height()
		self.setTitle(_("EMC Cover Selecter"))
		self.startSearch(self.m_title)

	def startSearch(self, title):
		self.searchNumber += 1
		self.check = False
		self.saveWhenLoaded = False
		self.loaded = None
		self.menulist = []
		self["menulist"].l.setList([])
		self["poster"].hide()
		self["info"].setText(_("Searching..."))
		job = deferToThread(findCovers, title, coverLanguages(config.EMCMod.imdb.language.value), int(config.EMCMod.imdb.results.value))
		job.addCallbacks(boundFunction(self.found, self.searchNumber), boundFunction(self.failed, self.searchNumber))

	def found(self, number, covers):
		if number != self.searchNumber or not self.picload:
			return  # closed, or another text was entered
		self.cover_count = len(covers)
		self.menulist = [self.showCoverlist(name, year, kind, picture) for name, year, kind, picture in covers]
		self["menulist"].l.setList(self.menulist)
		self["menulist"].l.setItemHeight(self.itemHeight)
		self.check = True
		if covers:
			self["menulist"].moveToIndex(0)
			self["info"].setText(_("Covers found: %s") % len(covers))
			self.loadCover()
		else:
			self["info"].setText(_("Nothing found. Press green to change the search text."))

	def failed(self, number, failure):
		print(f"[EMC] Cover search: {failure.getErrorMessage()}")
		if number == self.searchNumber and self.picload:
			self["info"].setText(errorText(failure))

	def changeText(self):
		self.session.openWithCallback(self.textChanged, VirtualKeyBoard, title=_("Change search text"), text=self.searchText)

	def textChanged(self, text=None):
		if text and text.strip():
			self.searchText = text.strip()
			self.startSearch(self.searchText)

	def openSetup(self):
		self.session.openWithCallback(self.setupClosed, CoverSearchSetup)

	def setupClosed(self, saved=False):
		if saved:
			self.startSearch(self.searchText)

	def showInfo(self):
		if self.check and self.menulist:
			self.saveWhenLoaded = False
			self.pictureTimer.start(200, True)

	def currentPicture(self):
		current = self["menulist"].getCurrent()
		return current and current[0][1]

	def loadCover(self):
		picture = self.currentPicture()
		if picture and picture != self.loaded:
			job = deferToThread(loadPicture, picture, config.EMCMod.imdb.preferred_coversize.value)
			job.addCallbacks(boundFunction(self.coverLoaded, picture), boundFunction(self.failed, self.searchNumber))

	def coverLoaded(self, picture, data):
		if not self.picload or picture != self.currentPicture():
			return
		try:
			with open(self.path, "wb") as output:
				output.write(data)
		except OSError as err:
			print(f"[EMC] Cover search: {err}")
			return
		self.loaded = picture
		self.poster_resize(self.path, self.m_title)
		if self.saveWhenLoaded:
			self.ok()

	def poster_resize(self, poster_path, m_title):
		self.m_title = m_title
		self["poster"].instance.setPixmap(gPixmapPtr())
		self["poster"].hide()
		size = self["poster"].instance.size()
		if self.picload:
			self.picload.setPara((size.width(), size.height(), self.framebufferscale[0], self.framebufferscale[1], False, 1, "#00000000"))
			result = self.picload.startDecode(poster_path, 0, 0, False)
			if result == 0:
				ptr = self.picload.getData()
				if ptr is not None:
					print(f"EMC iMDB: Load Poster - {self.m_title}")
					self["poster"].instance.setPixmap(ptr)
					self["poster"].show()

	def exit(self):
		self.check = False
		if exists(self.path):
			remove(self.path)
		self.close(False)

	def close(self, *result):
		self.pictureTimer.stop()
		self.picload = None
		Screen.close(self, *result)

	def ok(self, choose=False):
		movie_homepath = realpath(config.EMCMod.movie_homepath.value)
		if choose:
			self.chooseDirectory(movie_homepath)
		if self.check and self.menulist:
			if self.loaded is None or self.loaded != self.currentPicture():
				# The picture is still on its way
				self.saveWhenLoaded = True
				self.loadCover()
				return
			try:
				move(self.path, self.o_path)
				print(f"EMC iMDB: mv poster to real path - {self.path} {self.o_path}")
				self.check = False
				self.close(True)
			except Exception as e:
				print(f'[EMCCoverSearch] save Cover execute get failed: {str(e)}')
				try:
					self.session.openWithCallback(self.saveCoverHomepath, MessageBox, _("Can not save " + self.o_path + " !\n Save Cover now in " + movie_homepath + " ?"), MessageBox.TYPE_YESNO, 10)
				except Exception as e:
					print(f'[EMCCoverSearch] save Cover in homepath execute get failed: {str(e)}')

	def saveCoverHomepath(self, result):
		if result:
			movie_homepath = realpath(config.EMCMod.movie_homepath.value)
			try:
				move(self.path, movie_homepath + "/" + self.o_path.replace(self.o_path[:-len(self.o_path) + self.o_path.rfind('/') + 1], ''))
				self.check = False
				self.close(True)
			except Exception as e:
				print(f'[EMCCoverSearch] saveCoverHomepath execute get failed: {str(e)}')
				try:
					self.session.openWithCallback(self.chooseCallback, MessageBox, _("Can not save Cover in " + movie_homepath + " !\n\n Now you can select another folder to save the Cover."), MessageBox.TYPE_YESNO, 10)
				except Exception as e:
					print(f'[EMCCoverSearch] save Cover get failed: {str(e)}')
		else:
			self.check = False
			self.close(False)

	def chooseCallback(self, result):
		if result:
			self.check = False
			self.ok(True)
		else:
			self.check = False
			self.close(False)

	def chooseDirectory(self, choosePath):
		if choosePath is not None:
			self.session.openWithCallback(
					self.moveCoverTo,
					LocationBox,
						windowTitle=_("Move Cover to:"),
						text=_("Choose directory"),
						currDir=str(choosePath) + "/",
						bookmarks=config.movielist.videodirs,
						autoAdd=False,
						editDir=True,
						inhibitDirs=["/bin", "/boot", "/dev", "/etc", "/home", "/lib", "/proc", "/run", "/sbin", "/sys", "/usr", "/var"],
						minFree=100)

	def moveCoverTo(self, targetPath):
		if targetPath is not None:
			try:
				move(self.path, targetPath + "/" + self.o_path.replace(self.o_path[:-len(self.o_path) + self.o_path.rfind('/') + 1], ''))
				self.check = False
				self.close(True)
			except Exception as e:
				print(f'[EMCCoverSearch] moveCoverTo execute get failed: {str(e)}')
				self.chooseDirectory(targetPath)
		else:
			self.check = False
			self.close(False)

	def showCoverlist(self, name, year, kind, picture):
		text = name + (f" ({year})" if year else "") + (" - " + _("Series") if kind == "tv" else "")
		gF = 8 if sz_w >= 2560 else 6 if sz_w == 1920 else 4
		h = self.itemHeight
		w = self.listWidth - 15 if self.cover_count * h > self.listHeight else self.listWidth  # place for scrollbar
		return [(name, picture), MultiContentEntryText(pos=(5, 0), size=(w - 10, h), font=gF, text=text, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER)]
