import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QSpinBox, QStyle, QStyleOptionSpinBox
from netscope import ui


def test_outline_spin():
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    w.go(2)
    w.advanced.setChecked(True)
    w.show()
    try:
        app.processEvents()
        boxes=w.findChildren(QSpinBox)
        assert len(boxes)==7
        for box in boxes:
            assert isinstance(box,ui.OutlineSpin)
            box.setValue(box.maximum())
            box.stepUp()
            assert box.value()==box.maximum()
            box.setValue(box.minimum())
            box.stepDown()
            assert box.value()==box.minimum()
        box=w.ttl
        box.selectAll()
        QTest.keyClicks(box,'64')
        opt=QStyleOptionSpinBox()
        box.initStyleOption(opt)
        for part,value in [(QStyle.SC_SpinBoxUp,65),(QStyle.SC_SpinBoxDown,64)]:
            rect=box.style().subControlRect(QStyle.CC_SpinBox,opt,part,box)
            QTest.mouseClick(box,Qt.LeftButton,pos=rect.center())
            assert box.value()==value
    finally:
        w.close()
