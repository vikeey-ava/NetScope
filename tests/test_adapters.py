import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from types import SimpleNamespace as Obj
from netscope import ui, adapters


def test_adapter_detection(monkeypatch):
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    def row(name,ip,up):
        d=Obj(name=name,ip=ip,index=1,description=name)
        return adapters.classify(d,{}, {name:Obj(isup=up)},
            {name:Obj(bytes_recv=0,bytes_sent=0)},
            {name:Obj(bytes_recv=10,bytes_sent=0)},'192.0.2.1')
    rows=[row('Ethernet','192.0.2.2',False),row('VMware','192.0.2.3',True),
          row('WLAN','192.0.2.1',True)]
    rows.sort(key=lambda r:r.priority,reverse=True)
    monkeypatch.setattr(adapters,'inspect_adapters',lambda:rows)
    w.scan.click()
    assert not w.start_btn.isEnabled()
    assert w.scanner.wait(3000)
    app.processEvents()
    assert w.iface.count()==3 and '默认出口' in w.iface.currentText()
    w.iface.setCurrentIndex(1)
    w.hide_offline.click()
    assert w.iface.count()==2 and w.iface.currentData().name=='VMware'
    assert '虚拟' in w.iface.currentText()
    w.job=Obj(path=None,stats=Obj(records=[]))
    w.no_traffic()
    assert '5 秒' in w.info.text()
    w.job=None
    w.close()


def test_detection_error(monkeypatch):
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    def fail():
        raise RuntimeError('Npcap unavailable')
    monkeypatch.setattr(adapters,'inspect_adapters',fail)
    w.detect()
    assert w.scanner.wait(3000)
    app.processEvents()
    assert not w.start_btn.isEnabled() and w.loader.isEnabled()
    assert 'Npcap' in w.info.text()
    w.close()
