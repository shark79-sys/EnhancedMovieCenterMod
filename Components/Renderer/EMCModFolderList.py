# EMCModFolderList
# Copyright (C) 2027 shark79. GPL-3.0-or-later, see LICENSE.
#
# What is in a folder, with the same icons and colours as in the movie list. It only shows and moves by
# itself when it is long, the keys belong to the movie list.

from enigma import eLabel, ePixmap, ePoint, eSize, eTimer, eWidget, getDesktop
from skin import applyAllAttributes

from Components.Renderer.Renderer import Renderer
from Tools.LoadPixmap import LoadPixmap

WAIT = 5000		# ms at the beginning and at the end of the list
NO_SCALE = ((1, 1), (1, 1))


class EMCModFolderList(Renderer):
	GUI_WIDGET = eWidget

	def __init__(self):
		Renderer.__init__(self)
		self.rows = []
		self.pool = []		# (icon, title, line below) for each row that fits into the box, and one more
		self.line = self.view = self.inner = None
		self.first = self.offset = self.rest = 0
		self.active = True
		self.timer = eTimer()
		self.timer.callback.append(self.move_on)
		# One pixel per step, equally fast in all resolutions
		self.interval = max(20, 60 * 1080 // max(1, getDesktop(0).size().height()))

	def postWidgetCreate(self, instance):
		self.line = eLabel(instance)
		self.view = eWidget(instance)
		self.inner = eWidget(self.view)

	def preWidgetRemove(self, instance):
		self.timer.stop()
		self.pool = []
		self.line = self.view = self.inner = None

	def applySkin(self, desktop, parent):
		from Plugins.Extensions.EMCMod import LineSkin
		self.look, self.desktop = LineSkin, desktop
		LineSkin.useTheme(True)
		applyAllAttributes(self.instance, desktop, self.skinAttributes, getattr(parent, "scale", NO_SCALE))
		for widget in (self.instance, self.view, self.inner):
			widget.setTransparent(1)
		applyAllAttributes(self.line, desktop, [("position", "0,0"), ("size", f"{self.instance.size().width()},1"), ("backgroundColor", LineSkin.LINE)], NO_SCALE)
		self.height = LineSkin.S(52)
		self.colors = LineSkin.movieColors()
		self.icons = {kind: LoadPixmap(LineSkin.imagePath(name + ".png"), cached=True) for kind, name in LineSkin.ROW_ICONS.items()}
		self.fit()
		self.restart()
		return True

	def fit(self):
		"""As many rows as the box needs."""
		S, top = self.look.S, self.look.S(8)
		width, height = self.instance.size().width(), self.instance.size().height() - top
		self.view.move(ePoint(0, top))
		self.view.resize(eSize(width, height))
		count = height // self.height + 2
		self.inner.resize(eSize(width, count * self.height))
		textX = S(50)
		while len(self.pool) < count:
			y = len(self.pool) * self.height
			icon, title, below = ePixmap(self.inner), eLabel(self.inner), eLabel(self.inner)
			applyAllAttributes(icon, self.desktop, [("position", f"0,{y + S(5)}"), ("size", f"{S(42)},{S(42)}"), ("alphatest", "blend")], NO_SCALE)
			for label, labelY, labelHeight, font, color in ((title, 3, 26, 18, self.look.TXT), (below, 28, 21, 15, self.look.DATE)):
				applyAllAttributes(label, self.desktop, [("position", f"{textX},{y + S(labelY)}"), ("size", f"{width - textX},{S(labelHeight)}"),
					("font", f"Regular;{S(font)}"), ("foregroundColor", color), ("transparent", "1"), ("halign", "left"), ("valign", "center"), ("wrap", "ellipsis")], NO_SCALE)
			self.pool.append((icon, title, below))

	def connect(self, source):
		Renderer.connect(self, source)
		self.changed((self.CHANGED_DEFAULT,))

	def changed(self, what):
		rows = [] if what[0] == self.CHANGED_CLEAR else getattr(self.source.event, "rows", None) or []
		if rows != self.rows:
			self.rows = rows
			self.restart()

	def setHeight(self, height):
		self.instance.resize(eSize(self.instance.size().width(), height))
		self.fit()
		self.restart()

	def restart(self):
		self.timer.stop()
		if not self.instance or not self.pool:
			return
		self.first = self.offset = 0
		self.rest = len(self.rows) * self.height - self.view.size().height()
		self.inner.move(ePoint(0, 0))
		self.fill()
		if self.rows:
			self.line.show()
		else:
			self.line.hide()
		if self.active and self.rest > 0:
			self.timer.start(WAIT, True)

	def fill(self):
		for index, (icon, title, below) in enumerate(self.pool, self.first):
			if index >= len(self.rows):
				for widget in (icon, title, below):
					widget.hide()
				continue
			kind, name, text = self.rows[index]
			if self.icons[kind]:
				icon.setPixmap(self.icons[kind])
				icon.show()
			title.setForegroundColor(self.colors[kind])
			title.setText(name)
			# Without a second line the title is in the middle
			title.move(ePoint(title.position().x(), (index - self.first) * self.height + self.look.S(3 if text else 13)))
			title.show()
			below.setText(text)
			below.show()

	def move_on(self):
		if not self.pool:
			return
		if self.offset >= self.rest:
			self.offset = 0
		else:
			self.offset += 1
		first = self.offset // self.height
		if first != self.first:
			self.first = first
			self.fill()
		self.inner.move(ePoint(0, first * self.height - self.offset))
		self.timer.start(self.interval if 0 < self.offset < self.rest else WAIT, True)

	def onShow(self):
		Renderer.onShow(self)
		self.active = True
		self.restart()

	def onHide(self):
		Renderer.onHide(self)
		self.active = False
		self.timer.stop()
