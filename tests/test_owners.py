import os
os.environ['QT_QPA_PLATFORM']='offscreen'
import socket
from types import SimpleNamespace
import struct
import psutil
from netscope import owners,core,ui

home,remote='10.0.0.2','198.51.100.8'

def packet(proto=6,reverse=False,offset=0):
    a,b,x,y=(remote,home,443,45678) if reverse else (home,remote,45678,443)
    return core.build(a,b,struct.pack('!HH',x,y)+bytes(16),proto=proto,df=False,offset=offset,options=b'\x01')

def conn(pid=42,udp=False,addr=home,peer=remote):
    return SimpleNamespace(laddr=(addr,45678),raddr=() if udp else (peer,443),
                           pid=pid,type=socket.SOCK_DGRAM if udp else socket.SOCK_STREAM)

def test_tcp_both():
    snap=owners.Snapshot([home],[conn(),conn(90,peer='198.51.100.10')],{42:'browser.exe',90:'other.exe'})
    a,b=snap.lookup(packet()),snap.lookup(packet(reverse=True))
    assert (a.direction,b.direction)==('上传','下载')
    assert a.tag(True)=='本机 · 私网'
    assert a.pid==b.pid==42 and a.name==b.name=='browser.exe'
    assert (b.sport,b.dport)==(443,45678)
    assert snap.lookup(packet(17)).pid is None
    assert snap.lookup(packet(offset=1)).sport is None
    assert snap.lookup(packet(1)).pid is None

def test_udp_shared():
    wildcard=conn(10,True,'0.0.0.0')
    snap=owners.Snapshot([home],[wildcard],{10:'demo.exe'})
    assert snap.lookup(packet(17,True)).name=='demo.exe'
    for case in [conn(12,True),conn(12,True,'0.0.0.0')]:
        assert owners.Snapshot([home],[case,wildcard]).lookup(packet(17)).pid is None

def test_no_ownership():
    a=owners.Snapshot([home],[conn()],{42:'x.exe'},offline=True).lookup(packet())
    assert a.pid is None and a.name=='离线' and a.direction=='离线' and a.sport==45678
    assert owners.Snapshot([remote,home],[conn()]).lookup(packet()).direction=='本机'
    assert owners.Snapshot([],[conn()]).lookup(packet()).direction=='未判定'
    assert owners.Snapshot([home],[conn(0)]).lookup(packet()).pid is None

def test_permissions(monkeypatch):
    def denied(**_):
        raise RuntimeError('GetExtendedTcpTable failed')
    monkeypatch.setattr(psutil,'net_connections',denied)
    assert owners.current().error

def test_process_table():
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    snap=owners.Snapshot([home],[conn(),conn(43,True)],{42:'net.exe',43:'othernet.exe'})
    records=[(1000000,d) for d in [packet(),packet(reverse=True),packet(17),packet(1)]]
    w.render_stats((4,176,2,[],[],[],records,snap))
    assert w.apps.totals['net.exe']==[{42},2,44,44,88]
    assert w.apps.total==176 and w.apps.known==132
    w.apps.drill(0,0)
    assert w.packets.model.rowCount()==2
    w.packets.search.setText('43')
    w.packets.filter()
    assert w.packets.model.rowCount()==1
    assert w.packets.model.index(0,7).data()=='othernet.exe'
    w.packets.reset(True)
    w.apps.clear(True)
    assert not w.apps.totals and not w.packets.model.owners
    w.close()
