"""协议与计算。所有网络层多字节字段使用网络序。"""
import struct
import re
import zlib

PROTOS = {1:'ICMP',6:'TCP',17:'UDP',47:'GRE',50:'ESP',89:'OSPF',253:'实验'}
SAMPLE = '45 00 00 3C 1C 46 40 00 40 06 B1 E6 AC 10 0A 63 AC 10 0A 0C'


def ip(s):
    parts = s.strip().split('.')
    if len(parts)!=4 or any(not re.fullmatch('0|[1-9][0-9]{0,2}',x) or int(x)>255 for x in parts):
        raise ValueError('无效的 IPv4 地址。请输入四段 0～255 的十进制数，不带前导零。')
    return bytes(map(int,parts))


def dotted(raw):
    return '.'.join(map(str,raw))


def prefix_length(mask):
    s = mask.strip().removeprefix('/')
    if '.' in s:
        bits = f"{int.from_bytes(ip(s),'big'):032b}"
        if '01' in bits:
            raise ValueError('子网掩码的 1 必须从左向右连续。')
        n = bits.count('1')
    elif re.fullmatch('[0-9]{1,2}',s) and int(s)<=32:
        n=int(s)
    else:
        raise ValueError('请输入 0～32 的前缀长度或连续掩码。')
    return n


def group_hosts(text):
    """以完整网络前缀分组，保留输入行号。"""
    groups={}
    for line,raw in enumerate(text.splitlines(),1):
        if not raw.strip():
            continue
        try:
            if raw.count('/')!=1:
                raise ValueError('请使用 IP/掩码，例如 192.168.1.10/24。')
            addr,mask=map(str.strip,raw.split('/'))
            value=int.from_bytes(ip(addr),'big')
            n=prefix_length(mask)
        except ValueError as exc:
            raise ValueError(f'第 {line} 行：{exc}') from exc
        first=value & (2**32-(1 << (32-n)))
        network=dotted(first.to_bytes(4,'big'))+f'/{n}'
        groups.setdefault(network,[]).append((line,addr))
    if not groups:
        raise ValueError('请至少输入一行 IP/掩码。')
    return groups


def subnet(a,b,mask):
    x,y = (int.from_bytes(ip(v),'big') for v in (a,b))
    n=prefix_length(mask)
    span = 1 << (32-n)
    m = 2**32-span
    first,last = x&m,(x&m)+span-1
    skip=int(n<31)
    def fmt(v):
        return dotted(v.to_bytes(4,'big'))
    def binary(v):
        return '.'.join(f'{p:08b}' for p in v.to_bytes(4,'big'))
    return {'地址与掩码':'合法','子网判断':'同一子网' if x&m==y&m else '不同子网',
            '网络 A':fmt(first)+f'/{n}','网络 B':fmt(y&m)+f'/{n}','子网掩码':fmt(m),
            '广播地址':fmt(last) if skip else '无（点对点或单主机）',
            'A 可用范围':fmt(first+skip)+' ～ '+fmt(last-skip),'可用地址数':span-2*skip,
            'A':binary(x),'掩码':binary(m),'A AND 掩码':binary(first),'B':binary(y),'B AND 掩码':binary(y&m)}


def checksum(data,steps=None):
    """奇数字节补零。最高位进位回加到最低位，最后按位取反。"""
    if len(data)%2:
        data += b'\0'
    total=0
    for i,(word,) in enumerate(struct.iter_unpack('!H',data)):
        before=total
        raw=total+word
        total=(raw&65535)+(raw>>16)
        if steps is not None:
            steps.append((before,word,raw,total))
    return total^65535


def header(data):
    if len(data)<20 or data[0]>>4!=4:
        raise ValueError('需要 IPv4 首部，至少 20 字节且版本号为 4。')
    n=(data[0]&15)*4
    if n<20 or n>len(data):
        raise ValueError('IHL 首部长度无效，或选项字节缺失。')
    return data[:n]


def build(src,dst,payload,ttl=64,proto=253,ident=1,*,dscp=0,ecn=0,df=True,mf=False,offset=0,options=b''):
    """构造一个 IPv4 数据报或单个分片，偏移量单位为 8 字节。"""
    for value,lo,hi,name in [(ttl,1,255,'TTL'),(proto,0,255,'协议号'),(ident,0,65535,'标识'),
                             (dscp,0,63,'DSCP'),(ecn,0,3,'ECN'),(offset,0,8191,'片偏移')]:
        if not lo<=value<=hi:
            raise ValueError(f'{name} 应在 {lo}～{hi} 之间。')
    if df and (mf or offset):
        raise ValueError('设置 MF 或片偏移时，请先取消 DF（禁止分片）。')
    if (mf or offset) and not payload:
        raise ValueError('分片需要非空载荷。')
    if mf and len(payload)%8:
        raise ValueError('MF 表示还有后续分片，当前载荷长度须为 8 字节的倍数。')
    if len(options)>40:
        raise ValueError('IPv4 选项最多 40 字节。')
    options+=bytes(-len(options)%4)
    ihl=5+len(options)//4
    size=ihl*4+len(payload)
    if size>65535 or offset*8+len(payload)+20>65535:
        raise ValueError('报文或分片重组长度超过 65535 字节。')
    flags=(int(df)<<14)|(int(mf)<<13)|offset
    h=struct.pack('!BBHHHBBH4s4s',0x40|ihl,(dscp<<2)|ecn,size,ident,flags,ttl,proto,0,ip(src),ip(dst))+options
    return h[:10]+struct.pack('!H',checksum(h))+h[12:]+payload


def fields(data,partial=False):
    h=header(data)
    _,tos,size,ident,frag,ttl,p,c,a,b=struct.unpack('!BBHHHBBH4s4s',h[:20])
    if size<len(h) or (not partial and size>len(data)):
        raise ValueError(f'长度不匹配。首部 {len(h)} B，声明 {size} B，实际 {len(data)} B。')
    rows=[('版本',4,0,1),('首部长度 IHL',f'{len(h)} B',0,1),('服务类型',tos,1,2),
          ('总长度',size,2,4),('标识',ident,4,6),('标志',f'R={frag>>15}  DF={(frag>>14)&1}  MF={(frag>>13)&1}',6,8),
          ('片偏移',f'{frag&8191} × 8 B',6,8),('生存时间 TTL',ttl,8,9),
          ('协议',f'{p}  {PROTOS.get(p,"其他")}',9,10),
          ('首部校验和',f'0x{c:04X}  '+('错误' if checksum(h) else '通过'),10,12),
          ('源地址',dotted(a),12,16),('目的地址',dotted(b),16,20)]
    rows[2]=('DSCP',tos>>2,1,2)
    rows.insert(3,('ECN',tos&3,1,2))
    if len(h)>20:
        rows.append(('选项',h[20:].hex(' '),20,len(h)))
    if size>len(h):
        rows.append(('载荷',f'{size-len(h)} B',len(h),size))
    return rows


def frames(data,src='02:00:00:00:00:01',dst='02:00:00:00:00:02'):
    """教材文件格式包含前导码和定界符。长度不含填充，FCS 覆盖 MAC 头至填充末尾。"""
    addresses=[bytes.fromhex(s.replace(':','').replace('-','')) for s in (dst,src)]
    if any(len(a)!=6 for a in addresses):
        raise ValueError('MAC 地址应为 6 字节。')
    for i in range(0,max(1,len(data)),1500):
        chunk=data[i:i+1500]
        body=b''.join(addresses)+struct.pack('!H',len(chunk))+chunk.ljust(46,b'\0')
        yield b'\x55'*7+b'\xd5'+body+struct.pack('<I',zlib.crc32(body))
