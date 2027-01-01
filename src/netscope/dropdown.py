"""Shared outlined selectors for the NetScope desktop interface."""
from PySide6.QtCore import Qt, QEvent, QSize, QRectF, QPointF, QVariantAnimation, QEasingCurve, QPropertyAnimation
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath, QRegion
from PySide6.QtWidgets import QComboBox, QListView, QStyledItemDelegate, QStyle, QFrame, QApplication


class OptionDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        width=option.fontMetrics.horizontalAdvance(index.data() or '')
        return QSize(width+54,max(36,option.fontMetrics.height()+16))

    def paint(self, painter, option, index):
        combo=self.parent()
        chosen=index.row()==combo.currentIndex() and index.data()==combo.currentText()
        active=option.state & (QStyle.State_MouseOver|QStyle.State_Selected)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        rect=option.rect.adjusted(3,1,-3,-1)
        if chosen or active:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor('#dfedff' if chosen else '#f0f6ff'))
            painter.drawRoundedRect(rect,5,5)
        text_rect=rect.adjusted(10,0,-29,0)
        marker=index.data(Qt.UserRole+1)
        if isinstance(marker,QColor):
            painter.setPen(Qt.NoPen)
            painter.setBrush(marker)
            painter.drawEllipse(QPointF(text_rect.left()+4,rect.center().y()),4,4)
            text_rect.adjust(16,0,0,0)
        painter.setPen(QColor('#162c46'))
        painter.setFont(option.font)
        text=option.fontMetrics.elidedText(index.data() or '',Qt.ElideRight,text_rect.width())
        painter.drawText(text_rect,Qt.AlignLeft|Qt.AlignVCenter,text)
        if chosen:
            painter.translate(rect.right()-15,rect.center().y())
            painter.setPen(QPen(QColor('#0969da'),2,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
            path=QPainterPath(QPointF(-5,0))
            path.lineTo(-1.5,3.5)
            path.lineTo(5,-4)
            painter.drawPath(path)
        painter.restore()


class OutlineCombo(QComboBox):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QComboBox {combobox-popup:0;background:white;color:#162c46;border:1px solid #cbd5e1;
                       border-radius:6px;padding:7px 10px;min-height:18px}
            QComboBox:hover {border-color:#89b5ef}
            QComboBox:focus,QComboBox:on {border-color:#0969da}
            QComboBox:disabled {background:#f5f7fa;color:#8b99aa;border-color:#e0e5ec}
            QComboBox::drop-down {border:none;width:26px}
            QComboBox::down-arrow {image:none;border:none}
            QComboBox QLineEdit {border:0;background:transparent;padding:0}
        """)
        self.setMinimumContentsLength(2)
        self.setSizeAdjustPolicy(QComboBox.AdjustToContentsOnFirstShow)
        self.setMaxVisibleItems(10)
        view=QListView()
        view.setMouseTracking(True)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        view.setStyleSheet("""
            QListView {background:white;border:1px solid #dce4ee;border-radius:8px;
                       padding:3px 0px;outline:0}
            QListView::item {padding:0}
        """)
        self.setView(view)
        view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setItemDelegate(OptionDelegate(self))
        popup=view.window()
        popup.setFrameShape(QFrame.NoFrame)
        popup.setWindowFlag(Qt.NoDropShadowWindowHint,True)
        popup.setObjectName('optionPopup')
        popup.setStyleSheet('QFrame#optionPopup {background:white;border:0}')
        self.fade=QPropertyAnimation(popup,b"windowOpacity",self)
        self.fade.setDuration(130)
        self.fade.setStartValue(0.55)
        self.fade.setEndValue(1.0)
        self.fade.setEasingCurve(QEasingCurve.OutCubic)
        popup.installEventFilter(self)
        self.turn=QVariantAnimation(self)
        self.turn.setDuration(155)
        self.turn.setEasingCurve(QEasingCurve.InOutQuad)
        self.turn.setStartValue(0.0)
        self.turn.setEndValue(180.0)
        self.turn.valueChanged.connect(lambda _:self.update())

    def sizeHint(self):
        size=super().sizeHint()
        return QSize(max(size.width(),self.fontMetrics().horizontalAdvance(self.currentText())+48),size.height())

    def showPopup(self):
        if not self.count():
            return
        screen=self.screen().availableGeometry()
        width=max(self.fontMetrics().horizontalAdvance(self.itemText(i)) for i in range(self.count()))
        self.view().setMinimumWidth(min(screen.width()-20,max(self.width(),width+(82 if self.itemData(0,Qt.UserRole+1) else 62))))
        super().showPopup()
        popup=self.view().window()
        if popup.isVisible():
            anchor=self.mapToGlobal(self.rect().bottomLeft())
            y=anchor.y()+6
            if y+popup.height()<=screen.bottom():
                popup.move(max(screen.left(),min(anchor.x(),screen.right()-popup.width()+1)),y)

    def eventFilter(self,obj,event):
        # Clip the native popup too so Windows never paints rectangular corners.
        if event.type() in (QEvent.Show,QEvent.Resize) and obj.objectName()=='optionPopup':
            path=QPainterPath()
            path.addRoundedRect(QRectF(obj.rect()),8,8)
            obj.setMask(QRegion(path.toFillPolygon().toPolygon()))
        if event.type() in (QEvent.Show,QEvent.Hide) and obj.objectName()=='optionPopup':
            self.fade.stop()
            if event.type()==QEvent.Show and QApplication.platformName()=="windows":
                self.fade.start()
            self.turn.setDirection(QVariantAnimation.Forward if event.type()==QEvent.Show else QVariantAnimation.Backward)
            if self.turn.state()!=QVariantAnimation.Running:
                self.turn.start()
        return super().eventFilter(obj,event)

    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width()-15,self.height()/2)
        p.rotate(self.turn.currentValue())
        p.setPen(QPen(QColor('#485b72' if self.isEnabled() else '#a0adbd'),1.9,
                      Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        path=QPainterPath(QPointF(-4.5,-2))
        path.lineTo(0,2.5)
        path.lineTo(4.5,-2)
        p.drawPath(path)
        p.end()
