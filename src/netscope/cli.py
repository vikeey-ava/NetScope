import argparse
from pathlib import Path
from threading import Event

from . import core,capture


def main():
    parser=argparse.ArgumentParser(description='NetScope · IPv4 实验室')
    subs=parser.add_subparsers(dest='cmd',required=True)
    for name,args in [('check_sum','infile'),('framer','infile outfile'),('ip_test','subnet address'),
                      ('ipparse','logfile'),('IPStatistic','minutes logfile'),('interfaces','')]:
        sub=subs.add_parser(name)
        for key in args.split():
            sub.add_argument(key)
        if name in ('ipparse','IPStatistic'):
            sub.add_argument('--pcap',help='从经典 PCAP 文件读取')
            sub.add_argument('--iface',type=int,help='本机接口编号')
    a=parser.parse_args()
    try:
        if a.cmd=='check_sum':
            print(f'0x{core.checksum(Path(a.infile).read_bytes()):04X}')
        elif a.cmd=='framer':
            source=Path(a.infile)
            if source.resolve()==Path(a.outfile).resolve():
                raise ValueError('输入与输出不能相同')
            Path(a.outfile).write_bytes(b''.join(core.frames(source.read_bytes())))
        elif a.cmd=='ip_test':
            host,mask=a.subnet.split('/')
            for k,v in core.subnet(host,a.address,mask).items():
                print(k,v)
        elif a.cmd=='interfaces':
            print(*capture.devices(),sep='\n')
        else:
            stop=Event()
            stats=capture.Stats()
            seconds=float(getattr(a,'minutes',0))*60
            if a.cmd=='IPStatistic' and not 0<seconds<=86400:
                raise ValueError('时长应大于 0 且不超过 1440 分钟')
            if a.pcap and Path(a.pcap).resolve()==Path(a.logfile).resolve():
                raise ValueError('日志不能覆盖输入文件')
            device=None
            if not a.pcap:
                choices=capture.devices()
                device=next((i for i in choices.values() if a.iface in (None,i.index)),None)
                if device is None:
                    raise ValueError('未找到接口')
                print('接口',device.description)
            with open(a.logfile,'a',encoding='utf-8') as out:
                def emit(line):
                    print(line)
                    print(line,file=out,flush=True)
                def accept(t,d):
                    if a.cmd=='ipparse':
                        emit(str(t)+'  '+'  '.join(f'{k}={v}' for k,v,*_ in core.fields(d,True)))
                    elif not stats.add(t,d):
                        stop.set()
                try:
                    if a.pcap:
                        for t,d in capture.offline(a.pcap,stop):
                            accept(t,d)
                    else:
                        capture.live(device,seconds,stop,accept)
                except KeyboardInterrupt:
                    pass
                if a.cmd=='IPStatistic':
                    for row in stats.rows():
                        emit('\t'.join(map(str,row)))
                    if stats.limit:
                        emit('已达到采集上限')
    except Exception as exc:
        parser.error(str(exc))
