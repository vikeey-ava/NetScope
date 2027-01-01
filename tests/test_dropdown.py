import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox
from PySide6.QtTest import QTest
from netscope import ui
from netscope.dropdown import OutlineCombo


def test_outline_selectors():
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    w.resize(920,640)
    w.show()
    try:
        combos=w.findChildren(QComboBox)
        assert len(combos)>=10 and all(isinstance(c,OutlineCombo) for c in combos)
        w.go(2)
        w.kind.showPopup()
        app.processEvents()
        assert w.kind.view().isVisible()
        popup=w.kind.view().window()
        rect=popup.rect()
        assert popup.mask().contains(rect.center())
        for point in (rect.topLeft(),rect.topRight(),rect.bottomLeft(),rect.bottomRight()):
            assert not popup.mask().contains(point)
        QTest.keyClick(w.kind.view(),Qt.Key_Down)
        QTest.keyClick(w.kind.view(),Qt.Key_Return)
        assert w.kind.currentIndex()==1
        w.go(4)
        w.iface.clear()
        w.iface.addItems([f'{i} · VMware Virtual Ethernet Adapter for VMnet8' for i in range(25)])
        w.iface.showPopup()
        app.processEvents()
        assert w.iface.view().verticalScrollBar().maximum()>0
        assert w.iface.view().window().width()>=w.iface.width()
        QTest.keyClick(w.iface.view(),Qt.Key_Escape)
        assert not w.iface.view().isVisible()
        w.tabs.setCurrentIndex(1)
        protocol=w.packets.protocol
        protocol.lineEdit().selectAll()
        QTest.keyClicks(protocol.lineEdit(),'17')
        assert protocol.currentText()=='17'
        w.packets.filter()
        assert w.packets.model.rule[-1]==17
    finally:
        w.close()
