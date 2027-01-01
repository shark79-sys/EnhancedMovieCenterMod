from enigma import eLabel, ePoint, eSize, eTimer, eWidget, getDesktop
from skin import applyAllAttributes

from Components.Renderer.Renderer import Renderer

WAIT = 5000		# ms at the beginning and at the end of the text


class EMCModScrollText(Renderer):
	"""A text that moves up slowly when it is longer than its box."""
	GUI_WIDGET = eWidget

	def __init__(self):
		Renderer.__init__(self)
		self.label = None
		self.text = ""
		self.offset = self.rest = 0
		self.active = True
		self.timer = eTimer()
		self.timer.callback.append(self.move_on)
		# One pixel per step, equally fast in all resolutions
		self.interval = max(20, 60 * 1080 // max(1, getDesktop(0).size().height()))

	def postWidgetCreate(self, instance):
		self.label = eLabel(instance)

	def preWidgetRemove(self, instance):
		self.timer.stop()
		self.label = None

	def applySkin(self, desktop, parent):
		box = [(name, value) for name, value in self.skinAttributes if name in ("position", "size", "zPosition")]
		look = [(name, value) for name, value in self.skinAttributes if name not in ("position", "size", "zPosition")]
		scale = getattr(parent, "scale", ((1, 1), (1, 1)))
		applyAllAttributes(self.instance, desktop, box, scale)
		applyAllAttributes(self.label, desktop, look, scale)
		self.instance.setTransparent(1)
		self.restart()
		return True

	def connect(self, source):
		Renderer.connect(self, source)
		self.changed((self.CHANGED_DEFAULT,))

	def changed(self, what):
		text = "" if what[0] == self.CHANGED_CLEAR else (getattr(self.source, "text", "") or "").rstrip()
		if text != self.text:
			self.text = text
			self.restart()

	def setHeight(self, height):
		self.instance.resize(eSize(self.instance.size().width(), height))
		self.restart()

	def restart(self):
		self.timer.stop()
		if not self.instance or not self.label:
			return
		width, height = self.instance.size().width(), self.instance.size().height()
		self.label.move(ePoint(0, 0))
		self.label.resize(eSize(width, 20000))
		self.label.setText(self.text)
		needed = self.label.calculateSize().height() if self.text else 0
		self.label.resize(eSize(width, max(needed, height)))
		self.offset, self.rest = 0, needed - height
		if self.active and self.rest > 0:
			self.timer.start(WAIT, True)

	def move_on(self):
		if not self.label:
			return
		if self.offset >= self.rest:
			self.offset = 0
		else:
			self.offset += 1
		self.label.move(ePoint(0, -self.offset))
		self.timer.start(self.interval if 0 < self.offset < self.rest else WAIT, True)

	def onShow(self):
		Renderer.onShow(self)
		self.active = True
		self.restart()

	def onHide(self):
		Renderer.onHide(self)
		self.active = False
		self.timer.stop()
