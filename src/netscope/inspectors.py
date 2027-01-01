"""只读数据视图。按需绘制可见行，避免为每个数据包创建一组控件。"""
from datetime import datetime
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QTableView,QHeaderView,QLineEdit,
                               QGridLayout,QLabel,QAbstractItemView)
from .dropdown import OutlineCombo
from .widgets import btn,label,row
from .motion import tween
from . import core,owners
from .widgets import table,fill

class Model(QAbstractTableModel):
    def columnCount(self,parent=QModelIndex()):
        return len(self.titles)

    def headerData(self,section,orient,role):
        if role==Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)
        if role==Qt.DisplayRole and orient==Qt.Horizontal:
            return self.titles[section]


def view(model,height):
    t=QTableView()
    t.setModel(model)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.verticalHeader().hide()
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    t.setMinimumHeight(height)
    return t


class Packets(Model):
    titles=('序号','本地时间','方向','源 IP : 端口','目的 IP : 端口','协议','长度 / B','本机进程','PID')

    def __init__(self):
        super().__init__()
        self.records=[]
        self.fresh=None
        self.owners=[]
        self.query=""
        self.exact=False
        self.match=[]
        self.rule=(0,None,None)

    def rowCount(self,parent=QModelIndex()):
        return len(self.match)

    def data(self,index,role):
        if role==Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)
        if not index.isValid():
            return
        i=self.match[index.row()]
        t,d=self.records[i]
        col=index.column()
        o=self.owners[i]
        if role==Qt.BackgroundRole and self.fresh is not None and i>=self.fresh:
            return QColor(70,185,223,self.alpha)
        if role==Qt.ToolTipRole:
            return f'{o.endpoint(True)} ({o.tag(True)}) → {o.endpoint(False)} ({o.tag(False)})\n{o.name}  ·  PID {o.pid or "—"}  ·  {o.reason}'
        if role==Qt.ForegroundRole and col==2:
            return QColor({'上传':'#0a8467','下载':'#175cc8'}.get(o.direction,'#62718b'))
        if role==Qt.ForegroundRole and col==5:
            return QColor({6:'#1951bb',17:'#00816e',1:'#ae5615'}.get(d[9],'#533280'))
        if role==Qt.DisplayRole:
            if col==0: return str(i+1)
            if col==1: return datetime.fromtimestamp(t//1000000).strftime('%H:%M:%S')+f'.{t%1000000//1000:03}'
            if col==2: return o.direction
            if col==3: return o.endpoint(True)
            if col==4: return o.endpoint(False)
            if col==7: return o.name
            if col==8: return str(o.pid or '—')
            if col==5: return core.PROTOS.get(d[9],str(d[9]))
            n=int.from_bytes(d[2:4],'big')
            return str(n) if n==len(d) else f'{len(d)}/{n}'

    def matches(self,i,d):
        o=self.owners[i]
        if self.query:
            if self.exact and self.query!=o.name.casefold(): return False
            if self.query.isdecimal() and self.query!=str(o.pid or ''): return False
            if not self.query.isdecimal() and self.query not in o.name.casefold(): return False
        direction,ip,proto=self.rule
        if proto is not None and d[9]!=proto:
            return False
        return (ip is None or (direction!=2 and d[12:16]==ip)
                or (direction!=1 and d[16:20]==ip))

    def apply(self,rule,clear=False,query="",exact=False):
        self.beginResetModel()
        if clear:
            self.records.clear()
            self.owners.clear()
        self.query=query.casefold()
        self.exact=exact
        self.rule=rule
        self.match=[i for i,(_,d) in enumerate(self.records) if self.matches(i,d)]
        self.endResetModel()

    def append_batch(self,batch,attributions):
        start=len(self.records)
        self.records.extend(batch)
        self.owners.extend(attributions)
        added=[i for i,(_,d) in enumerate(batch,start) if self.matches(i,d)]
        if added:
            self.beginInsertRows(QModelIndex(),len(self.match),len(self.match)+len(added)-1)
            self.match.extend(added)
            self.endInsertRows()


class PacketPane(QWidget):
    def __init__(self,open_packet):
        super().__init__()
        self.open_packet=open_packet
        self.model=Packets()
        layout=QVBoxLayout(self)
        self.which=OutlineCombo()
        self.which.addItems(['源或目的','仅源 IP','仅目的 IP'])
        self.addr=QLineEdit()
        self.addr.setPlaceholderText('IPv4 地址，留空不限')
        self.protocol=OutlineCombo()
        self.protocol.setEditable(True)
        self.protocol.setInsertPolicy(OutlineCombo.NoInsert)
        self.protocol.addItems(['全部协议',*core.PROTOS.values()])
        self.protocol.setToolTip('选择协议或输入 0～255 的协议号')
        self.search=QLineEdit()
        self.search.setPlaceholderText('进程名或 PID')
        self.search.returnPressed.connect(self.filter)
        row(layout,self.which,self.addr,self.protocol,self.search,btn('筛选',self.filter,'primary'),btn('重置',self.reset))
        self.addr.returnPressed.connect(self.filter)
        self.protocol.lineEdit().returnPressed.connect(self.filter)
        self.count=label('','muted')
        layout.addWidget(self.count)
        self.grid=view(self.model,192)
        self.flash=tween(self,self.tint,300)
        head=self.grid.horizontalHeader()
        head.setMinimumSectionSize(48)
        head.setSectionResizeMode(QHeaderView.Interactive)
        for col,width in enumerate([52,110,55,160,160,59,74,135,61]):
            head.setSectionResizeMode(col,QHeaderView.Interactive)
            head.resizeSection(col,width)
        head.moveSection(head.visualIndex(7),1)
        head.moveSection(head.visualIndex(8),2)
        head.moveSection(head.visualIndex(1),8)
        head.setSectionsMovable(True)
        layout.addWidget(self.grid)
        self.detail=label('','muted')
        self.detail.setTextFormat(Qt.PlainText)
        self.open_btn=btn('解析选中包  →',self.open,'primary')
        row(layout,self.detail,self.open_btn).setStretch(0,1)
        self.grid.selectionModel().currentRowChanged.connect(self.select)
        self.grid.doubleClicked.connect(self.open)
        self.reset()

    def reset(self,clear=False):
        self.addr.clear()
        self.search.clear()
        self.protocol.setCurrentIndex(0)
        self.which.setCurrentIndex(0)
        self.model.apply((0,None,None),clear)
        self.after_filter()

    def filter(self,exact=False):
        addr=self.addr.text().strip()
        p=self.protocol.currentText().strip().upper()
        values={v:k for k,v in core.PROTOS.items()}
        if p in ('','全部协议'):
            p=None
        elif p in values:
            p=values[p]
        elif p.isdecimal() and len(p)<=3 and int(p)<=255:
            p=int(p)
        else:
            raise ValueError('请选择协议名称或输入 0～255 的协议号。')
        self.model.apply((self.which.currentIndex(),core.ip(addr) if addr else None,p),query=self.search.text().strip(),exact=exact)
        self.after_filter()

    def after_filter(self):
        self.selected=None
        self.open_btn.setEnabled(False)
        self.detail.setText('请单击数据包查看首部摘要，双击进入完整解析。')
        self.update_count()
        if self.model.match:
            self.grid.setCurrentIndex(self.model.index(0,0))

    def update_count(self):
        self.count.setText(f'显示 {len(self.model.match):,} / {len(self.model.records):,} 包    ·    筛选仅影响列表，统计和导出保留全部记录')

    def tint(self,t):
        self.model.alpha=round(68*(1-t))
        if t>=1:
            self.model.fresh=None
        self.grid.viewport().update()

    def append_batch(self,batch,attributions=None):
        if batch and self.grid.isVisible():
            self.flash.stop()
            self.model.fresh=len(self.model.records)
            self.tint(0)
            self.flash.start()
        if attributions is None:
            offline=owners.Snapshot(offline=True)
            attributions=[offline.lookup(d) for _,d in batch]
        self.model.append_batch(batch,attributions)
        self.update_count()
        if self.selected is None and self.model.match:
            self.grid.setCurrentIndex(self.model.index(0,0))

    def select(self,index,*_):
        if not index.isValid():
            return
        i=self.model.match[index.row()]
        _,d=self.model.records[i]
        self.selected=d
        frag=int.from_bytes(d[6:8],'big')
        h=core.header(d)
        o=self.model.owners[i]
        self.detail.setText(f'#{i+1}   {o.endpoint(True)}（{o.tag(True)}）→ {o.endpoint(False)}（{o.tag(False)}）\n'
                            f'{o.name}    PID {o.pid or "—"}    {o.reason}    TTL {d[8]}    首部 {len(h)} B\n'
                            f'ID {int.from_bytes(d[4:6],"big")}    DF {frag>>14&1}    MF {frag>>13&1}    偏移 {frag&8191}    '
                            +('校验未通过' if core.checksum(h) else '校验通过'))
        self.open_btn.setEnabled(True)

    def open(self,*_):
        if self.selected:
            self.open_packet(self.selected)


class Words(Model):
    titles=('组','字段','二进制 · 16 位','十六进制','进位','回卷后')
    names=('版本 / IHL / 服务','总长度','标识','标志 / 片偏移','TTL / 协议','校验和置零',
           '源地址 · 高','源地址 · 低','目的地址 · 高','目的地址 · 低')

    def __init__(self):
        super().__init__()
        self.steps=[]

    def load(self,steps,ipv4=True,received=False):
        self.beginResetModel()
        self.steps=steps
        self.ipv4=ipv4
        self.received=received
        self.endResetModel()

    def rowCount(self,parent=QModelIndex()):
        return len(self.steps)

    def data(self,index,role):
        if role==Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)
        if not index.isValid():
            return
        i=index.row()
        before,w,raw,total=self.steps[i]
        if role==Qt.ForegroundRole and raw>>16 and index.column()==4:
            return QColor('#c5550c')
        if role==Qt.DisplayRole:
            name=(self.names[i] if i<10 else '可选字段') if self.ipv4 else '数据'
            if i==5 and self.received:
                name='收到的校验和'
            return (str(i+1),name,f'{w>>8:08b} {w&255:08b}',f'{w:04X}',str(raw>>16),f'{total:04X}')[index.column()]


class ByteModel(Model):
    titles=('偏移',*[f'{k:02X}' for k in range(16)],'ASCII')

    def __init__(self):
        super().__init__()
        self.buf=b''
        self.span=(0,0)

    def load(self,d):
        self.beginResetModel()
        self.buf=d
        self.span=(0,0)
        self.endResetModel()

    def rowCount(self,parent=QModelIndex()):
        return (len(self.buf)+15)//16

    def data(self,index,role):
        if role==Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)
        if not index.isValid():
            return
        i=index.row()*16
        col=index.column()
        pos=i+col-1
        if role==Qt.BackgroundRole:
            a,b=self.span
            if (1<=col<=16 and a<=pos<b) or (col==17 and a<i+16 and b>i):
                return getattr(self,'highlight_color',QColor('#b6e8de'))
        if role==Qt.DisplayRole:
            if col==0: return f'{i:04X}'
            if col==17: return ''.join(chr(x) if 32<=x<127 else '.' for x in self.buf[i:i+16])
            if pos<len(self.buf): return f'{self.buf[pos]:02X}'


class BytesView(QTableView):
    picked=Signal(int)

    def __init__(self):
        super().__init__()
        self.source=ByteModel()
        self.pulse=tween(self,self.highlight_color,240)
        self.setModel(self.source)
        self.setStyleSheet('QTableView {font:10pt Consolas; gridline-color:#e8eff8;}')
        self.verticalHeader().hide()
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setMinimumHeight(132)
        self.setMaximumHeight(168)
        head=self.horizontalHeader()
        head.setMinimumSectionSize(25)
        head.setSectionResizeMode(QHeaderView.Stretch)
        for col,w in [(0,58),(17,150)]:
            head.setSectionResizeMode(col,QHeaderView.Fixed)
            head.resizeSection(col,w)
        self.clicked.connect(self.pick)

    def pick(self,index):
        offset=index.row()*16+index.column()-1
        if 1<=index.column()<=16 and offset<len(self.source.buf):
            self.picked.emit(offset)

    def highlight_color(self,t):
        self.source.highlight_color=QColor(round(115+67*t),round(193+39*t),round(255-33*t))
        self.viewport().update()

    def mark(self,a,b):
        if self.isVisible():
            self.pulse.stop()
            self.pulse.start()
        self.source.span=a,b
        self.scrollTo(self.source.index(a//16,a%16+1))
        self.viewport().update()


class HeaderMap(QWidget):
    """每行 32 位，字段宽度由实际位数确定。"""
    def __init__(self):
        super().__init__()
        self.grid=QGridLayout(self)
        self.grid.setContentsMargins(0,0,0,0)
        self.grid.setSpacing(2)
        for i in range(32):
            self.grid.setColumnStretch(i,1)
            x=label(str(i))
            x.setAlignment(Qt.AlignCenter)
            x.setStyleSheet('font: 9pt Consolas;color:#637891')
            self.grid.addWidget(x,0,i)
        self.cells=[]
        for r,line in enumerate([[4,4,6,2,16],[16,3,13],[8,8,16],[32],[32],[32]],1):
            col=0
            for k,n in enumerate(line):
                cell=QLabel()
                cell.setAlignment(Qt.AlignCenter)
                cell.setMinimumHeight(32)
                cell.setStyleSheet('font: 10pt "Microsoft YaHei UI";border-radius:4px;color:#183969;background:'+
                                   ['#e3edff','#d4f4ed','#f1e9ff','#ffefce','#d8effc'][(r+k)%5])
                self.grid.addWidget(cell,r,col,1,n)
                self.cells.append(cell)
                col+=n

    def display(self,d):
        h=core.header(d)
        flags=int.from_bytes(h[6:8],'big')
        texts=['版本 4',f'IHL {len(h)//4}',f'DSCP {h[1]>>2}',f'{h[1]&3}',
               f'总长度 {int.from_bytes(h[2:4],"big")} B',f'标识 {int.from_bytes(h[4:6],"big")}',
               f'{flags>>13:03b}',f'片偏移 {flags&8191} × 8 B',f'TTL {h[8]}',f'协议 {h[9]}',
               '首部校验和  0x'+h[10:12].hex().upper(),'源 IP   '+core.dotted(h[12:16]),
               '目的 IP   '+core.dotted(h[16:20]),f'选项与填充   {len(h)-20} B']
        for cell,text in zip(self.cells,texts):
            cell.setText(text)
        self.cells[3].setToolTip('ECN · 显式拥塞通知')
        self.cells[6].setToolTip('标志位 · 保留位、DF、MF')
        self.cells[-1].setVisible(len(h)>20)


class Applications(QWidget):
    """每个进程名合并其不同 PID，同一包只计一次。"""
    def __init__(self,show_process):
        super().__init__()
        self.show_process=show_process
        layout=QVBoxLayout(self)
        self.status=label('','muted')
        layout.addWidget(self.status)
        self.grid=table(['应用 / 进程','PID','包数','上传','下载','总流量','占比'],219)
        self.grid.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        layout.addWidget(self.grid)
        self.note=label('双击应用可查看相关包。代理流量归属于本机代理进程。UDP 按本地端口推断。','muted')
        layout.addWidget(self.note)
        self.grid.cellDoubleClicked.connect(self.drill)
        self.clear(False)

    def clear(self,offline):
        self.totals={}
        self.total=0
        self.known=0
        self.offline=offline
        self.grid.setRowCount(0)
        self.status.setText('离线 PCAP 不包含进程和本机身份，请切换到数据包列表查看端口。' if offline
                            else '实时采集时自动匹配本机连接，未能确认的流量归入未知。')

    @staticmethod
    def size(n):
        for unit in ('B','KiB','MiB'):
            if n<1024: return f'{n:g} {unit}' if unit=='B' else f'{n:.1f} {unit}'
            n/=1024

    def add(self,batch,attributions,local,error):
        if self.offline: return
        for (_,d),o in zip(batch,attributions):
            count=self.totals.setdefault(o.name,[set(),0,0,0,0])
            if o.pid:
                count[0].add(o.pid)
            count[1]+=1
            if o.direction=='上传': count[2]+=len(d)
            if o.direction=='下载': count[3]+=len(d)
            count[4]+=len(d)
            self.total+=len(d)
            if o.name!='未知':
                self.known+=len(d)
        share=self.known/self.total if self.total else 0
        self.status.setText(f'已关联应用 {share:.1%}（按字节）   ·   '+(error or '接口地址  '+(local or '未识别')))
        current=self.grid.currentRow()
        selected=self.grid.item(current,0).text() if current>=0 else None
        rows=[]
        for name,(pids,n,up,down,total) in sorted(self.totals.items(),key=lambda item:-item[1][4]):
            ids=', '.join(str(i) for i in sorted(pids)) or '—'
            rows.append((name,ids,n,self.size(up),self.size(down),self.size(total),f'{total/self.total:.1%}'))
        fill(self.grid,rows)
        for i,r in enumerate(rows):
            self.grid.item(i,1).setToolTip(r[1])
            if r[0]==selected:
                self.grid.selectRow(i)

    def drill(self,row,col):
        self.show_process(self.grid.item(row,0).text())
