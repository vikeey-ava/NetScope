import os
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
from netscope import ui


def test_home_cards():
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    try:
        for i,card in enumerate(w.shortcuts):
            w.go(0)
            card.click()
            assert w.stack.currentIndex()==(i+1 if i<5 else 3)
        assert w.verify.isEnabled()
        w.go(0)
        w.begin(Path(__file__).resolve().parents[1]/'samples/demo.pcap')
        assert w.job.wait(5000)
        app.processEvents()
        assert [field.text() for field in w.metrics]==['83','3,324','3','19.0 秒']
        w.metrics[0].parentWidget().click()
        assert w.stack.currentIndex()==4
    finally:
        w.close()
