import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
from time import monotonic
from threading import Event
import pytest
from scapy.all import IP
from netscope import core,capture,ui

sample=Path(__file__).resolve().parents[1]/'samples/demo.pcap'

@pytest.fixture
def window():
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    yield w
    if w.job:
        w.job.stop_event.set()
        w.job.wait(2000)
        app.processEvents()
    w.close()


@pytest.mark.parametrize('payload',[b'Hello, NetScope!',bytes(range(256))*4])
def test_full_payload_hex(window,payload):
    window.show_packet(core.build('192.0.2.1','198.51.100.8',payload))
    row=window.fields.rowCount()-1
    assert window.fields.item(row,3).text()==payload.hex(' ').upper()


def test_header_options():
    data=core.build('192.0.2.3','198.51.100.5',b'12345678',ttl=54,ident=65535,
                    dscp=46,ecn=2,df=False,mf=True,offset=2,options=b'\x01\x01\x00')
    pkt=IP(data)
    assert (pkt.ihl,pkt.len,pkt.tos,pkt.frag,pkt.id,pkt.ttl)==(6,32,186,2,65535,54)
    assert pkt.flags.MF and not pkt.flags.DF
    assert data[20:24]==bytes.fromhex('01 01 00 00')
    del pkt.chksum
    assert bytes(pkt)==data
    assert core.checksum(core.header(data))==0


@pytest.mark.parametrize('kwargs',[dict(mf=True),dict(df=False,mf=True),dict(offset=2),
                                   dict(options=bytes(41)),dict(ecn=4),dict(dscp=64),
                                   dict(ident=65536),dict(offset=8191,df=False)])
def test_guard(kwargs):
    with pytest.raises(ValueError):
        core.build('192.0.2.1','192.0.2.2',b'Hello',**kwargs)


def test_header_ui(window):
    w=window
    w.advanced.setChecked(True)
    w.dscp.setValue(46)
    w.ecn.setValue(3)
    w.opts.setText('01 00')
    w.make_packet()
    assert w.map.cells[1].text()=='IHL 6'
    w.send.click()
    assert w.decoded[2][1]==46 and w.decoded[3][1]==3
    for name in ('DSCP','ECN'):
        w.dump.pick(w.dump.source.index(0,2))
        assert w.decoded[w.fields.currentRow()][0]==name
        assert w.raw.textCursor().selectedText()=='BB'
    w.pick_byte(24)
    assert w.dump.source.span==(24,len(w.output))
    assert 'Hello' in w.dump.source.index(1,17).data()
    w.verify.click()
    assert len(w.words.steps)==12
    assert w.words.steps[5][1]==0
    assert w.next_btn.isEnabled() and not w.prev_btn.isEnabled()
    w.next_btn.click()
    assert w.word_table.currentIndex().row()==1
    w.prev_btn.click()
    assert w.word_table.currentIndex().row()==0
    w.mode.setCurrentIndex(1)
    w.hexin.setPlainText('ff ff 00 01')
    w.check()
    w.next_btn.click()
    assert w.words.steps[-1]==(65535,1,65536,1)
    assert 'FFFE' in w.step_text.text()
    assert not w.next_btn.isEnabled()
    w.try_mask('26')
    assert '#09846a' in w.bits.text()


def test_filter(window):
    pane=window.packets
    items=list(capture.offline(sample,Event()))
    pane.append_batch(items[:10])
    pane.protocol.setCurrentText('TCP')
    pane.addr.setText('192.0.2.2')
    pane.filter()
    pane.append_batch(items[10:])
    assert pane.model.rowCount()==28
    pane.which.setCurrentIndex(2)
    pane.filter()
    assert pane.model.rowCount()==0 and not pane.open_btn.isEnabled()
    pane.addr.setText('198.51.100.5')
    pane.protocol.setCurrentText('17')
    pane.filter()
    assert pane.model.rowCount()==34
    pane.open_btn.click()
    assert window.stack.currentIndex()==3 and window.decoded[9][1]=='17  UDP'
    pane.reset()
    assert pane.model.rowCount()==83


def test_streaming(window,monkeypatch):
    monkeypatch.setattr(ui.owners,'current',lambda:ui.owners.Snapshot(['192.0.2.1']))
    # 测试界面在后台任务结束前即可访问第一条记录。
    gate=Event()
    def simulate(iface,seconds,stop,accept):
        for i,(t,d) in enumerate(capture.offline(sample,stop)):
            accept(t,d)
            if i==0:
                gate.wait(3)
    monkeypatch.setattr(capture,'live',simulate)
    window.begin()
    pane=window.packets
    end=monotonic()+5
    while not pane.model.rowCount():
        ui.QApplication.processEvents()
        assert monotonic()<end
    assert window.job and pane.model.rowCount()==1
    gate.set()
    while window.job:
        ui.QApplication.processEvents()
        assert monotonic()<end
    assert pane.model.rowCount()==83
    assert pane.model.records==window.stats.records
