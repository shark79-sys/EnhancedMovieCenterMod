# Modified by shark79, 2026-12-30. See NOTICE for the changes.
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

from . import _
from Components.config import config, configfile, getConfigListEntry
from Components.Button import Button
from .configlistext import ConfigListScreenExt
from Components.ActionMap import ActionMap
from Components.Sources.StaticText import StaticText
from Screens.Screen import Screen
from Screens.LocationBox import LocationBox
from Screens.MessageBox import MessageBox
from enigma import eTimer, getDesktop
import os
from re import sub

from itertools import cycle

try:
	from Plugins.Extensions.CutlistDownloader.plugin import bestCutlist
except ImportError as ie:
	hasCutlistDownloader = False
else:
	hasCutlistDownloader = True


from .EMCStartup import EMCVersion, cleanupSetup, setupKeyResponseValues
from .EMCTasker import emcTasker, emcDebugOut
from . import LineSkin

sz_w = getDesktop(0).size().width()

EMCAbout = "EMC Mod Standalone " + EMCVersion + "\n\nBased on the Enhanced Movie Center, (c) 2012-2021 by\nCoolman, betonme, Swiss-MAD & the many other volunteers."
EMCLegal = "\n\n" + LineSkin.MOD + """, (c) 2026

Free software under the GNU GPL v3 or later, without any warranty. The licence is in the files LICENSE and NOTICE of the plugin.
Original: github.com/oe-mirrors/EnhancedMovieCenter

This product uses the TMDB API but is not endorsed or certified by TMDB."""


# Predefined settings:
#  Index 0: Custom should always be the first one:           User edited vlues in the config
#  Index 1: Default should always be the second one:         Default values stored within the ConfigElement
#  Index x: All other entries are specified via the config:  Values are defined in the emc config
#                       Be careful, You have to specify a valid value
#                       None stands for not specified, will be ignored
#			Name (Button),	Column,	ID (Title)
from collections import OrderedDict


predefined_settings = OrderedDict([(_("Custom"), (None, "")),
					(_("Default"), (None, "D")),
					(_("Performance"), (7, "P")),
					(_("Information"), (8, "I"))
				])


def get_predefined_columns():
	return [v[0] for k, v in iter(predefined_settings.items()) if v[0] is not None]


def get_predefined_nameid(column):
	for k, v in iter(predefined_settings.items()):
		if v[0] == column:
			return k, v[1]


def get_predefined_value(key):
	if key in predefined_settings:
		return predefined_settings[key]
	else:
		return predefined_settings[next_predefined_settings()]


def next_predefined_settings(key=""):
	if key not in predefined_settings:
		key = _("Custom")
	pdvcycle = cycle(predefined_settings.items())
	for k, v in pdvcycle:
		if k == key:
			k, v = next(pdvcycle)
			if v[0] is None:
				key = k
			else:
				return k


# The pages of the menu: name of the section, setup level of Enigma2 from which it is shown
SETUP_PAGES = (("GENERAL", 0), ("KEYMAPPING", 0), ("AUTOSTART", 0), ("DISPLAY-SETTINGS", 0), ("DVD / BLU-RAY / FOLDERS", 1),
	("OTHER", 0), ("TRASHCAN", 0), ("LANGUAGE", 1), ("DELAYS", 2), ("AUDIO METADATA", 0))
DESIGN_PAGES = (("SKIN-SETTINGS", 0), ("LIST AND COVERS", 0))
PAGE_TITLES = {"DISPLAY-SETTINGS": "Movie list", "SKIN-SETTINGS": "Look"}


def sectionTitle(section):
	"""The name of a section in normal letters."""
	if section in PAGE_TITLES:
		return _(PAGE_TITLES[section])

	def normal(word):
		if word.group() == "DVD":
			return "DVD"
		# Short words like "and" stay small
		return word.group().lower() if word.start() and len(word.group()) <= 3 and word.group() not in ("BLU", "RAY") else word.group().capitalize()
	return sub(r"[^\W\d_]+", normal, _(section))


class EnhancedMovieCenterMenu(ConfigListScreenExt, Screen):
	if sz_w == 1920:
		skin = """
		<screen name="EnhancedMovieCenterMenu" position="center,110" size="1800,930" title="EnhancedMovieCenterMenu">
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/red.png" position="10,5" size="300,70" alphatest="blend"/>
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/green.png" position="310,5" size="300,70" alphatest="blend"/>
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img_fhd/blue.png" position="610,5" size="300,70" alphatest="blend"/>
		<widget backgroundColor="#9f1313" font="Regular;30" halign="center" name="key_red" position="10,5" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" size="300,70" transparent="1" valign="center" zPosition="1" />
		<widget backgroundColor="#1f771f" font="Regular;30" halign="center" name="key_green" position="310,5" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" size="300,70" transparent="1" valign="center" zPosition="1" />
		<widget backgroundColor="#18188b" font="Regular;30" halign="center" name="key_blue" position="610,5" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" size="300,70" transparent="1" valign="center" zPosition="1" />
		<widget font="Regular;34" halign="right" position="1650,25" render="Label" size="120,40" source="global.CurrentTime">
			<convert type="ClockToText">Default</convert>
		</widget>
		<widget font="Regular;34" halign="right" position="1240,25" render="Label" size="400,40" source="global.CurrentTime" >
			<convert type="ClockToText">Date</convert>
		</widget>
		<eLabel backgroundColor="#818181" position="10,80" size="1780,1" />
		<widget enableWrapAround="1" name="config" itemHeight="45" position="10,90" scrollbarMode="showOnDemand" size="1780,630" />
		<eLabel backgroundColor="#818181" position="10,730" size="1780,1" />
		<widget font="Regular;32" halign="center" position="10,740" render="Label" size="1780,180" source="help" valign="center" />
		</screen>"""
	else:
		skin = """
		<screen name="EnhancedMovieCenterMenu" position="center,80" size="1200,610" title="EnhancedMovieCenterMenu">
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/red.png" position="10,5" size="200,40" alphatest="blend"/>
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/green.png" position="210,5" size="200,40" alphatest="blend"/>
		<ePixmap pixmap="/usr/lib/enigma2/python/Plugins/Extensions/EMCMod/img/blue.png" position="410,5" size="200,40" alphatest="blend"/>
		<widget name="key_red" position="10,5" size="200,40" zPosition="1" font="Regular;20" halign="center" valign="center" backgroundColor="#9f1313" transparent="1" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" />
		<widget name="key_green" position="210,5" size="200,40" zPosition="1" font="Regular;20" halign="center" valign="center" backgroundColor="#1f771f" transparent="1" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" />
		<widget name="key_blue" position="410,5" size="200,40" zPosition="1" font="Regular;20" halign="center" valign="center" backgroundColor="#18188b" transparent="1" foregroundColor="white" shadowColor="black" shadowOffset="-2,-2" />
		<widget source="global.CurrentTime" render="Label" position="1130,12" size="60,25" font="Regular;22" halign="right">
			<convert type="ClockToText">Default</convert>
		</widget>
		<widget source="global.CurrentTime" render="Label" position="820,12" size="300,25" font="Regular;22" halign="right">
			<convert type="ClockToText">Format:%A %d. %B</convert>
		</widget>
		<eLabel position="10,50" size="1180,1" backgroundColor="#818181" />
		<widget name="config" itemHeight="30" position="10,55" size="1180,450" enableWrapAround="1" scrollbarMode="showOnDemand" />
		<eLabel position="10,510" size="1180,1" backgroundColor="#818181" />
		<widget source="help" valign="center" render="Label" position="10,513" size="1180,95" font="Regular;20" halign="center" />
		</screen>"""

	def __init__(self, session, section=None):
		"""section: the name of the one section to show, or None for all of them."""
		Screen.__init__(self, session)
		self.section_shown = section
		self.skinName = "EnhancedMovieCenterMenu"
		self.skin = EnhancedMovieCenterMenu.skin
		LineSkin.applyTo(self, LineSkin.setupSkin)
		self.pageTitle = sectionTitle(section) if section else _("Setup")

		self["actions"] = ActionMap(["SetupActions", "OkCancelActions", "EMCModConfigActions"],
		{
			"ok": self.keyOK,
			"cancel": self.keyCancel,
			"red": self.keyCancel,
			"up": self.keyUp,
			"down": self.keyDown,
			"green": self.keySaveNew,
			"blueshort": self.loadPredefinedSettings,
			"bluelong": self.loadDefaultSettings,
			"nextBouquet": self.keyPreviousSection,
			"prevBouquet": self.keyNextSection,
		}, -2)  # higher priority

		self["key_red"] = Button(_("Cancel"))
		self["key_green"] = Button(_("Save"))
		self["key_blue"] = Button()
		self["help"] = StaticText()

		# Key short / long pressed detection
		self.keylong = False

		self.list = []
		self.EMCConfig = []
		ConfigListScreenExt.__init__(self, self.list, on_change=self.changedEntry)
		self.needsRestartFlag = False
		self.defineConfig()
		self.createConfig()

		self.reloadTimer = eTimer()
		self.reloadTimer.callback.append(self.createConfig)

		# Override selectionChanged because our config tuples have a size bigger than 2
		def selectionChanged():
			current = self["config"].getCurrent()
			if self["config"].current != current:
				if self["config"].current:
					try:
						self["config"].current[1].onDeselect(self.session)
					except:
						pass
				if current:
					try:
						current[1].onSelect(self.session)
					except:
						pass
				self["config"].current = current
			for x in self["config"].onSelectionChanged:
				try:
					x()
				except:
					pass
		self["config"].selectionChanged = selectionChanged
		self["config"].onSelectionChanged.append(self.updateHelp)

		#Todo Remove if there is another solution, maybe thinkabout xml
		# config.EMCMod.movie_finished_clean.addNotifier(self.changedEntry, initial_call=False, immediate_feedback=True)

	def defineConfig(self):

		self.section = 400 * "¯"

		#          _config list entry
		#          _                                                  , config element
		#          _                                                  ,                                     , function called on save
		#          _                                                  ,                                     ,                       , function called if user has pressed OK
		#          _                                                  ,                                     ,                       ,                       , usage setup level from E2
		#          _                                                  ,                                     ,                       ,                       ,   0: simple+
		#          _                                                  ,                                     ,                       ,                       ,   1: intermediate+
		#          _                                                  ,                                     ,                       ,                       ,   2: expert+
		#          _                                                  ,                                     ,                       ,                       ,       , depends on relative parent entries
		#          _                                                  ,                                     ,                       ,                       ,       ,   parent config value < 0 = true
		#          _                                                  ,                                     ,                       ,                       ,       ,   parent config value > 0 = false
		#          _                                                  ,                                     ,                       ,                       ,       ,             , _context sensitive help text
		#          _                                                  ,                                     ,                       ,                       ,       ,             ,                                                          , performance value
		#          _                                                  ,                                     ,                       ,                       ,       ,             ,                                                          ,                   , information value
		#          _ 0                                                , 1                                   , 2                     , 3                     , 4     , 5           , 6                                                        , 7                 , 8
		self.EMCConfig = [
			(self.section, _("GENERAL"), None, None, 0, [], "", None, None),
			(_("About"), config.EMCMod.fake_entry, None, self.showInfo, 0, [], _("HELP_About"), None, None),
			(_("Disable EMC"), config.EMCMod.ml_disable, self.needsRestart, None, 1, [], _("HELP_Disable EMC"), None, None),
			(_("Start EMC with"), config.EMCMod.movie_launch, self.launchListSet, None, 0, [], _("HELP_Start EMC with"), None, None),
			(_("Show plugin config in extensions menu"), config.EMCMod.extmenu_plugin, self.needsRestart, None, 0, [], _("HELP_Show plugin config in extensions menu"), None, None),
			(_("Show EMC in main menu"), config.EMCMod.mainmenu_list, self.needsRestart, None, 0, [], _("HELP_Show EMC in main menu"), None, None),
			(_("Show EMC in extensions menu"), config.EMCMod.extmenu_list, self.needsRestart, None, 0, [], _("HELP_Show EMC in extensions menu"), None, None),

			(self.section, _("KEYMAPPING"), None, None, 0, [], "", None, None),
			(_("Bouquet buttons behaviour"), config.EMCMod.bqt_keys, None, None, 0, [], _("HELP_Bouquet buttons behaviour"), None, None),
			(_("List entries to skip"), config.EMCMod.list_skip_size, None, None, 0, [], _("HELP_List entries to skip"), None, None),
			(_("Red button function"), config.EMCMod.movie_redfunc, None, None, 0, [], _("HELP_Red button function"), None, None),
			(_("Long Red button function"), config.EMCMod.movie_longredfunc, None, None, 0, [], _("HELP_Long Red button function"), None, None),
			#(  _("Green button function")                         , config.EMCMod.movie_greenfunc          , None                  , None                  , 0     , []          , _("HELP_Green button function")                          , None              , None ),
			(_("Yellow button function"), config.EMCMod.movie_yellowfunc, None, None, 0, [], _("HELP_Yellow button function"), None, None),
			(_("Long Yellow button function"), config.EMCMod.movie_longyellowfunc, None, None, 0, [], _("HELP_Long Yellow button function"), None, None),
			(_("Blue button function"), config.EMCMod.movie_bluefunc, None, None, 0, [], _("HELP_Blue button function"), None, None),
			(_("Long Blue button function"), config.EMCMod.movie_longbluefunc, None, None, 0, [], _("HELP_Long Blue button function"), None, None),
			(_("LongInfo Button"), config.EMCMod.InfoLong, None, None, 0, [], _("HELP_LongInfo Button"), None, None),

			(self.section, _("AUTOSTART"), None, None, 0, [], "", None, None),
			(_("daily auto-start"), config.EMCMod.restart, self.autoRestartInfo, self.autoRestartInfo, 1, [], _("HELP_Daily auto-start"), None, None),
			(_("auto-start window begin"), config.EMCMod.restart_begin, None, None, 1, [-1], _("HELP_auto-start window begin"), None, None),
			(_("auto-start window end"), config.EMCMod.restart_end, None, None, 1, [-2], _("HELP_auto-start window end"), None, None),
			(_("Force standby after auto-restart"), config.EMCMod.restart_stby, None, None, 1, [-3], _("HELP_Force standby after auto-start"), None, None),

			(self.section, "", None, None, 0, [], "", None, None),
			(_("Movie home at start"), config.EMCMod.CoolStartHome, None, None, 0, [], _("HELP_Movie home at start"), "false", None),
			(_("Default sort mode"), config.EMCMod.moviecenter_sort, None, None, 0, [], _("HELP_Sort mode at startup"), None, None),

			(_("Movie home home path"), config.EMCMod.movie_homepath, self.validatePath, self.openLocationBox, 0, [], _("HELP_Movie home home path"), None, None),
			(_("EMC path access limit"), config.EMCMod.movie_pathlimit, self.validatePath, self.openLocationBox, 1, [], _("HELP_EMC path access limit"), None, None),

			(_("Cursor predictive move after selection"), config.EMCMod.moviecenter_selmove, None, None, 0, [], _("HELP_Cursor predictive move after selection"), None, None),

			(self.section, _("DISPLAY-SETTINGS"), None, None, 0, [], "", None, None),
			(_("Show symlinks"), config.EMCMod.symlinks_show, None, None, 0, [], _("HELP_Show symlinks"), None, True),
			(_("Show directories"), config.EMCMod.directories_show, None, None, 0, [], _("HELP_Show directories"), None, True),
			(_("Show directories within movielist"), config.EMCMod.directories_ontop, None, None, 0, [-1], _("HELP_Show directories within movielist"), False, True),
			(_("Configured directories at the top of movielist"), config.EMCMod.cfgtopdir_enable, None, None, 0, [-2, -1], _("HELP_Configure in etc/enigma2/emcmod-topdir.cfg"), False, True),
			(_("Show directories information"), config.EMCMod.directories_info, None, None, 0, [-3], _("HELP_Show directories information"), "", "CS"),
			(_("Text shown for initially unknown file count"), config.EMCMod.count_default_text, None, None, 0, [-4, -1], _("HELP_Text shown for initially unknown file count"), None, None),
			(_("Text shown for initially unknown count and size"), config.EMCMod.count_size_default_text, None, None, 0, [-5, -2], _("HELP_Text shown for initially unknown count and size"), None, None),
			(_("Text shown for initially unknown directory size"), config.EMCMod.size_default_text, None, None, 0, [-6, -3], _("HELP_Text shown for initially unknown directory size"), None, None),
			(_("Icon shown for initially unknown count / size"), config.EMCMod.count_size_default_icon, None, None, 0, [-7, -4], _("HELP_Icon shown for initially unknown count / size"), None, None),
			(_("Show directory size in skin"), config.EMCMod.directories_size_skin, None, None, 0, [], _("HELP_Show directory size in skin"), None, None),

			(_("Show the search field"), config.EMCMod.search_field, None, None, 0, [], _("HELP_Show the search field"), None, True),
			(_("Show \"Continue watching\""), config.EMCMod.continue_watching, None, None, 0, [], _("HELP_Show Continue watching"), None, True),
			(_("Continue watching: not after (days)"), config.EMCMod.continue_days, None, None, 0, [-1], _("HELP_Continue watching: not after (days)"), None, None),
			(_("Show the contents of folders on the right"), config.EMCMod.folder_preview, None, None, 0, [], _("HELP_Show the contents of folders"), None, None),
			(_("Group the episodes of a series"), config.EMCMod.series_group, None, None, 0, [], _("HELP_Group the episodes of a series"), None, True),
			(_("Offer the next episode"), config.EMCMod.next_episode, None, None, 0, [], _("HELP_Offer the next episode"), None, None),
			(_("Sort new episodes into the folder of the series"), config.EMCMod.series_sort, None, None, 0, [], _("HELP_Sort new episodes into the folder of the series"), None, None),
			(_("Show Latest Recordings directory"), config.EMCMod.latest_recordings, None, None, 0, [], _("HELP_Show Latest Recordings directory"), None, True),
			(_("Latest Recordings directory limit"), config.EMCMod.latest_recordings_limit, None, None, 0, [-1], _("HELP_Latest Recordings directory limit"), None, True),
			(_("Latest Recordings directory use emcmod-noscan.cfg"), config.EMCMod.latest_recordings_noscan, None, None, 0, [-2], _("HELP_Latest Recordings directory use emcmod-noscan.cfg"), None, True),
			(_("Show VLC directory"), config.EMCMod.vlc, None, None, 0, [], _("HELP_Show VLC directory"), None, True),
			(_("Show Bookmarks in movielist"), config.EMCMod.bookmarks, None, None, 0, [], _("HELP_Show Bookmarks in movielist"), "No", "Both"),
			(_("Use cache for files and directories"), config.EMCMod.files_cache, None, None, 0, [], _("HELP_Use cache for files and directories"), True, None),
			(_("Minimum file cache limit (0=cache everything)"), config.EMCMod.min_file_cache_limit, None, None, 0, [-1], _("HELP_Minimum file cache limit"), None, False),
			(_("Cache recording information (useful for network shares)"), config.EMCMod.meta_cache, None, None, 0, [], _("HELP_Cache recording information"), None, None),
			(_("Show experimental options"), config.EMCMod.show_experimental_options, None, None, 0, [], _("HELP_Show experimental options"), None, False),
			(_("Don't auto scan size of dirs from emcmod-noscan.cfg"), config.EMCMod.dir_info_usenoscan, None, None, 0, [-1], _("HELP_Don't auto scan size of dirs from emcmod-noscan.cfg"), None, False),
			(_("Limit file operations in dirs from emcmod-noscan.cfg"), config.EMCMod.limit_fileops_noscan, None, None, 0, [-2], _("HELP_Limit file operations in dirs from emcmod-noscan.cfg"), None, False),
			(_("After file OPs only re-scan affected dirs"), config.EMCMod.rescan_only_affected_dirs, None, None, 0, [-3], _("HELP_After file OPs only re-scan affected dirs"), None, False),
			(_("Wake device when entering dir from emcmod-noscan.cfg"), config.EMCMod.noscan_wake_on_entry, None, None, 0, [-4], _("HELP_Wake device when entering dir from emcmod-noscan.cfg"), None, False),
			(_("Check for dead links"), config.EMCMod.check_dead_links, None, None, 0, [-5], _("HELP_Check for dead links"), None, None),

			(self.section, _("DVD / BLU-RAY / FOLDERS"), None, None, 1, [], "", None, None),
			(_("Hide configured entries"), config.EMCMod.cfghide_enable, None, None, 1, [], _("HELP_cfghide_enable"), True, True),
			(_("Scan for DVD structures"), config.EMCMod.check_dvdstruct, None, None, 1, [], _("HELP_Scan for DVD structures"), False, True),
			(_("Scan for movie structures"), config.EMCMod.check_moviestruct, None, None, 1, [], _("HELP_Scan for movie structures"), False, True),
			(_("Scan for bluray structures"), config.EMCMod.check_blustruct, None, None, 1, [], _("HELP_Scan for bluray structures"), False, True),
			(_("Scan for bluray structures in .iso"), config.EMCMod.check_blustruct_iso, None, None, 0, [], _("HELP_Scan for bluray structures in .iso"), False, True),
			(_("Suppress scan in selected folders"), config.EMCMod.cfgscan_suppress, None, None, 1, [], _("HELP_cfgscan_suppress"), True, True),
			(_("Scan linked folders"), config.EMCMod.scan_linked, None, None, 1, [], _("HELP_scan_linked"), False, True),

			(self.section, _("OTHER"), None, None, 0, [], "", None, None),
			(_("Try to load titles from .meta files"), config.EMCMod.movie_metaload, None, None, 0, [], _("HELP_Try to load titles from .meta files"), None, True),
			(_("Try to load extra title and more from .meta files"), config.EMCMod.movie_metaload_all, None, None, 0, [-1], _("HELP_Try to load extra title and more from .meta files"), "no", "title"),
			(_("Try to load titles from .eit files"), config.EMCMod.movie_eitload, None, None, 0, [], _("HELP_Try to load titles from .eit files"), False, True),
			(_("Replace special chars in title"), config.EMCMod.replace_specialchars, None, None, 2, [], _("HELP_Replace special chars in title"), False, None),
			(_("Show Movie Format"), config.EMCMod.movie_show_format, None, None, 0, [], _("HELP_Show Movie Format"), False, True),
			(_("Show Cut-Nr if exist"), config.EMCMod.movie_show_cutnr, None, None, 0, [], _("HELP_Show Cut-Nr if exist"), False, True),
			(_("Resolve links and show real path"), config.EMCMod.movie_real_path, None, None, 0, [], _("HELP_Resolve links and show real path"), False, True),
			(_("Show Path if no extended description available"), config.EMCMod.show_path_extdescr, None, None, 0, [], _("HELP_Show Path if no extended description available"), False, True),
		]

		self.EMCConfig.extend(
		[
			(self.section, "", None, None, 0, [], "", None, None),
			(_("Show message if file added to playlist"), config.EMCMod.playlist_message, None, None, 0, [], _("HELP_Show message if file added to playlist"), None, None),
			(_("No resume below 10 seconds"), config.EMCMod.movie_ignore_firstcuts, None, None, 1, [], _("HELP_No resume below 10 seconds"), None, None),
			(_("Jump to first mark when playing movie"), config.EMCMod.movie_jump_first_mark, None, None, 1, [], _("HELP_Jump to first mark when playing movie"), None, None),
			(_("Rewind finished movies before playing"), config.EMCMod.movie_rewind_finished, None, None, 1, [], _("HELP_Rewind finished movies before playing"), None, None),
			(_("Always save last played progress as marker"), config.EMCMod.movie_save_lastplayed, None, None, 1, [], _("HELP_Always save last played progress as marker"), None, None),
			(_("Zap to channel after record EOF"), config.EMCMod.record_eof_zap, None, None, 1, [], _("HELP_Zap to channel after record EOF"), None, None),
			(_("Show real length of running records"), config.EMCMod.record_show_real_length, None, None, 1, [], _("HELP_Show real length of running records"), None, True),
		]
		)
		if hasCutlistDownloader:
			self.EMCConfig.append(
			(_("Download cutlist from Cutlist.at"), config.EMCMod.cutlist_at_download, None, None, 1, [], _("HELP_Download cutlist from Cutlist.at"), False, True),
		)
		self.EMCConfig.extend(
		[
			(self.section, _("TRASHCAN"), None, None, 0, [], "", None, None),
			(_("Trashcan enable"), config.EMCMod.movie_trashcan_enable, None, self.openLocationBox, 0, [], _("HELP_Trashcan enable"), None, None),
			(_("Trashcan path"), config.EMCMod.movie_trashcan_path, self.validatePath, self.openLocationBox, 0, [-1], _("HELP_Trashcan path"), None, None),
			(_("Show trashcan directory"), config.EMCMod.movie_trashcan_show, None, None, 0, [-2], _("HELP_Show trashcan directory"), None, True),
			(_("Trashcan at the end of the list"), config.EMCMod.trashcan_last, None, None, 0, [-3, -1], _("HELP_Trashcan at the end of the list"), None, None),
			(_("Show trashcan information"), config.EMCMod.movie_trashcan_info, None, None, 0, [-4, -2], _("HELP_Dynamic trashcan"), "", "CS"),
			(_("Delete validation"), config.EMCMod.movie_delete_validation, None, None, 0, [-5], _("HELP_Delete validation"), None, None),

			(_("Enable daily trashcan cleanup"), config.EMCMod.movie_trashcan_clean, self.trashCleanupSetup, None, 0, [-6], _("HELP_Enable daily trashcan cleanup"), None, None),
			(_("Daily cleanup time"), config.EMCMod.movie_trashcan_ctime, None, None, 0, [-7, -1], _("HELP_Daily cleanup time"), None, None),
			(_("How many days files may remain in trashcan"), config.EMCMod.movie_trashcan_limit, None, None, 0, [-8, -2], _("HELP_How many days files may remain in trashcan"), None, None),
			(_("Move finished movies in trashcan"), config.EMCMod.movie_finished_clean, None, None, 2, [-9, -3], _("HELP_Move finished movies in trashcan"), None, None),
			(_("Age of finished movies in movie folder (days)"), config.EMCMod.movie_finished_limit, None, None, 2, [-10, -4, -1], _("HELP_Age of finished movies in movie folder (days)"), None, None),

			(self.section, "", None, None, 0, [], "", None, None),
			(_("Display directory reading text"), config.EMCMod.moviecenter_loadtext, None, None, 1, [], _("HELP_Display directory reading text"), None, None),
			(_("EMC always reload after open"), config.EMCMod.movie_reload, None, None, 1, [], _("HELP_EMC always reload after open"), False, None),
			(_("EMC re-open list after STOP-press"), config.EMCMod.movie_reopen, None, None, 1, [], _("HELP_EMC re-open list after STOP-press"), None, None),
			(_("EMC re-open list after Movie end"), config.EMCMod.movie_reopenEOF, None, None, 1, [], _("HELP_EMC re-open list after Movie end"), None, None),

			(_("Leave Movie with Exit"), config.EMCMod.movie_exit, None, None, 0, [], _("HELP_Leave Movie with Exit"), None, None),

			(_("Hide movies being moved"), config.EMCMod.movie_hide_mov, None, None, 1, [], _("HELP_Hide movies being moved"), None, None),
			(_("Hide movies being deleted"), config.EMCMod.movie_hide_del, None, None, 1, [], _("HELP_Hide movies being deleted"), None, None),

			(_("Enable remote recordings"), config.EMCMod.remote_recordings, None, None, 1, [], _("HELP_Enable remote recordings"), False, None),
			(_("Automatic timers list cleaning"), config.EMCMod.timer_autocln, None, None, 1, [], _("HELP_Automatic timers list cleaning"), None, None),

			(self.section, _("LANGUAGE"), None, None, 1, [], "", None, None),
			(_("Enable playback auto-subtitling"), config.EMCMod.autosubs, None, None, 1, [], _("HELP_Enable playback auto-subtitling"), None, None),
			(_("Primary playback subtitle language"), config.EMCMod.sublang1, None, None, 1, [-1], _("HELP_Primary playback subtitle language"), None, None),
			(_("Secondary playback subtitle language"), config.EMCMod.sublang2, None, None, 1, [-2], _("HELP_Secondary playback subtitle language"), None, None),
			(_("Tertiary playback subtitle language"), config.EMCMod.sublang3, None, None, 1, [-3], _("HELP_Tertiary playback subtitle language"), None, None),
			(_("Enable playback auto-language selection"), config.EMCMod.autoaudio, None, None, 1, [], _("HELP_Enable playback auto-language selection"), None, None),
			(_("Enable playback AC3-track first"), config.EMCMod.autoaudio_ac3, None, None, 1, [-1], _("HELP_Enable playback AC3-track first"), None, None),
			(_("Primary playback audio language"), config.EMCMod.audlang1, None, None, 1, [-2], _("HELP_Primary playback audio language"), None, None),
			(_("Secondary playback audio language"), config.EMCMod.audlang2, None, None, 1, [-3], _("HELP_Secondary playback audio language"), None, None),
			(_("Tertiary playback audio language"), config.EMCMod.audlang3, None, None, 1, [-4], _("HELP_Tertiary playback audio language"), None, None),

			(self.section, _("DELAYS"), None, None, 2, [], "", None, None),
			(_("Description field update delay"), config.EMCMod.movie_descdelay, None, None, 2, [], _("HELP_Description field update delay"), None, None),
			(_("Key period value (50-900)"), config.EMCMod.key_period, setupKeyResponseValues, None, 2, [], _("HELP_Key period value (50-900)"), None, None),
			(_("Key repeat value (250-900)"), config.EMCMod.key_repeat, setupKeyResponseValues, None, 2, [], _("HELP_Key repeat value (250-900)"), None, None),

			(self.section, _("SKIN-SETTINGS"), None, None, 0, [], "", None, None),
			(_("Use original EMC-skin (needs reopen)"), config.EMCMod.use_orig_skin, None, None, 0, [], _("HELP_Use original EMC-skin (needs reopen)"), None, None),
			(_("Style for original EMC-skin (needs reopen)"), config.EMCMod.skinstyle, None, None, 0, [-1], _("HELP_Style for original EMC-skin (needs reopen)"), None, None),
			(_("Colour"), config.EMCMod.theme, None, None, 0, [-2], _("HELP_Colour"), None, None),
			(_("Windows"), config.EMCMod.window_style, None, None, 0, [-3], _("HELP_Windows"), None, None),
			(_("Transparency"), config.EMCMod.transparency, None, None, 0, [-4], _("HELP_Transparency"), None, None),
			(_("Text size of the movie list"), config.EMCMod.text_size, None, None, 0, [-5], _("HELP_Text size of the movie list"), None, None),

			(_("Listbox is skin able"), config.EMCMod.skin_able, None, None, 0, [], _("HELP_Listbox is skin able"), None, None),

			(self.section, _("LIST AND COVERS"), None, None, 0, [], "", None, None),
			(_("Date format"), config.EMCMod.movie_date_format, None, None, 0, [], _("HELP_Date format"), None, None),
			(_("Horizontal alignment for date"), config.EMCMod.movie_date_position, None, None, 0, [], _("HELP_Horizontal alignment for date"), None, None),
			(_("Horizontal alignment for count / size"), config.EMCMod.count_size_position, None, None, 0, [], _("HELP_Horizontal alignment for count / size"), None, None),

			(_("Show movie icons"), config.EMCMod.movie_icons, None, None, 0, [], _("HELP_Show movie icons"), False, True),
			(_("Show link arrow"), config.EMCMod.link_icons, None, None, 0, [-1], _("HELP_Show link arrow"), False, True),

			(_("Show movie picons"), config.EMCMod.movie_picons, None, None, 0, [], _("HELP_Show movie picons"), None, None),
			(_("Position movie picons"), config.EMCMod.movie_picons_pos, None, None, 0, [8, -1], _("HELP_Position movie picons"), None, None),
			(_("Own Path to movie picons"), config.EMCMod.movie_picons_path_own, None, None, 0, [-2], _("HELP_Own Path to movie picons"), None, None),
			(_("Path to movie picons"), config.EMCMod.movie_picons_path, None, self.openLocationBox, 0, [-3, -1], _("HELP_Path to movie picons"), None, None),

			(_("Show movie progress"), config.EMCMod.movie_progress, None, None, 0, [], _("HELP_Show movie progress"), "", "PB"),
			(_("Short watching percent"), config.EMCMod.movie_watching_percent, None, None, 0, [-1], _("HELP_Short watching percent"), None, None),
			(_("Finished watching percent"), config.EMCMod.movie_finished_percent, None, None, 0, [-2], _("HELP_Finished watching percent"), None, None),
			(_("Default color for unwatched movie"), config.EMCMod.color_unwatched, None, None, 0, [-3], _("HELP_Default color unwatched"), None, None),
			(_("Default color for partially watched movie"), config.EMCMod.color_watching, None, None, 0, [-4], _("HELP_Default color partially watched"), None, None),
			(_("Default color for watched movie"), config.EMCMod.color_finished, None, None, 0, [-5], _("HELP_Default color watched"), None, None),
			(_("Default color for recording movie"), config.EMCMod.color_recording, None, None, 0, [-6], _("HELP_Default color recording"), None, None),
			(_("Default color for highlighted movie"), config.EMCMod.color_highlight, None, None, 0, [-7], _("HELP_Default color highlighted"), None, None),
			(_("Mark new recordings with a star"), config.EMCMod.mark_latest_files, None, None, 0, [], _("HELP_Mark new recordings with a star"), False, True),
			(_("Show Cover"), config.EMCMod.movie_cover, None, None, 0, [], _("HELP_Show Cover"), False, None),
			(_("Cover delay in ms"), config.EMCMod.movie_cover_delay, None, None, 0, [-1], _("HELP_Cover delay in ms"), 1000, None),

			(_("Show fallback cover"), config.EMCMod.movie_cover_fallback, None, None, 0, [-2], _("HELP_Fallback Cover"), None, None),
			(_("Download covers"), config.EMCMod.cover_download, None, None, 0, [-3], _("HELP_Download covers"), None, None),
		]
		)

		self.EMCConfig.extend(
		[
			(_("Cover background"), config.EMCMod.movie_cover_background, None, None, 0, [-4], _("HELP_Cover background"), None, None),
		]
		)

		self.EMCConfig.extend(
		[
			(_("Show movie preview"), config.EMCMod.movie_preview, None, None, 0, [], _("HELP_Show movie preview"), False, None),
			(_("Movie preview delay in ms"), config.EMCMod.movie_preview_delay, None, None, 0, [-1], _("HELP_Movie preview delay in ms"), 3000, None),
			(_("Start movie preview before last position"), config.EMCMod.movie_preview_offset, None, None, 0, [-2], _("HELP_Movie preview offset in seconds"), None, None),
			(_("Hide MiniTV"), config.EMCMod.hide_miniTV, None, None, 0, [], _("HELP_hide_MiniTV"), "never", "never"),
			(_("Hide MiniTV if Cover is shown"), config.EMCMod.hide_miniTV_cover, None, None, 0, [], _("HELP_hide_MiniTV cover"), None, None),
		]
		)

		self.EMCConfig.extend(
		[
			(_("Method of hiding MiniTV"), config.EMCMod.hide_miniTV_method, None, None, 0, [], _("HELP_hide_MiniTV_method"), "stopService", "stopService"),
		]
		)

		self.EMCConfig.extend(
		[
			(self.section, _("AUDIO METADATA"), None, None, 0, [], "", None, None),
		]
		)

		self.EMCConfig.extend(
		[
			(_("Show audio metadata"), config.EMCMod.mutagen_show, None, None, 0, [], _("HELP_Show audio metadata"), None, None),
		]
		)

		self.EMCConfig.extend(
		[
			(self.section, _("DEBUG"), None, None, 2, [], "", None, None),
			(_("Enable EMC debug output"), config.EMCMod.debug, self.dbgChange, None, 2, [], _("HELP_Enable EMC debug output"), False, None),
			(_("EMC output directory"), config.EMCMod.folder, self.validatePath, self.openLocationBox, 2, [-1], _("HELP_EMC output directory"), None, None),
			(_("Debug output file name"), config.EMCMod.debugfile, None, None, 2, [-2], _("HELP_Debug output file name"), None, None),
		]
		)

	def shownConfig(self):
		"""(index, entry) of the entries of the shown section."""
		shown = self.section_shown is None
		for i, conf in enumerate(self.EMCConfig):
			# A section without a name is only a gap
			if conf[0] == self.section and conf[1] and self.section_shown:
				shown = conf[1] == _(self.section_shown)
				if shown:
					continue
			if shown:
				yield i, conf

	def createConfig(self):
		list = []
		previewSettings = (config.EMCMod.movie_preview, config.EMCMod.movie_preview_delay, config.EMCMod.movie_preview_offset, config.EMCMod.hide_miniTV_cover)
		pds = get_predefined_columns()
		pdname = ""
		for i, conf in self.shownConfig():
			# 0 entry text
			# 1 variable
			# 2 validation
			# 3 pressed ok
			# 4 setup level
			# 5 parent entries
			# 6 help text
			# Config item must be valid for current usage setup level
			if conf[1] is config.EMCMod.transparency and LineSkin.windowStyle() != "flat":
				continue		# the glass has a fixed transparency
			if any(conf[1] is setting for setting in previewSettings) and LineSkin.tvBehind():
				continue		# these need the small TV window
			if config.usage.setup_level.index >= conf[4]:
				# Parent entries must be true
				for parent in conf[5]:
					if parent < 0:
						if not self.EMCConfig[i + parent][1].value:
							break
					elif parent > 0:
						if self.EMCConfig[i - parent][1].value:
							break
				else:
					# Loop fell through without a break
					if conf[0] == self.section:
						if len(list) > 1:
							list.append(getConfigListEntry("", config.EMCMod.fake_entry, None, None, 0, [], ""))
						if conf[1]:		# a section without a name is only a gap
							list.append(getConfigListEntry(conf[1]))
							list.append(getConfigListEntry(conf[0]))
					else:
						list.append(getConfigListEntry(conf[0], conf[1], conf[2], conf[3], conf[4], conf[5], conf[6]))  # not needed conf[7], conf[8]
					# Check for predefined config match
					for i, pd in enumerate(pds[:]):
						if conf[pd] is not None:
							#print conf[1].value, conf[pd]
							if conf[1].value != conf[pd]:
								# Settings are not equal: Delete it, because we don't have to test the rest of the config elements
								pds.remove(pd)
								continue
		self.list = list
		self["config"].setList(self.list)
		if self.section_shown:
			# The presets are for all settings together
			self.setTitle(self.pageTitle)
			self["key_blue"].setText(_("Default"))
			return
		if pds:
			pdname, id = get_predefined_nameid(pds[0])
			self.setTitle(self.pageTitle + " <" + id + ">")
		else:
			self.setTitle(self.pageTitle)
		self["key_blue"].setText(next_predefined_settings(pdname))

	def loadPredefinedSettings(self):
		#WORKAROUND E2 doesn't send dedicated short or long pressed key events
		if self.keylong:
			self.keylong = False
		if self.section_shown:
			self.loadPageDefaults()
			return
		# Load next predefined values, Button text indicates already the next values
		column, id = get_predefined_value(self["key_blue"].getText())
		# Refresh is done implizit on change
		for i, conf in self.shownConfig():
			#print conf
			# None values will be ignored
			if conf[column] is not None:
				#print conf[1].value, conf[column]
				conf[1].value = conf[column]
		self.createConfig()

	def loadPageDefaults(self):
		self.session.openWithCallback(self.loadDefaultSettingsCB, MessageBox, _("Set all settings of this page to their defaults?"), MessageBox.TYPE_YESNO, default=False)

	def loadDefaultSettings(self):
		self.keylong = True
		if self.section_shown:
			self.loadPageDefaults()
			return
		self.session.openWithCallback(self.loadDefaultSettingsCB, MessageBox, _("Load default settings will overwrite all settings, really load them?"), MessageBox.TYPE_YESNO)

	def loadDefaultSettingsCB(self, result):
		if result:
			# Refresh is done implizit on change
			for i, conf in self.shownConfig():
				if len(conf) > 1 and conf[0] != self.section:
					conf[1].value = conf[1].default
			self.createConfig()

	def changedEntry(self, addNotifierDummy=None):
		if self.reloadTimer.isActive():
			self.reloadTimer.stop()
		self.reloadTimer.start(50, True)

	def updateHelp(self):
		cur = self["config"].getCurrent()
		self["help"].text = cur and cur[6] or ""

	def autoRestartInfo(self, dummy=None):
		emcTasker.ShowAutoRestartInfo()

	def dbgChange(self, element):
		if element.value is True:
			pass
		else:
			emcTasker.shellExecute("rm -f " + os.path.join(config.EMCMod.folder.value, config.EMCMod.debugfile.value))

	def dirSelected(self, res):
		if res is not None:
			res = os.path.normpath(res)
			self["config"].getCurrent()[1].value = res

	def keyOK(self):
		try:
			current = self["config"].getCurrent()
			current and current[3](current[1])
		except:
			pass

	def keySaveNew(self):
		config.EMCMod.needsreload.value = True

		if isinstance(config.EMCMod.movie_finished_clean.notifiers, dict):
			if hasattr(config.EMCMod.movie_finished_clean, "clearNotifiers"):
				config.EMCMod.movie_finished_clean.clearNotifiers()
			else:
				config.EMCMod.movie_finished_clean.notifiers = {}
		elif isinstance(config.EMCMod.movie_finished_clean.notifiers, list):
			if hasattr(config.EMCMod.movie_finished_clean, "clearNotifiers"):
				config.EMCMod.movie_finished_clean.clearNotifiers()
			else:
				config.EMCMod.movie_finished_clean.notifiers = []

		for i, entry in enumerate(self.list):
			if len(entry) > 1:
				if entry[1].isChanged():
					if entry[2] is not None:
						# execute value changed -function
						if entry[2](entry[1]) is not None:
							# Stop exiting, user has to correct the config
							config.EMCMod.movie_finished_clean.addNotifier(self.changedEntry, initial_call=False, immediate_feedback=True)
							return
					# Check parent entries
					for parent in entry[5]:
						try:
							if self.list[i + parent][2] is not None:
								# execute parent value changed -function
								if self.list[i + parent][2](self.list[i + parent][1]) is not None:
									# Stop exiting, user has to correct the config
									config.EMCMod.movie_finished_clean.addNotifier(self.changedEntry, initial_call=False, immediate_feedback=True)
									return
						except:
							continue
					entry[1].save()
		LineSkin.switchCovers()
		configfile.save()
		if self.needsRestartFlag:
			self.session.open(MessageBox, _("Some settings changes require GUI restart to take effect."), MessageBox.TYPE_INFO, 10)
		self.close()

	def cancelConfirm(self, result):
		if not result:
			return

		if isinstance(config.EMCMod.movie_finished_clean.notifiers, dict):
			config.EMCMod.movie_finished_clean.notifiers = {}
		elif isinstance(config.EMCMod.movie_finished_clean.notifiers, list):
			config.EMCMod.movie_finished_clean.notifiers = []

		# Also the ones that are hidden at the moment, a preset may have changed them
		for i, conf in self.shownConfig():
			if conf[0] != self.section:
				conf[1].cancel()
		self.close()

	def launchListSet(self, element):
		if element is not None:
			self.needsRestart()

	def needsRestart(self, dummy=None):
		self.needsRestartFlag = True

	def openLocationBox(self, element):
		try:
			if element:
				path = os.path.normpath(element.value)
				self.session.openWithCallback(
					self.dirSelected,
					LocationBox,
						windowTitle=_("Select Location"),
						text=_("Choose directory"),
						currDir=str(path) + "/",
						bookmarks=config.movielist.videodirs,
						autoAdd=False,
						editDir=True,
						inhibitDirs=["/bin", "/boot", "/dev", "/etc", "/lib", "/proc", "/sbin", "/sys", "/var"],
						minFree=100)
		except:
			pass

	def showRestart(self):
		emcTasker.ShowAutoRestartInfo()

	def showInfo(self, dummy=None):
		self.session.open(MessageBox, EMCAbout + EMCLegal, MessageBox.TYPE_INFO)

	def validatePath(self, element):
		element.value = os.path.normpath(element.value)
		if not os.path.exists(element.value):
			self.session.open(MessageBox, _(f"Given path {str(element.value)} does not exist. Please change."), MessageBox.TYPE_ERROR)
			return False

	def trashCleanupSetup(self, dummy=None):
		if not os.path.exists(config.EMCMod.movie_trashcan_path.value):
			try:
				os.makedirs(config.EMCMod.movie_trashcan_path.value)
			except Exception as e:
				self.session.open(MessageBox, _("Trashcan create failed. Check mounts and permissions."), MessageBox.TYPE_ERROR)
				emcDebugOut("[EMCMS] trashcanCreate exception:\n" + str(e))
		cleanupSetup()
