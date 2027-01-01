"""Short UI transitions and user-controlled, nonblocking lessons."""
from math import ceil, sin
from time import monotonic
from PySide6.QtCore import Qt, QEvent, QObject, QTimer, QVariantAnimation, QEasingCurve, QPropertyAnimation
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QWidget, QPushButton, QLabel, QHBoxLayout,
                               QProgressBar, QGraphicsOpacityEffect)
from .dropdown import OutlineCombo


def tween(parent, tick, duration=200):
    a=QVariantAnimation(parent)
    a.setDuration(duration)
    a.setStartValue(0.0)
    a.setEndValue(1.0)
    a.setEasingCurve(QEasingCurve.OutCubic)
    a.valueChanged.connect(tick)
    return a


class Button(QPushButton):
    def __init__(self,text):
        super().__init__(text)
        self.wash=tween(self,lambda _:self.update(),170)
        self.pressed.connect(self.flash)

    def flash(self):
        self.wash.stop()
        self.wash.start()

    def enterEvent(self,event):
        super().enterEvent(event)
        if self.isEnabled():
            self.flash()

    def paintEvent(self,event):
        super().paintEvent(event)
        if self.isDown() or self.wash.state()==QVariantAnimation.Running:
            p=QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            alpha=54 if self.isDown() else round(32*(1-self.wash.currentValue()))
            p.setBrush(QColor(10,80,168,alpha))
            p.drawRoundedRect(self.rect(),5,5)
            p.end()


class Navigation:
    def __init__(self,stack,side):
        self.marker=QLabel(side)
        self.marker.setStyleSheet('background:#dbebff;border-radius:5px')
        self.marker.lower()
        self.slide=QPropertyAnimation(self.marker,b'geometry',side)
        self.slide.setDuration(205)
        self.slide.setEasingCurve(QEasingCurve.OutCubic)
        self.stack=stack
        self.veil=QLabel(stack)
        self.veil.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.veil.hide()
        self.fade=tween(self.veil,self.tint,185)
        self.fade.finished.connect(self.veil.hide)

    def tint(self,t):
        self.veil.setStyleSheet(f'background:rgba(255,255,255,{round(170*(1-t))})')

    def select(self,button,animate):
        self.slide.stop()
        self.fade.stop()
        self.veil.hide()
        if not animate:
            self.marker.setGeometry(button.geometry())
            return
        self.slide.setStartValue(self.marker.geometry())
        self.slide.setEndValue(button.geometry())
        self.slide.start()
        self.veil.setGeometry(self.stack.rect())
        self.tint(0)
        self.veil.show()
        self.veil.raise_()
        self.fade.start()


class Lesson(QWidget):
    """One timer per lesson. The final view is restored on exit or interruption."""
    def __init__(self,title,prepare):
        super().__init__()
        self.prepare=prepare
        self.title=title
        self.frames=None
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.advance)
        layout=QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.play=Button(title)
        self.play.setMinimumWidth(self.play.sizeHint().width())
        self.play.clicked.connect(self.toggle)
        self.speed=OutlineCombo()
        self.speed.addItems(['0.5×','1×','2×','4×'])
        self.speed.setCurrentIndex(1)
        self.speed.currentIndexChanged.connect(self.interval)
        self.skip=Button('跳过')
        self.skip.clicked.connect(lambda:self.finish())
        self.skip.setEnabled(False)
        self.note=QLabel()
        self.note.setStyleSheet('color:#075bbb;font-weight:600')
        for w in (self.play,self.speed,self.skip,self.note):
            layout.addWidget(w)
        layout.addStretch()
        self.setEnabled(False)

    def interval(self):
        if self.frames:
            normal_ms=self.delay*1.5
            speed=(0.5,1,2,4)[self.speed.currentIndex()]
            self.timer.setInterval(round(normal_ms/speed))

    def toggle(self):
        if self.timer.isActive():
            self.timer.stop()
            self.play.setText('继续')
            return
        if not self.frames:
            self.frames,self.restore=self.prepare()
            self.pos=0
            self.skip.setEnabled(True)
            self.advance()
        self.play.setText('暂停')
        self.timer.start()

    def advance(self):
        if self.pos==len(self.frames):
            self.finish()
            return
        self.delay,caption,render=self.frames[self.pos]
        self.pos+=1
        self.note.setText(caption)
        render()
        self.interval()

    def finish(self,restore=True):
        if self.frames:
            self.timer.stop()
            self.frames=None
            self.note.clear()
            self.play.setText(self.title)
            self.skip.setEnabled(False)
            if restore:
                self.restore()
            self.restore=None

    def reset(self):
        self.finish()
        self.setEnabled(False)


class LiveStatus(QWidget):
    def __init__(self):
        super().__init__()
        layout=QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(8)
        self.dot=QLabel('●')
        self.remaining=QLabel()
        self.bar=QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedSize(140,6)
        self.bar.setRange(0,1000)
        self.bar.setStyleSheet('QProgressBar{background:#dbeafe;border:0;border-radius:3px}'
                              'QProgressBar::chunk{background:#1174df;border-radius:3px}')
        for w in (self.dot,self.remaining,self.bar):
            layout.addWidget(w)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.hide()

    def begin(self,seconds):
        self.seconds=seconds
        self.start=monotonic()
        self.show()
        self.tick()
        self.timer.start(80)

    def tick(self):
        elapsed=monotonic()-self.start
        alpha=round(175+75*sin(elapsed*4))
        self.dot.setStyleSheet(f'color:rgba(0,152,110,{alpha})')
        left=max(0,ceil(self.seconds-elapsed))
        self.remaining.setText(f'剩余 {left} 秒' if left else '正在收尾')
        self.bar.setValue(min(1000,int(elapsed*1000/self.seconds)))

    def stop(self):
        self.timer.stop()
        self.hide()


def reveal(widget):
    effect=QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    effect.setOpacity(0.25)
    anim=tween(effect,lambda t:effect.setOpacity(.25+.75*t),240)
    anim.finished.connect(effect.deleteLater)
    anim.start()


class Feedback(QObject):
    def __init__(self,window):
        super().__init__(window)
        self.window=window
        self.edge=QLabel(window)
        self.edge.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.edge.hide()
        self.focus=tween(self,self.border,220)
        self.focus.finished.connect(self.edge.hide)
        self.popup=window.finder.popup()
        self.popup.installEventFilter(self)
        self.drop=QPropertyAnimation(self.popup,b'windowOpacity',self)
        self.drop.setStartValue(.55)
        self.drop.setEndValue(1.0)
        self.drop.setDuration(160)
        self.toast=QLabel(window)
        self.toast.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.toast.setStyleSheet('background:#103e68;color:white;border-radius:6px;padding:8px 16px')
        self.toast.hide()
        self.enter=tween(self,self.position,220)
        self.timeout=QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.toast.hide)

    def eventFilter(self,obj,event):
        if obj==self.popup:
            if event.type()==QEvent.Show and self.window.isVisible():
                self.drop.stop()
                self.drop.start()
        elif event.type()==QEvent.FocusIn and obj.isVisible():
            self.focus.stop()
            self.edge.setParent(obj)
            self.edge.setGeometry(obj.rect())
            self.border(0)
            self.edge.show()
            self.edge.raise_()
            self.focus.start()
        elif event.type()==QEvent.FocusOut and self.edge.parentWidget()==obj:
            self.edge.hide()
        return False

    def border(self,t):
        self.edge.setStyleSheet(f'background:transparent;border:2px solid rgba(60,156,255,{round(165*(1-t))});border-radius:5px')

    def position(self,t):
        self.toast.move(self.window.width()-self.toast.width()-20,60-round((1-t)*16))

    def notify(self,message):
        if not self.window.isVisible():
            return
        self.enter.stop()
        self.toast.setText(message)
        self.toast.adjustSize()
        self.position(0)
        self.toast.show()
        self.toast.raise_()
        self.enter.start()
        self.timeout.start(1450)
