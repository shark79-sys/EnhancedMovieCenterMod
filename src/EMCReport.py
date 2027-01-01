# A report for the forum, to find errors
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

# One text file with everything that is needed to find an error. Names of movies, addresses, keys
# and own paths are left out.

from glob import glob
from os import access, W_OK
from os.path import getmtime, ismount, join
from re import IGNORECASE, sub
from sys import version as pythonVersion
from time import localtime, strftime, time

from Components.config import config, ConfigSubsection, ConfigText
from enigma import getDesktop

from .CommonSupport import extMedia
from .EMCLibrary import library
from .EMCStartup import EMCVersion

NAME = "emcmod-report.txt"
CRASH_LOGS = ("/home/root/logs/*crash*.log", "/media/hdd/*crash*.log", "/media/hdd/logs/*crash*.log", "/home/root/*crash*.log", "/tmp/*crash*.log")
CRASH_DAYS = 14
SECRET = ("tmdb_key", "password", "pin", "user", "ip")
MEDIA = "|".join(sorted(ext[1:] for ext in extMedia if ext))


def reportPath():
	folder = "/media/hdd" if ismount("/media/hdd") and access("/media/hdd", W_OK) else "/tmp"
	return join(folder, NAME)


def clean(text):
	"""Takes out what others need not know."""
	text = sub(r"(?i)\b(\w+)://[^\s'\"<>]*", r"\1://...", text)
	text = sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<mail>", text)
	text = sub(r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b", "<mac>", text)
	text = sub(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "<ip>", text)
	# Files on the disks: everything up to the end of the quotation, or of the line
	text = sub(r"/(?:media|hdd|mnt|autofs|net)/[^'\"\n]*", "<path>", text)
	text = sub(rf"[^/'\"\n]+\.(?:{MEDIA})\b", "<movie>", text, flags=IGNORECASE)
	return text


def firstLine(*names):
	for name in names:
		try:
			with open(name, encoding="utf-8", errors="replace") as source:
				line = source.readline().strip()
				if line:
					return line
		except OSError:
			pass
	return "?"


def systemInfo():
	info = {}
	try:
		from Components.SystemInfo import BoxInfo
		for name in ("displaymodel", "model", "machinebuild", "displaydistro", "distro", "imageversion", "imgversion", "imagebuild", "imgrevision", "oe"):
			value = BoxInfo.getItem(name)
			if value:
				info[name] = value
	except Exception:  # not every image has it
		pass
	info.setdefault("model", firstLine("/proc/stb/info/vumodel", "/proc/stb/info/boxtype", "/proc/stb/info/model"))
	info.setdefault("distro", firstLine("/etc/issue"))
	info["python"] = pythonVersion.split()[0]
	for number, name in ((0, "screen"), (1, "front display")):
		try:
			size = getDesktop(number).size()
			info[name] = f"{size.width()}x{size.height()}"
		except Exception:
			pass
	info["skin"] = config.skin.primary_skin.value
	info["language"] = config.osd.language.value
	return info


def settings(section, prefix=""):
	"""The settings that are not at their default."""
	for name, element in sorted(section.dict().items()):
		if isinstance(element, ConfigSubsection):
			yield from settings(element, prefix + name + ".")
			continue
		try:
			value, default = element.value, element.default
		except AttributeError:
			continue
		if value == default:
			continue
		if name in SECRET or any(word in name.lower().split("_") for word in SECRET):
			value = "<set>"
		elif isinstance(element, ConfigText):
			value = "<own text>"
		yield f"{prefix}{name} = {value}"


def lastCrash():
	"""The last error of Enigma2, only the part that tells where it happened."""
	logs = [log for pattern in CRASH_LOGS for log in glob(pattern)]
	limit = time() - CRASH_DAYS * 86400
	logs = [(getmtime(log), log) for log in logs]
	logs = [log for log in logs if log[0] > limit]
	if not logs:
		return ["none in the last %d days" % CRASH_DAYS]
	when, name = max(logs)
	with open(name, encoding="utf-8", errors="replace") as source:
		lines = source.read().splitlines()
	starts = [number for number, line in enumerate(lines) if "Traceback (most recent call last)" in line]
	result = [strftime("%Y-%m-%d %H:%M", localtime(when))]
	if not starts:
		return result + ["no Python error in the log"]
	for line in lines[starts[-1]:starts[-1] + 60]:
		result.append(line)
		# The lines of a traceback are indented, the first one that is not tells the error
		if len(result) > 3 and sub(r"^[<\[\s\d:.>\]-]*", "", line) and "Error" in line.split(":")[0]:
			break
	return result


def createReport():
	"""Writes the report and returns its path."""
	lines = ["EMC Mod Standalone " + EMCVersion, strftime("%Y-%m-%d %H:%M"), "", "SYSTEM"]
	lines += [f"{name}: {value}" for name, value in systemInfo().items()]
	lines += ["", "SETTINGS THAT WERE CHANGED"]
	lines += list(settings(config.EMCMod)) or ["none"]
	lines += ["", "SEARCH AND CONTINUE WATCHING"] + list(library.report())
	lines += ["", "LAST CRASH"]
	try:
		lines += lastCrash()
	except OSError as err:
		lines.append(str(err))
	path = reportPath()
	with open(path, "w", encoding="utf-8") as output:
		output.write(clean("\n".join(map(str, lines))) + "\n")
	return path


def lastReport():
	"""The text of the last report, or an empty text."""
	try:
		with open(reportPath(), encoding="utf-8") as source:
			return source.read()
	except OSError:
		return ""
