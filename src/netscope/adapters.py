"""Passive local interface checks. No probes or packet content required."""
from time import sleep
from dataclasses import dataclass
from socket import AF_INET
import psutil
from PySide6.QtCore import QThread
from . import capture


@dataclass
class Adapter:
    device: object
    title: str
    color: str
    offline: bool
    priority: tuple


def classify(device, addresses, status, before, after, default):
    name=device.name
    desc=device.description or name
    ip=next((a.address for a in addresses.get(name,[]) if a.family==AF_INET),device.ip)
    if ip=='0.0.0.0':
        ip=None
    text=(name+' '+desc).lower()
    loop=bool(ip and ip.startswith('127.')) or 'loopback' in text
    virtual=any(k in text for k in ('virtual','vmware','hyper-v','miniport','vpn','tunnel','wintun','wi-fi direct','vethernet'))
    kind='回环' if loop else '虚拟' if virtual else '蓝牙' if 'bluetooth' in text else '物理'
    known=name in status
    offline=known and not status[name].isup and not loop
    primary=bool(ip and not loop and not offline and ip==default)
    measured=name in before and name in after
    active=measured and (after[name].bytes_recv>before[name].bytes_recv or
                         after[name].bytes_sent>before[name].bytes_sent)
    state=('未连接' if offline else '有流量' if active else
           '暂未见流量' if measured else '流量未知')
    if primary:
        state='默认出口 · '+state
    title=f'{device.index} · {desc}   |   {ip or "无 IPv4"}   |   {kind} · {state}'
    rank=(not offline,primary,bool(ip),active,kind=='物理',loop,known)
    color=('#98a4b2' if offline or not measured else '#079875' if active else '#dc9425')
    return Adapter(device,title,color,offline,rank)


def inspect_adapters():
    devices=capture.devices(refresh=True)
    from scapy.all import conf
    try:
        conf.route.resync()
        routes=[r for r in conf.route.routes if r[0]==0 and r[1]==0]
        default=min(routes,key=lambda r:r[5])[4] if routes else None
    except OSError:
        default=None
    try:
        before=psutil.net_io_counters(pernic=True)
        sleep(1)
        after=psutil.net_io_counters(pernic=True)
        status=psutil.net_if_stats()
        addresses=psutil.net_if_addrs()
    except (OSError,psutil.Error):
        before,after,status,addresses={},{},{},{}
    rows=[classify(d,addresses,status,before,after,default) for d in devices.values()]
    return sorted(rows,key=lambda item:item.priority,reverse=True)


class AdapterScan(QThread):
    def run(self):
        self.error=''
        self.rows=[]
        try:
            self.rows=inspect_adapters()
        except Exception as exc:
            self.error=str(exc)
