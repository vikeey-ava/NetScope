from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtWidgets import (QWidget,QFrame,QVBoxLayout,QHBoxLayout,QPushButton,
                               QLabel,QTableWidget,QHeaderView,QTableWidgetItem)
from PySide6.QtGui import QPainter,QColor,QPen,QPainterPath

from PySide6.QtGui import QPixmap,QIcon
from PySide6.QtCore import QSize

CSS="""
* {font: 10.5pt "Microsoft YaHei UI";color:#202b39}
QMainWindow,QScrollArea,QWidget#page,QDialog {background:white;border:0}
QFrame#top {background:#0969da}
QLabel#logo {font:bold 15pt "Segoe UI";color:white}
QLabel#brand {color:#58687b;font-size:9pt}
QFrame#side {background:#f5f7fa;border-right:1px solid #dfe4eb}
QLabel#title {font-size:19pt;font-weight:700;color:#142033}
QLabel#muted {color:#586678;font-size:10pt}
QLabel#metric {font-size:14pt;font-weight:600;color:#183454}
QLabel#heading {font-size:12pt;font-weight:600}
QFrame#card {background:white;border:1px solid #dce2ea;border-radius:7px}
QLabel {background:transparent}
QPushButton {border:1px solid #c4cdd9;background:white;border-radius:5px;padding:7px 13px;color:#1c354e}
QPushButton:hover {background:#edf6ff;border-color:#1872d8;color:#0558b3}
QPushButton:disabled {color:#8998ac;background:#f1f4f7;border-color:#e5e9ef}
QPushButton#primary {background:#0666d5;color:white;border:none;padding:8px 16px;font-weight:600}
QPushButton#primary:hover {background:#0453b2}
QPushButton#primary:disabled {background:#b4c5dc}
QPushButton#nav {background:transparent;border:0;text-align:left;color:#303e50;padding:10px 12px;font-size:10.5pt}
QPushButton#nav:checked {color:#075bbb;background:#dbebff;font-weight:bold}
QPushButton#nav:hover:!checked {background:#e9edf3}
QPushButton#topAction {color:white;background:transparent;border:0;padding:7px 9px}
QPushButton#topAction:hover {background:#0756b7}
QPushButton#link {border:none;color:#0964c8;background:transparent;font-weight:bold;text-align:left;padding:6px}
QPushButton#link:hover {background:#eaf4ff}
QLineEdit,QPlainTextEdit,QTextBrowser,QComboBox,QSpinBox,QTableWidget {
background:white;border:1px solid #c9d2de;border-radius:5px;padding:7px;selection-background-color:#156bd6;selection-color:white}
QLineEdit#search {background:#0755b6;color:white;border:1px solid #549aef;padding:6px 12px;border-radius:6px;placeholder-text-color:#dcecff}
QLineEdit#search:focus {border-color:white}
QLineEdit:focus,QPlainTextEdit:focus {border:1px solid #2672ef}
QPlainTextEdit,QTextBrowser {font-family:Consolas,"Microsoft YaHei UI";font-size:11pt}
QTableView {padding:0;alternate-background-color:#f7f9fc;background:white;gridline-color:#e2e8ef;border:1px solid #dce2ea;selection-background-color:#dcecff;selection-color:#114983}
QTabWidget::pane {border:0;background:white}
QTabBar::tab {padding:10px 17px;border-bottom:2px solid #e0e5ec;color:#4e6075}
QTabBar::tab:selected {color:#075ecb;background:white;border-bottom:2px solid #0969da;font-weight:bold}
QHeaderView::section {background:#f5f7fa;color:#344355;padding:7px;border:0;border-bottom:1px solid #dde3ea;font-weight:bold}
QStatusBar {background:#f5f7fa;border-top:1px solid #dbe1e9;color:#526377;font-size:9pt}
QStatusBar::item {border:0}
QListView {background:white;selection-background-color:#dcecff;selection-color:#104782}
QListView::item {padding:7px}
"""

def glyph(name,color='#455a72'):
    """在高分屏上绘制统一的导航图标。"""
    pix=QPixmap(48,48)
    pix.fill(Qt.transparent)
    q=QPainter(pix)
    q.scale(2,2)
    q.setRenderHint(QPainter.Antialiasing)
    q.setPen(QPen(QColor(color),1.8,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    def line(*pairs):
        for a,b in zip(pairs,pairs[1:]):
            q.drawLine(*a,*b)
    def rect(x,y,w,h):
        q.drawRoundedRect(QRectF(x,y,w,h),1,1)
    if name==0:
        for x in [3,14]:
            for y in [3,14]: rect(x,y,7,7)
    elif name==1:
        line((12,2),(20,5),(20,12),(18,17),(12,22),(6,17),(4,12),(4,5),(12,2))
        line((8,11),(11,14),(16,9))
    elif name==2:
        line((3,7),(12,2),(21,7),(21,17),(12,22),(3,17),(3,7),(12,12),(21,7))
        line((12,12),(12,22))
    elif name==3:
        q.drawEllipse(QRectF(3,3,14,14))
        line((15,15),(21,21))
        line((7,8),(13,8))
        line((7,12),(11,12))
    elif name==4:
        line((2,12),(6,12),(9,4),(14,20),(17,12),(22,12))
    elif name==5:
        rect(9,2,6,5)
        rect(2,16,6,5)
        rect(16,16,6,5)
        line((12,7),(12,11))
        line((5,16),(5,11),(19,11),(19,16))
    elif name==6:
        q.drawEllipse(QRectF(3,3,18,18))
        line((10,8),(16,12),(10,16),(10,8))
    elif name==7:
        q.drawArc(QRectF(3,3,18,18),-150*16,305*16)
        line((2,4),(3,10),(8,8))
        line((12,7),(12,12),(16,14))
    elif name==8:
        line((3,20),(3,4),(21,20),(21,4))
        q.setBrush(QColor(color))
        for x,y in [(3,20),(3,4),(21,20),(21,4)]: q.drawEllipse(QPointF(x,y),2,2)
    elif name==9:
        q.drawEllipse(QRectF(3,3,14,14))
        line((15,15),(21,21))
    q.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)

def label(text,style=''):
    w=QLabel(text)
    w.setObjectName(style)
    w.setWordWrap(style in ('muted','brand'))
    w.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return w


def btn(text,fn,style=''):
    w=QPushButton(text)
    w.setObjectName(style)
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(lambda:fn())
    return w


def box(parent,style='card',horizontal=False):
    w=QFrame()
    w.setObjectName(style)
    layout=QHBoxLayout(w) if horizontal else QVBoxLayout(w)
    layout.setContentsMargins(18,16,18,16)
    layout.setSpacing(12)
    parent.addWidget(w)
    return layout


def row(parent,*items):
    r=QHBoxLayout()
    r.setSpacing(10)
    parent.addLayout(r)
    for x in items:
        if x is None:
            r.addStretch()
        else:
            r.addWidget(label(x,'muted') if isinstance(x,str) else x)
    return r


def table(names,height):
    w=QTableWidget(0,len(names))
    w.setHorizontalHeaderLabels(names)
    w.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    w.verticalHeader().hide()
    w.setEditTriggers(QTableWidget.NoEditTriggers)
    w.setSelectionBehavior(QTableWidget.SelectRows)
    w.setSelectionMode(QTableWidget.SingleSelection)
    w.setAlternatingRowColors(True)
    w.setShowGrid(False)
    w.setMinimumHeight(height)
    return w


def fill(w,rows):
    w.setRowCount(len(rows))
    for i,items in enumerate(rows):
        for j,x in enumerate(items):
            w.setItem(i,j,QTableWidgetItem(str(x)))


class Chart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(155)
        self.line=[]
        self.pie=[]

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor('#627a98'))
        w=self.width()-290
        if not self.line:
            p.drawText(self.rect(),Qt.AlignCenter,'等待 IPv4 数据  ·  可选择网卡或打开 PCAP 文件')
            p.end()
            return
        high=max(1,max(self.line))
        for y in (32,78,124):
            p.drawLine(8,y,w,y)
        p.drawText(8,19,f'每秒字节数   ·   峰值 {high:,} B/s')
        p.drawText(8,149,f'最近 {len(self.line)} 秒')
        path=QPainterPath()
        for i,n in enumerate(self.line):
            x=8+i*(w-8)/max(1,len(self.line)-1)
            y=124-n*90/high
            (path.moveTo if not i else path.lineTo)(x,y)
        p.setPen(QPen(QColor('#1476dc'),2.5))
        p.drawPath(path)
        p.drawEllipse(QPointF(x,y),3,3)
        count=sum(n for _,n in self.pie)
        angle=0
        for i,(name,n) in enumerate(self.pie):
            col=QColor(['#2563db','#08a593','#eda239','#9156d2','#7a94b5'][i])
            p.setBrush(col)
            p.setPen(Qt.NoPen)
            span=round(5760*n/count)
            p.drawPie(QRectF(w+25,26,100,100),angle,span)
            angle+=span
            p.drawRect(w+141,19+i*25,9,9)
            p.setPen(QColor('#385170'))
            p.drawText(w+157,29+i*25,f'{name}   {n/count:.1%}')
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('white'))
        p.drawEllipse(QPointF(w+75,76),32,32)
        p.end()
