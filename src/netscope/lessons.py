"""Build playback steps from the current results, without recalculating or logging."""
from functools import partial
from .motion import reveal


def checksum(w):
    frames=[]
    steps=w.words.steps
    receiver=w.mode.currentIndex()==0 and w.roles.currentIndex()==1

    def select(i):
        w.word_table.setCurrentIndex(w.words.index(i,0))
        w.describe_step(w.word_table.currentIndex())

    if receiver:
        for i in range(9):
            route='发送方　'+'─'*i+'◆'+'─'*(8-i)+'　接收方'
            frames.append((85,route,partial(select,0)))

    def fold(raw,total,pos):
        w.step_text.setText(f'高位进位　<b style="color:#ba540b">1</b>　回卷到最低位<br>'
                            f'<code>{raw&65535:016b}<br>'
                            f'<b style="color:#ba540b">{"&nbsp;"*(pos*15//6)}1</b></code>'
                            + (f'　＝　<b>0x{total:04X}</b>' if pos==6 else ''))

    for i,(_,_,raw,total) in enumerate(steps):
        frames.append((700,f'第 {i+1} / {len(steps)} 组',partial(select,i)))
        if raw>>16:
            for pos in range(7):
                frames.append((480 if pos==6 else 75,'进位回卷',partial(fold,raw,total,pos)))

    def invert(n):
        src=f'{total:016b}'
        dst=f'{total^65535:016b}'
        w.step_text.setText(f'<code>回卷和　{src}<br>取　反　<b style="color:#0864cd">{dst[:n]}</b>'
                            f'{src[n:]}</code>　{n} / 16 位')

    for n in range(1,17):
        frames.append((95,'按位取反',partial(invert,n)))
    verdict=('✓ 校验通过' if total==65535 else '✕ 校验失败') if receiver else '计算结果'
    final=partial(select,len(steps)-1)
    frames.append((1450,f'{verdict}　0x{total^65535:04X}',final))
    if not receiver and w.mode.currentIndex()==0:
        for i in range(9):
            route='发送方　'+'─'*i+'◆'+'─'*(8-i)+'　接收方'
            frames.append((85,route,final))
    return frames,final


def build(w):
    cells=w.map.cells
    styles=[cell.styleSheet() for cell in cells]
    stages=[('版本、服务与长度',range(5)),('标识与分片',range(5,8)),
            ('TTL 与协议',[8,9]),('源地址与目的地址',[11,12])]
    if not cells[13].isHidden():
        stages.append(('选项及填充',[13]))
    stages.append(('写入首部校验和',[10]))
    seen=set()

    def show(active):
        seen.update(active)
        for i,cell in enumerate(cells):
            extra=''
            if i not in seen:
                extra=';background:#f1f5fa;color:transparent'
            elif i in active:
                extra=';background:#0864cd;color:white'
            elif i==10:
                extra=';background:#cef5e6;color:#006855'
            cell.setStyleSheet(styles[i]+extra)
        w.preview.setVisible(False)

    def restore():
        for cell,style in zip(cells,styles):
            cell.setStyleSheet(style)
        w.preview.show()

    def payload():
        show([])
        w.preview.show()
        reveal(w.preview)

    frames=[(900,title,partial(show,indices)) for title,indices in stages]
    frames.append((1200,'拼接载荷，封装完成',payload))
    return frames,restore


def parse(w):
    frames=[]
    def select(i):
        w.fields.setCurrentCell(i,0)
        w.highlight(i)

    for i,(name,_,a,b) in enumerate(w.decoded):
        if b>a:
            frames.append((780,f'{name}　偏移 {a}–{b-1}',partial(select,i)))
    return frames,frames[-1][2]


def subnet(w):
    i=w.network.currentRow()
    addr=w.network.item(i,3).text()
    network=w.network.item(i,1).text()
    prefix=int(network.split('/')[1])
    ip=''.join(f'{int(v):08b}' for v in addr.split('.'))
    mask='1'*prefix+'0'*(32-prefix)
    result=''.join(str(int(x)&int(y)) for x,y in zip(ip,mask))
    original=w.bits.text()

    def draw(n):
        def line(s,limit):
            out=[]
            for k,digit in enumerate(s):
                if k and k%8==0:
                    out.append(' ')
                color='#165ac8' if k<prefix else '#09846a'
                if k==n-1:
                    color='#bc5200'
                out.append(f'<span style="color:{color}">{digit if k<limit else "·"}</span>')
            return ''.join(out)
        w.bits.setText(f'<b>{addr}/{prefix}</b>　网络位 {prefix} 位　主机位 {32-prefix} 位'
                       f'<pre style="font:bold 11pt Consolas">IP     {line(ip,32)}<br>'
                       f'Mask   {line(mask,32)}<br>AND    {line(result,n)}</pre>'
                       +(f'<b>所属子网　{network}</b>' if n==32 else ''))

    frames=[(130 if n<32 else 1500,f'按位与　{n} / 32',partial(draw,n)) for n in range(33)]
    return frames,partial(w.bits.setText,original)
