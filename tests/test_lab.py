import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
import struct
import sys
from threading import Event
from time import monotonic
import pytest
from netscope import core as c,capture as cap,cli
from scapy.all import IP,rdpcap

samples=Path(__file__).resolve().parents[1]/'samples'


def test_checksum():
    data=bytes.fromhex(c.SAMPLE)
    assert c.checksum(data)==0
    assert c.checksum(data[:10]+bytes(2)+data[12:])==0xb1e6
    assert c.checksum(b'123456789')==0xf62a
    assert c.checksum(b'\xff\xff\x00\x01')==0xfffe


def test_build():
    d=c.build('192.0.2.1','198.51.100.8',b'Hi')
    ref=bytes(IP(src='192.0.2.1',dst='198.51.100.8',flags='DF',proto=253)/b'Hi')
    assert d==ref
    def verdict(packet):
        return next(v for k,v,*_ in c.fields(packet) if k=='首部校验和')
    assert '通过' in verdict(d)
    assert '错误' in verdict(d[:8]+b'\x3f'+d[9:])
    assert c.fields(d)[-1][2:]==(20,22)


@pytest.mark.parametrize('d',[b'',bytes(20),b'\x4f'+bytes(19),bytes.fromhex(c.SAMPLE),b'\x45'+bytes(19)])
def test_invalid(d):
    with pytest.raises(ValueError):
        c.fields(d)


@pytest.mark.parametrize('n',[1,45,46,1500,1501,3001])
def test_frames(n):
    data=b'\xaa'*n
    fs=list(c.frames(data))
    assert len(fs)==(n+1499)//1500
    out=b''
    for f in fs:
        assert f[:8]==b'\x55'*7+b'\xd5'
        k=int.from_bytes(f[20:22],'big')
        assert len(f)==26+max(46,k)
        assert f[22+k:-4]==bytes(max(0,46-k))
        out+=f[22:22+k]
        # 逐位计算，与程序使用的库函数交叉验证。
        r=0xffffffff
        for byte in f[8:-4]:
            r^=byte
            for _ in range(8):
                r=(r>>1)^(0xedb88320 if r&1 else 0)
        assert int.from_bytes(f[-4:],'little')==r^0xffffffff
    assert out==data


@pytest.mark.parametrize('addr',['123..2.1','123.23$.2.1','123.2345.2.1','1.2.3.4.5','01.2.3.4','-1.2.3.4','1.2.3.256'])
def test_illegal(addr):
    with pytest.raises(ValueError):
        c.ip(addr)


def test_mask():
    a,b='192.168.1.10','192.168.2.20'
    assert c.subnet(a,b,'255.255.255.0')['子网判断']=='不同子网'
    assert c.subnet(a,b,'/16')['子网判断']=='同一子网'
    assert [c.subnet(a,b,str(n))['可用地址数'] for n in [0,24,31,32]]==[2**32-2,254,2,1]
    for mask in ['255.0.255.0','33','-1']:
        with pytest.raises(ValueError):
            c.subnet(a,b,mask)


def test_pcap(tmp_path):
    s=cap.Stats()
    for t,d in cap.offline(samples/'demo.pcap',Event()):
        s.add(t,d)
    assert len(s.records)==83 and s.size==3324
    assert s.protocols=={'UDP':34,'TCP':28,'ICMP':21}
    assert s.sources=={'192.0.2.1':34,'192.0.2.2':28,'192.0.2.3':21}
    f=tmp_path/'out.pcap'
    cap.save(f,s.records)
    assert list(cap.offline(f,Event()))==s.records
    assert [bytes(p) for p in rdpcap(str(f))]==[d for _,d in s.records]
    f.write_bytes(f.read_bytes()[:-1])
    with pytest.raises(ValueError):
        list(cap.offline(f,Event()))


def test_empty_and_cancel(tmp_path):
    f=tmp_path/'empty'
    f.write_bytes(b'')
    with pytest.raises(ValueError):
        list(cap.offline(f,Event()))
    cap.save(f,[])
    assert list(cap.offline(f,Event()))==[]
    e=Event()
    e.set()
    assert list(cap.offline(samples/'demo.pcap',e))==[]


def test_cli(monkeypatch,tmp_path):
    f=tmp_path/'log'
    for args in [['check_sum',samples/'input1'],['ip_test','192.0.2.0/24','192.0.2.1'],['framer',samples/'input2',tmp_path/'frame'],
                 ['ipparse',f,'--pcap',samples/'demo.pcap'],['IPStatistic','1',f,'--pcap',samples/'demo.pcap']]:
        monkeypatch.setattr(sys,'argv',['main.py',*map(str,args)])
        cli.main()
    assert f.read_text(encoding='utf8').count('版本=4')==83
    assert 'UDP\t34' in f.read_text(encoding='utf8')
    assert (tmp_path/'frame').stat().st_size==1598


def test_window(tmp_path,monkeypatch):
    from netscope import ui
    app=ui.QApplication.instance() or ui.QApplication([])
    w=ui.Window(True)
    w.make_packet()
    w.send.click()
    assert w.stack.currentIndex()==3
    w.fields.setCurrentCell(next(i for i,r in enumerate(w.decoded) if r[0]=='生存时间 TTL'),0)
    assert w.raw.textCursor().selectedText()=='40'
    w.verify.click()
    assert '通过' in w.verdict.text()
    w.try_mask('16')
    assert w.same.text()=='同一子网'
    def wait():
        end=monotonic()+5
        while w.job:
            app.processEvents()
            assert monotonic()<end
    w.begin(samples/'demo.pcap')
    wait()
    assert w.rank.rowCount()==3 and w.saver.isEnabled()
    f=tmp_path/'report.csv'
    monkeypatch.setattr(ui,'choose',lambda *args:f)
    w.report(True)
    assert 'UDP,34' in f.read_text(encoding='utf-8-sig')
    w.save_capture()
    w.begin(f)
    wait()
    assert len(w.stats.records)==83
    f.write_bytes(b'')
    w.begin(f)
    wait()
    assert w.rank.rowCount()==0 and not w.saver.isEnabled()
    w.close()


def test_live_callback_and_close(monkeypatch):
    """只用内存模拟接口，不读取真实网卡。"""
    from scapy import all as sc
    stop=Event()
    stats=cap.Stats()
    class Socket:
        closed=False
        def close(self):
            self.closed=True
    sock=Socket()
    def listen(**kwargs):
        assert kwargs==dict(iface='mock',promisc=False,filter='ip')
        return sock
    def sniff(**kwargs):
        packet=sc.Ether()/sc.IP(src='192.0.2.7',dst='192.0.2.9')/sc.ICMP()
        kwargs['prn'](packet)
        stop.set()
        assert kwargs['stop_filter'](packet)
    monkeypatch.setattr(sc.conf,'L2listen',listen)
    monkeypatch.setattr(sc,'sniff',sniff)
    cap.live('mock',60,stop,stats.add)
    assert sock.closed and stats.sources=={'192.0.2.7':1}

