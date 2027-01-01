"""实时和离线共用 IPv4 统计。只保存用户显式导出的数据。"""
from collections import Counter
from pathlib import Path
from time import monotonic
import os
import struct
from .core import dotted,header,PROTOS


def ipv4(link,raw):
    # 取出网络层字节，不将非 IP 或非 IPv4 流量混入统计。
    if link==1:
        n=14
        while raw[n-2:n] in (b'\x81\x00',b'\x88\xa8'):
            n+=4
        if raw[n-2:n]!=b'\x08\x00':
            return None
    else:
        n={0:4,108:4,101:0,228:0,113:16,276:20}.get(link)
        if n is None:
            raise ValueError(f'不支持链路类型 {link}')
    d=raw[n:]
    try:
        h=header(d)
        if int.from_bytes(h[2:4],'big')>=len(h):
            return d
    except ValueError:
        pass


def offline(path,stop):
    with open(path,'rb') as f:
        magic=f.read(4)
        formats={bytes.fromhex(k):v for k,v in [('d4c3b2a1',('<',10**6)),('a1b2c3d4',('>',10**6)),
                  ('4d3cb2a1',('<',10**9)),('a1b23c4d',('>',10**9))]}
        if magic not in formats:
            raise ValueError('需要经典 PCAP 文件，不支持 PCAPNG 或空文件。')
        order,res=formats[magic]
        def read(n):
            data=f.read(n)
            if len(data)!=n:
                raise ValueError('PCAP 内容被截断。')
            return data
        link=struct.unpack(order+'HHIIII',read(20))[-1]&65535
        while not stop.is_set():
            record=f.read(16)
            if not record:
                break
            if len(record)!=16:
                raise ValueError('记录头不完整。')
            sec,frac,n,orig=struct.unpack(order+'IIII',record)
            if n>1048576 or n>orig or frac>=res:
                raise ValueError('记录长度或时间戳无效。')
            d=ipv4(link,read(n))
            if d:
                yield sec*1000000+frac*1000000//res,d


def save(path,records):
    # 标准 LINKTYPE_RAW，保存 IPv4 数据报，不包含链路层地址。
    with open(path,'wb') as f:
        f.write(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,101))
        for stamp,d in records:
            sec,usec=divmod(stamp,1000000)
            f.write(struct.pack('<IIII',sec,usec,len(d),int.from_bytes(d[2:4],'big')))
            f.write(d)


class Stats:
    def __init__(self):
        self.sources=Counter()
        self.protocols=Counter()
        self.series=Counter()
        self.packet_counts=Counter()
        self.records=[]
        self.size=0
        self.limit=False

    def add(self,stamp,d):
        d=d[:int.from_bytes(d[2:4],'big')]
        if self.size+len(d)>64*1024*1024 or len(self.records)>=100000:
            self.limit=True
            return False
        self.records.append((stamp,d))
        self.sources[dotted(d[12:16])]+=1
        self.protocols[PROTOS.get(d[9],str(d[9]))]+=1
        second=stamp//1000000
        self.series[second]+=len(d)
        self.packet_counts[second]+=1
        self.size+=len(d)
        return True

    def rows(self):
        yield ['指标','对象','数值']
        yield ['总计','IPv4 包',len(self.records)]
        yield ['总计','捕获字节',self.size]
        for name,c in [('源 IP 包数',self.sources),('协议包数',self.protocols)]:
            for k,v in c.most_common():
                yield [name,k,v]
        for k,v in sorted(self.series.items()):
            yield ['每秒字节',k,v]


def devices(refresh=False):
    if os.name=='nt' and not (Path(os.environ['SystemRoot'])/'System32/Npcap/wpcap.dll').exists():
        raise RuntimeError('未检测到 Npcap，请安装驱动后重启软件。仍可导入 PCAP。')
    from scapy.all import conf
    if refresh:
        conf.ifaces.reload()
    return {f'{i.index} · {i.description}':i for i in conf.ifaces.values() if i.is_valid()}


def live(device,seconds,stop,accept):
    """只读指定本机接口。用短轮询保证无流量时也能响应停止。"""
    from scapy.all import conf,IP,sniff
    def receive(packet):
        if IP in packet:
            d=bytes(packet[IP])
            if ipv4(101,d):
                accept(int(packet.time*1000000),d)
    sock=conf.L2listen(iface=device,promisc=False,filter='ip')
    try:
        end=monotonic()+seconds if seconds else float('inf')
        while not stop.is_set() and monotonic()<end:
            sniff(opened_socket=sock,prn=receive,store=False,timeout=min(.25,max(0,end-monotonic())),
                  stop_filter=lambda _:stop.is_set())
    finally:
        sock.close()
