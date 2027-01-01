from datetime import datetime
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtWidgets import (QAbstractButton,QSizePolicy,QProxyStyle,QStyledItemDelegate,QStyle,QSpinBox,QStyleOptionSpinBox,QWidget,QFrame,QVBoxLayout,QHBoxLayout,QPushButton,
                               QLabel,QTableWidget,QHeaderView,QTableWidgetItem)
from PySide6.QtGui import QPainter,QColor,QPen,QPainterPath,QLinearGradient

from PySide6.QtGui import QPixmap,QIcon
from PySide6.QtCore import QSize
from .ring import draw_ring
from .motion import Button, tween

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
QPushButton#nav:checked {color:#075bbb;background:transparent;font-weight:bold}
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
    elif name==10:
        for y in (4,13):
            rect(3,y,18,7)
            line((6,y+3),(8,y+3))
    elif name==11:
        q.drawEllipse(QRectF(3,3,18,18))
        line((12,6),(12,12),(16,14))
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
    w=Button(text)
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


class HomeCard(QAbstractButton):
    def __init__(self,title,icon,desc=None):
        super().__init__()
        self.setAccessibleName(title)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.shortcut_card=desc is not None
        self.mark=glyph(icon,'#076bc4' if desc else '#3882c4')
        self.setMinimumHeight(102 if desc else 136)
        self.setMaximumHeight(136 if desc else 232)
        layout=QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(*((64,10,27,10) if desc else (6,8,6,8)))
        layout.addStretch()
        if not desc:
            layout.addSpacing(51)
        heading=label(title,'heading')
        heading.setStyleSheet('font-size:16px;font-weight:600;color:#13253e')
        self.value=label(desc or '—','muted')
        self.value.setStyleSheet('font-size:13px;color:#637389' if desc else
                                'font-size:16px;font-weight:600;color:#0667c9')
        self.value.setWordWrap(bool(desc))
        for part in (heading,self.value):
            part.setAttribute(Qt.WA_TransparentForMouseEvents)
            part.setAlignment(Qt.AlignVCenter|Qt.AlignLeft if desc else Qt.AlignCenter)
            layout.addWidget(part)
        layout.addStretch()
        self.heading=heading

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        box=QRectF(self.rect()).adjusted(1,1,-1,-4)
        active=self.underMouse() or self.hasFocus()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(34,68,112,12))
        p.drawRoundedRect(box.translated(0,3),10,10)
        p.setPen(QPen(QColor('#88bbf4' if active else '#e8eef6'),1))
        p.setBrush(QColor('#eef6ff' if self.isDown() else '#ffffff'))
        p.drawRoundedRect(box,10,10)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#eaf3ff'))
        if self.shortcut_card:
            cy=int(box.center().y())
            h=min(72,self.height()-30)
            p.drawRoundedRect(12,cy-h//2,42,h,7,7)
            if active:
                p.setBrush(QColor('#0875d7'))
                p.drawRoundedRect(12,cy-h//2,4,h,2,2)
            self.mark.paint(p,20,cy-13,26,26)
            p.setPen(QPen(QColor('#1466af'),1.8,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            x=self.width()-19
            p.drawLine(x,cy-6,x+6,cy)
            p.drawLine(x+6,cy,x,cy+6)
        else:
            x=self.width()//2
            y=self.heading.y()-34
            p.drawRoundedRect(x-23,y-21,46,42,13,13)
            self.mark.paint(p,x-15,y-15,30,30)
        p.end()


class OutlineSpin(QSpinBox):
    """Paint only the frame and arrows. Qt handles editing and stepping."""
    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WA_Hover)
        self.setStyleSheet("""
            QSpinBox {border:1px solid transparent;border-radius:6px;padding:7px 8px;
                      min-height:18px;background:transparent;color:#162c46}
            QSpinBox::up-button,QSpinBox::down-button {
                subcontrol-origin:border;width:26px;border:none;background:transparent}
            QSpinBox::up-button {subcontrol-position:top right}
            QSpinBox::down-button {subcontrol-position:bottom right}
            QSpinBox QLineEdit {border:none;background:transparent;padding:0}
        """)

    def minimumSizeHint(self):
        size=super().minimumSizeHint()
        width=max(self.fontMetrics().horizontalAdvance(str(v)) for v in (self.minimum(),self.maximum()))
        size.setWidth(max(size.width(),width+54))
        return size

    def sizeHint(self):
        return super().sizeHint().expandedTo(self.minimumSizeHint())

    def paintEvent(self,event):
        opt=QStyleOptionSpinBox()
        self.initStyleOption(opt)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        edge='#cbd5e1'
        if self.hasFocus():
            edge='#0969da'
        elif self.underMouse() and self.isEnabled():
            edge='#89b5ef'
        p.setPen(QPen(QColor(edge),1))
        p.setBrush(QColor('#ffffff' if self.isEnabled() else '#f5f7fa'))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),6,6)
        for part,flag,direction in ((QStyle.SC_SpinBoxUp,QSpinBox.StepEnabledFlag.StepUpEnabled,1),
                                    (QStyle.SC_SpinBoxDown,QSpinBox.StepEnabledFlag.StepDownEnabled,-1)):
            rect=QRectF(self.style().subControlRect(QStyle.CC_SpinBox,opt,part,self))
            enabled=self.isEnabled() and bool(opt.stepEnabled & flag)
            hot=enabled and bool(opt.activeSubControls & part)
            pressed=hot and bool(opt.state & QStyle.State_Sunken)
            p.save()
            p.translate(rect.center())
            if hot:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor('#c5dfff' if pressed else '#e4f0ff'))
                p.drawRoundedRect(QRectF(-10,-6.5,20,13),4,4)
            color='#0969da' if hot else ('#485b72' if enabled else '#bdc8d6')
            p.setPen(QPen(QColor(color),1.7,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            if pressed:
                p.scale(.85,.85)
            path=QPainterPath(QPointF(-4,2*direction))
            path.lineTo(0,-2*direction)
            path.lineTo(4,2*direction)
            p.drawPath(path)
            p.restore()
        p.end()


class NetScopeStyle(QProxyStyle):
    """Keep Fusion hit testing, keyboard controls and scrolling geometry."""
    def drawComplexControl(self,control,option,painter,widget=None):
        if control!=QStyle.CC_ScrollBar:
            return super().drawComplexControl(control,option,painter,widget)
        vertical=option.orientation==Qt.Vertical
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(option.rect,QColor('#fbfbfb'))
        for part in (QStyle.SC_ScrollBarSlider,QStyle.SC_ScrollBarSubLine,QStyle.SC_ScrollBarAddLine):
            if not option.subControls & part:
                continue
            rect=QRectF(self.subControlRect(control,option,part,widget))
            if rect.isEmpty():
                continue
            active=bool(option.activeSubControls & part)
            color=QColor('#686868' if active else '#8b8b8b')
            if not option.state & QStyle.State_Enabled:
                color=QColor('#cccccc')
            if part==QStyle.SC_ScrollBarSlider:
                thickness=rect.width() if vertical else rect.height()
                inset=max(1,(thickness-9)/2)
                dx,dy=(inset,1) if vertical else (1,inset)
                painter.setPen(Qt.NoPen)
                painter.setBrush(color)
                painter.drawRoundedRect(rect.adjusted(dx,dy,-dx,-dy),4.5,4.5)
            else:
                painter.save()
                painter.translate(rect.center())
                if not vertical:
                    painter.rotate(90 if option.direction==Qt.RightToLeft else -90)
                if part==QStyle.SC_ScrollBarAddLine:
                    painter.rotate(180)
                arrow=QPainterPath(QPointF(-3.6,1.8))
                arrow.lineTo(0,-2.6)
                arrow.lineTo(3.6,1.8)
                arrow.closeSubpath()
                painter.setPen(QPen(color,1.6,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
                painter.setBrush(color)
                painter.drawPath(arrow)
                painter.restore()
        painter.restore()


class SubnetDelegate(QStyledItemDelegate):
    """Clip a single rounded selection outline across the five columns."""
    def paint(self,painter,option,index):
        if not option.state & QStyle.State_Selected:
            return super().paint(painter,option,index)
        table=self.parent()
        base=index.data(Qt.BackgroundRole).color()
        hue=base.hslHue()
        edge=QColor.fromHsl(hue,145,139)
        ink=QColor.fromHsl(hue,170,66)
        cell=QRectF(option.rect)
        row=QRectF(table.visualRect(index.siblingAtColumn(0)))
        row.setRight(table.visualRect(index.siblingAtColumn(table.columnCount()-1)).right()+1)
        painter.save()
        painter.setClipRect(option.rect,Qt.IntersectClip)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(cell,base)
        painter.setPen(QPen(edge,1))
        painter.setBrush(QColor.fromHsl(hue,195,228))
        painter.drawRoundedRect(row.adjusted(.5,.5,-.5,-.5),7,7)
        if index==table.currentIndex():
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor.fromHsl(hue,200,206))
            painter.drawRoundedRect(cell.adjusted(4,3,-4,-3),6,6)
        painter.setFont(option.font)
        painter.setPen(ink)
        text=option.fontMetrics.elidedText(index.data(),Qt.ElideRight,option.rect.width()-10)
        painter.drawText(option.rect,Qt.AlignCenter,text)
        painter.restore()


def centered_item(value):
    item=QTableWidgetItem(str(value))
    item.setTextAlignment(Qt.AlignCenter)
    return item


def table(names,height):
    w=QTableWidget(0,len(names))
    w.setHorizontalHeaderLabels(names)
    w.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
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
            w.setItem(i,j,centered_item(x))


class ShareDelegate(QStyledItemDelegate):
    """Draw the exact fraction beside the centred percentage."""
    def paint(self,p,option,index):
        super().paint(p,option,index)
        fraction=index.data(Qt.UserRole)
        if fraction is None:
            return
        cell=option.rect
        start=cell.center().x()+option.fontMetrics.horizontalAdvance('100.00%')/2+8
        width=min(164,cell.right()-start-10)
        if width<16:
            return
        track=QRectF(start,cell.center().y()-3,width,7)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#e8eef6'))
        p.drawRoundedRect(track,3.5,3.5)
        track.setWidth(width*fraction)
        gradient=QLinearGradient(track.topLeft(),track.topRight())
        gradient.setColorAt(0,QColor('#2385df'))
        gradient.setColorAt(1,QColor('#0bc6d4' if index.row()==0 else '#60bafa'))
        p.setBrush(gradient)
        p.drawRoundedRect(track,min(3.5,track.width()/2),3.5)
        p.restore()


class Chart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(155)
        self.setMouseTracking(True)
        self.hover_x=None
        self.counts=[]
        self.line=[]
        self.pie=[]
        self.end=0
        self.phase=1
        self.motion=tween(self,self.frame,260)

    def frame(self,t):
        self.phase=t
        self.update()

    def transition(self,line,pie,end=0,counts=None):
        self.counts=counts or []
        if not line:
            self.hover_x=None
        self.motion.stop()
        self.old_line,self.old_pie=self.line,dict(self.pie)
        self.shift=max(0,end-self.end+len(self.line)-len(line))
        self.line,self.pie,self.end=line,pie,end
        if line and self.isVisible() and self.shift<=1 and self.old_line:
            self.frame(0)
            self.motion.start()
        else:
            self.frame(1)

    def line_right(self):
        return self.width()-max(290,min(390,int(self.width()*.42)))

    def mouseMoveEvent(self,event):
        pos=event.position()
        inside=4<=pos.x()<=self.line_right()+4 and 25<=pos.y()<=131
        self.hover_x=pos.x() if self.line and inside else None
        self.update()

    def leaveEvent(self,event):
        self.hover_x=None
        self.update()
        super().leaveEvent(event)

    def sample(self,i):
        second=self.end-len(self.line)+1+i
        return second,self.line[i],self.counts[i] if self.counts else None

    def draw_hover(self,p,points,right):
        if self.hover_x is None or not points:
            return
        # Snap to the interpolated screen position, but report the actual sample.
        i=min(range(len(points)),key=lambda k:abs(points[k].x()-self.hover_x))
        point=points[i]
        stamp,value,packets=self.sample(i)
        rows=[(datetime.fromtimestamp(stamp).strftime('%H:%M:%S'),'#52677e'),
              (f'{value:,} B/s','#0864cd')]
        if packets is not None:
            rows.append((f'{packets:,} 个 IPv4 包','#087671'))
        p.save()
        p.setPen(QPen(QColor('#7897bb'),1,Qt.DashLine))
        p.drawLine(QPointF(point.x(),30),QPointF(point.x(),128))
        p.setPen(QPen(QColor('#0864cd'),2.5))
        p.setBrush(QColor('white'))
        p.drawEllipse(point,4.5,4.5)
        metrics=p.fontMetrics()
        step=metrics.height()+3
        width=max(metrics.horizontalAdvance(text) for text,_ in rows)+24
        height=step*len(rows)+14
        x=point.x()+14
        if x+width>right:
            x=point.x()-width-14
        x=max(4,x)
        y=max(27,min(point.y()-height/2,self.height()-height-5))
        box=QRectF(x,y,width,height)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(20,52,90,22))
        p.drawRoundedRect(box.translated(0,2),8,8)
        p.setPen(QPen(QColor('#c8daee'),1))
        p.setBrush(QColor('#ffffff'))
        p.drawRoundedRect(box,8,8)
        for j,(text,color) in enumerate(rows):
            p.setPen(QColor(color))
            p.drawText(QRectF(x+12,y+7+j*step,width-22,step),Qt.AlignLeft|Qt.AlignVCenter,text)
        p.restore()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor('#627a98'))
        w=self.line_right()
        if not self.line:
            p.drawText(self.rect(),Qt.AlignCenter,'等待 IPv4 数据  ·  可选择网卡或打开 PCAP 文件')
            p.end()
            return
        high=max(1,max(self.line))
        p.save()
        p.setPen(QPen(QColor('#e8eef5'),1))
        for y in range(32,125,23):
            p.drawLine(8,y,w,y)
        columns=max(1,(w-8)//36)
        for k in range(columns+1):
            col=round(8+k*(w-8)/columns)
            p.drawLine(col,32,col,124)
        p.restore()
        p.drawText(8,19,f'每秒字节数   ·   峰值 {high:,} B/s')
        p.drawText(8,149,f'最近 {len(self.line)} 秒')
        path=QPainterPath()
        t=self.phase
        old_peak=max([1,*self.old_line]) if t<1 else high
        p.save()
        p.setClipRect(4,25,w+9,105)
        points=[]
        for i,n in enumerate(self.line):
            x=8+i*(w-8)/max(1,len(self.line)-1)
            level=n/high
            if t<1:
                j=i+self.shift
                old_x=8+j*(w-8)/max(1,len(self.old_line)-1)
                x=x*t+old_x*(1-t)
                old=self.old_line[min(j,len(self.old_line)-1)]
                level=level*t+old/old_peak*(1-t)
            y=124-level*90
            if x<=w+.01:
                points.append(QPointF(x,y))
            (path.moveTo if not i else path.lineTo)(x,y)
        area=QPainterPath(path)
        area.lineTo(x,124)
        area.lineTo(points[0].x(),124)
        area.closeSubpath()
        shade=QLinearGradient(0,32,0,124)
        shade.setColorAt(0,QColor(32,139,249,108))
        shade.setColorAt(1,QColor(32,139,249,9))
        p.fillPath(area,shade)
        p.setPen(QPen(QColor('#1076cb'),2,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.drawPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#0867be'))
        last=-40
        for i,pt in enumerate(points):
            peak=0<i<len(points)-1 and points[i-1].y()>pt.y()<points[i+1].y()
            if peak and pt.x()-last>=45 and w-pt.x()>18:
                p.drawEllipse(pt,3.2,3.2)
                last=pt.x()
        p.drawEllipse(QPointF(x,y),3.2,3.2)
        p.restore()
        self.draw_hover(p,points,w)
        draw_ring(p,QRectF(w+12,0,self.width()-w-12,155),self.pie,self.old_pie,t)
        p.end()
