"""只读取本机的 IPv4 连接表和进程名，不查询网络或解析载荷。"""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from ipaddress import IPv4Address
import socket
import struct
from threading import Event, Thread
from .core import dotted


@lru_cache(maxsize=4096)
def scope(addr):
    ip=IPv4Address(addr)
    if ip.is_loopback: return '回环'
    if ip.is_multicast: return '组播'
    if ip.is_link_local: return '链路本地'
    if ip.is_unspecified: return '未指定'
    if addr=='255.255.255.255': return '广播'
    if addr.startswith(('10.','192.168.')) or (addr.startswith('172.') and 16<=ip.packed[1]<=31):
        return '私网'
    return '公网' if ip.is_global else '特殊地址'


@dataclass(frozen=True,slots=True)
class Owner:
    src:str
    dst:str
    sport:int|None
    dport:int|None
    direction:str
    name:str
    pid:int|None
    reason:str

    def endpoint(self,source):
        addr,port=(self.src,self.sport) if source else (self.dst,self.dport)
        return addr+(f':{port}' if port is not None else '')

    def tag(self,source):
        local=self.direction in (('上传','本机') if source else ('下载','本机'))
        return ('本机 · ' if local else '')+scope(self.src if source else self.dst)


class Snapshot:
    def __init__(self,addresses=(),connections=(),names=None,offline=False,error=''):
        self.offline=offline
        self.error=error
        self.local=set(addresses)
        self.names=names or {}
        self.tcp=defaultdict(set)
        self.udp=defaultdict(set)
        for c in connections:
            if not c.laddr or not c.pid:
                continue
            if c.type==socket.SOCK_STREAM and c.raddr:
                self.tcp[(*c.laddr,*c.raddr)].add(c.pid)
            elif c.type==socket.SOCK_DGRAM:
                self.udp[tuple(c.laddr)].add(c.pid)

    def lookup(self,d):
        src,dst=dotted(d[12:16]),dotted(d[16:20])
        hlen=(d[0]&15)*4
        frag=int.from_bytes(d[6:8],'big')&8191
        proto=d[9]
        sport=dport=None
        if not frag and proto in (6,17) and len(d)>=hlen+4:
            sport,dport=struct.unpack_from('!HH',d,hlen)
        direction='离线'
        def result(reason,pid=None):
            name='离线' if self.offline else self.names.get(pid,'未知')
            return Owner(src,dst,sport,dport,direction,name,pid,reason)
        if self.offline:
            return result('PCAP 不含进程归属，不关联当前连接')
        source=src in self.local or src.startswith('127.')
        dest=dst in self.local or dst.startswith('127.')
        direction='本机' if source and dest else '上传' if source else '下载' if dest else '未判定'
        if self.error: return result(self.error)
        if direction=='本机': return result('两端均为本机')
        if direction=='未判定': return result('未匹配本机单播地址')
        if frag: return result('非首片，无端口')
        if sport is None: return result('无可用 TCP / UDP 端口')
        local,lp,remote,rp=(src,sport,dst,dport) if source else (dst,dport,src,sport)
        if proto==6:
            candidates=self.tcp.get((local,lp,remote,rp),set())
            reason='TCP 连接匹配'
        else:
            candidates=self.udp.get((local,lp),set()) | self.udp.get(('0.0.0.0',lp),set())
            reason='UDP 本地端口推断'
        if not candidates: return result('未匹配到活动连接')
        if len(candidates)>1: return result('多个进程共享端口')
        pid=next(iter(candidates))
        return result(reason if pid in self.names else '仅识别到 PID',pid)


def current():
    import psutil
    addresses=set()
    try:
        addresses={a.address for entries in psutil.net_if_addrs().values() for a in entries
                   if a.family==socket.AF_INET and a.address!='0.0.0.0'}
        conns=psutil.net_connections(kind='inet4')
        names={}
        for pid in {c.pid for c in conns if c.pid}:
            try:
                names[pid]=psutil.Process(pid).name()
            except (psutil.Error,OSError):
                continue
        return Snapshot(addresses,conns,names)
    except (psutil.Error,OSError,RuntimeError):
        return Snapshot(addresses,error='系统连接表不可用，请检查权限')


class Sampler:
    """独立更新不可变快照，抓包回调无需逐包查询 Windows。"""
    def __init__(self):
        self.done=Event()
        self.snapshot=current()
        self.thread=Thread(target=self.run,daemon=True)

    def run(self):
        while not self.done.wait(.45):
            self.snapshot=current()

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self,*args):
        self.done.set()
        self.thread.join(timeout=1)
