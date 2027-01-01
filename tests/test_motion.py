import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import pytest
from netscope import ui, core
from PySide6.QtTest import QTest


@pytest.fixture
def window():
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    w.resize(1060,820)
    w.show()
    app.processEvents()
    yield w
    w.close()
    app.processEvents()


def play_all(demo):
    demo.play.click()
    assert demo.timer.isActive()
    demo.play.click()
    assert not demo.timer.isActive()
    demo.speed.setCurrentIndex(3)
    demo.play.click()
    while demo.frames:
        demo.advance()
    assert not demo.timer.isActive()


def test_checks(window):
    w=window
    w.go(1)
    w.check()
    play_all(w.sum_demo)
    assert '0xB1E6' in w.step_text.text()
    w.roles.setCurrentIndex(1)
    play_all(w.sum_demo)
    assert '0x0000' in w.step_text.text()
    w.sum_demo.play.click()
    w.hexin.clear()
    assert not w.sum_demo.timer.isActive() and not w.sum_demo.isEnabled()


def test_partial_and_skip(window):
    w=window
    w.go(2)
    w.make_packet()
    data=w.output
    styles=[c.styleSheet() for c in w.map.cells]
    w.build_demo.play.click()
    assert not w.preview.isVisible()
    w.build_demo.skip.click()
    assert w.preview.isVisible() and styles==[c.styleSheet() for c in w.map.cells]
    play_all(w.build_demo)
    assert w.output==data
    w.show_packet(data)
    play_all(w.parse_demo)
    assert w.dump.source.span==(20,len(data))
    w.parse_demo.play.click()
    w.pick_byte(8)
    assert w.dump.source.span==(8,9) and not w.parse_demo.timer.isActive()


def test_host_interruption(window):
    w=window
    w.go(5)
    w.net()
    original=w.bits.text()
    play_all(w.net_demo)
    assert w.bits.text()==original
    w.net_demo.play.click()
    w.network.setCurrentCell(1,0)
    assert '192.168.2.20' in w.bits.text() and not w.net_demo.timer.isActive()
    w.net_demo.play.click()
    w.go(0)
    assert not w.net_demo.timer.isActive()


def test_monitor(window,monkeypatch):
    w=window
    w.go(4)
    w.tabs.setCurrentIndex(1)
    packet=core.build('192.0.2.1','198.51.100.8',b'abc')
    def local(device,seconds,stop,collect):
        collect(1000000,packet)
        stop.wait(2)
    monkeypatch.setattr(ui.capture,'live',local)
    w.begin()
    assert w.live.timer.isActive()
    w.stop_btn.click()
    assert w.job.wait(4000)
    ui.QApplication.processEvents()
    assert not w.live.timer.isActive() and w.numbers==(1,len(packet),1)
    w.tabs.setCurrentIndex(0)
    w.plot.transition([1]*60,[('UDP',1)],60)
    w.plot.transition([1]*59+[3],[('UDP',1),('TCP',1)],61)
    QTest.qWait(35)
    assert w.plot.shift==1 and w.plot.line[-1]==3


def test_lesson_speed(window):
    window.check()
    demo=window.sum_demo
    demo.play.click()
    assert demo.timer.interval()==1050
    for index,expected in enumerate((2100,1050,525,262)):
        demo.speed.setCurrentIndex(index)
        assert demo.timer.interval()==expected
    demo.finish()
