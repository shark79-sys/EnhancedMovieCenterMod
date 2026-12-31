# Updates from GitHub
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

# Asks GitHub for the newest release when the movie list opens, at most once a day. Nothing is
# installed without a yes of the user. Downloads run in a thread.

from hashlib import sha256
from os import makedirs
from os.path import join
from re import search, sub
from shlex import quote
from time import time

from twisted.internet import reactor
from twisted.internet.threads import deferToThread

from Components.config import config, configfile
from enigma import eConsoleAppContainer
from Screens.MessageBox import MessageBox

from . import _
from .EMCStartup import EMCVersion
from .LineSkin import PLUGIN_DIR

RELEASE_URL = "https://api.github.com/repos/shark79-sys/EnhancedMovieCenterMod/releases/latest"
DOWNLOAD_URL = "https://github.com/shark79-sys/EnhancedMovieCenterMod/releases/download/"
PACKAGE = "enigma2-plugin-extensions-emcmod_"
FOLDER = "/tmp/emcmod-update"
PAUSE = 20 * 3600		# seconds between two automatic checks


def versionNumber(text):
	"""(5, 1, 0) for "v5.1.0" or "v.5.1.0"."""
	found = search(r"\d+(?:\.\d+)+", text or "")
	return tuple(map(int, found.group().split("."))) if found else ()


def readRelease(data):
	"""The parts of the answer of GitHub that are needed, or None if there is no package for us."""
	version = versionNumber(data.get("tag_name"))
	for asset in data.get("assets") or []:
		name, url = asset.get("name") or "", asset.get("browser_download_url") or ""
		if version and name.startswith(PACKAGE) and name.endswith(".ipk") and url.lower().startswith(DOWNLOAD_URL.lower()):
			return {
				"version": version, "text": ".".join(map(str, version)), "notes": plainNotes(data.get("body")),
				"url": url, "size": asset.get("size") or 0, "digest": asset.get("digest") or ""}
	return None


def plainNotes(text):
	"""The text of the release without the signs for headings and bold letters."""
	lines = [sub(r"^\s*#+\s*", "", line).replace("**", "").replace("`", "").rstrip() for line in (text or "").splitlines()]
	return sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def askGitHub():
	from requests import get  # Importing requests takes seconds on a slow receiver.
	answer = get(RELEASE_URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "EMCMod"}, timeout=(5, 10))
	answer.raise_for_status()
	return readRelease(answer.json())


def download(release):
	"""Saves the package and returns its path. Raises an exception if it is not complete."""
	from requests import get  # Importing requests takes seconds on a slow receiver.
	answer = get(release["url"], headers={"User-Agent": "EMCMod"}, timeout=(5, 60))
	answer.raise_for_status()
	data = answer.content
	if not data.startswith(b"!<arch>\n") or release["size"] and len(data) != release["size"]:
		raise ValueError("incomplete package")
	kind, _sep, digest = release["digest"].partition(":")
	if kind == "sha256" and sha256(data).hexdigest() != digest.lower():
		raise ValueError("wrong checksum")
	makedirs(FOLDER, mode=0o700, exist_ok=True)
	path = join(FOLDER, f"{PACKAGE}{release['text']}_all.ipk")
	with open(path, "wb") as output:
		output.write(data)
	return path


def installedVersion():
	"""The version of the files on the disk, which is newer than the running one after an update."""
	try:
		with open(PLUGIN_DIR + "EMCStartup.py", encoding="utf-8") as source:
			return versionNumber(search(r'EMCVersion = "([^"]+)"', source.read()).group(1))
	except (OSError, AttributeError):
		return ()


class EMCUpdate:
	def __init__(self):
		self.release = None		# the newest release, as far as it is known
		self.asked = False		# whether the user has already seen the message for it
		self.busy = False
		self.wait = None
		self.next = None

	def newVersion(self):
		"""The number of the newer version, or an empty text."""
		return self.release["text"] if self.release and self.release["version"] > versionNumber(EMCVersion) else ""

	def restartNeeded(self):
		return installedVersion() > versionNumber(EMCVersion)

	# --- when the movie list opens

	def listOpened(self, screen):
		if not config.EMCMod.update_check.value or self.busy or self.restartNeeded():
			return
		if self.newVersion() and not self.asked:
			self.ask(screen)
		elif abs(time() - config.EMCMod.update_last.value) > PAUSE:
			self.check(lambda: self.newVersion() and self.ask(screen), lambda: None)

	def check(self, done, failed):
		def answered(release):
			self.busy = False
			self.release = release
			self.asked = False
			config.EMCMod.update_last.value = int(time())
			config.EMCMod.update_last.save()
			configfile.save()
			done()

		def notAnswered(failure):
			self.busy = False
			print(f"[EMC] Update: {failure.getErrorMessage()}")
			failed()

		if not self.busy:
			self.busy = True
			deferToThread(askGitHub).addCallbacks(answered, notAnswered).addErrback(lambda failure: print(f"[EMC] Update: {failure.getErrorMessage()}"))

	def ask(self, screen):
		session = screen.session
		# Not while something is played, or when another window is open. The next opening asks then.
		if session.current_dialog is not screen or getattr(screen, "playerInstance", None) is not None:
			return
		self.asked = True
		self.offer(session)

	def offer(self, session):
		notes = [line for line in self.release["notes"].splitlines() if line.strip()]
		text = _("New version available: %s") % self.release["text"] + "\n" + _("Installed version: %s") % EMCVersion
		if notes:
			text += "\n\n" + "\n".join(line if len(line) < 100 else line[:97] + "..." for line in notes[:6])
		session.openWithCallback(lambda answer=None: answer and self.install(session), MessageBox, text, MessageBox.TYPE_YESNO,
			list=[(_("Install now"), True), (_("Later"), False)])

	# --- installing

	def install(self, session):
		if self.busy:
			return
		self.busy = True
		self.next = None
		self.wait = session.openWithCallback(lambda *answer: self.next and self.next(), MessageBox, _("The update is being downloaded and installed. Please wait..."),
			MessageBox.TYPE_INFO, enable_input=False)
		job = deferToThread(download, self.release)
		job.addCallbacks(lambda path: self.runInstaller(session, path), lambda failure: self.finished(session, failure.getErrorMessage()))
		job.addErrback(lambda failure: self.finished(session, failure.getErrorMessage()))

	def runInstaller(self, session, path):
		self.output = b""
		self.container = eConsoleAppContainer()
		self.container.dataAvail.append(self.collect)
		self.container.appClosed.append(lambda result: self.installed(session, result))
		if self.container.execute(f"opkg install {quote(path)}"):
			self.installed(session, -1)

	def collect(self, data):
		self.output += data if isinstance(data, bytes) else str(data).encode()

	def installed(self, session, result):
		print(f"[EMC] Update: opkg {result}: {self.output.decode(errors='replace')[-1000:]}")
		self.finished(session, "" if installedVersion() == self.release["version"] else f"opkg {result}")

	def finished(self, session, error):
		"""Closes the message and shows the result when it is gone."""
		if not self.busy:
			return
		self.busy = False
		if error:
			print(f"[EMC] Update: {error}")
			self.next = lambda: session.open(MessageBox, _("The update could not be installed. Nothing was changed."), MessageBox.TYPE_ERROR)
		else:
			self.next = lambda: self.offerRestart(session)
		self.closeMessage(session)

	def closeMessage(self, session):
		# Only the window in front can be closed. Something else may have opened over it, like a question of a timer.
		if session.current_dialog is self.wait:
			self.wait.close()
		else:
			reactor.callLater(1, self.closeMessage, session)

	def offerRestart(self, session):
		session.openWithCallback(lambda answer=None: answer and self.restart(session), MessageBox,
			_("Version %s is installed.") % ".".join(map(str, installedVersion())) + "\n" + _("The GUI must be restarted."), MessageBox.TYPE_YESNO,
			list=[(_("Restart now"), True), (_("Later"), False)])

	def restart(self, session):
		# Asks again if a recording is running
		from Screens.Standby import TryQuitMainloop
		session.open(TryQuitMainloop, 3)


emcUpdate = EMCUpdate()
