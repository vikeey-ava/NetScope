import sys,csv,sqlite3,traceback
from threading import Event
from pathlib import Path
from time import monotonic
from PySide6.QtCore import QThread,Signal,QStandardPaths,QTimer
from PySide6.QtGui import QTextCursor,QTextCharFormat,QColor,QIcon
from PySide6.QtWidgets import (QMainWindow,QApplication,QWidget,QStackedWidget,QScrollArea,
    QLineEdit,QComboBox,QPlainTextEdit,QTextBrowser,QSpinBox,QFileDialog,QMessageBox,QDialog,
    QGridLayout,QSizePolicy)
from .widgets import *
from . import owners
from .inspectors import Applications, PacketPane, BytesView, Words, HeaderMap, view
from PySide6.QtWidgets import QTabWidget,QCheckBox,QCompleter
from PySide6.QtGui import QShortcut,QKeySequence
from . import core,capture


def edit(text='',height=90,readonly=False):
    w=QPlainTextEdit()
    w.setPlainText(text)
    w.setReadOnly(readonly)
    w.setFixedHeight(height)
    return w


def combo(*items):
    w=QComboBox()
    w.addItems(items)
    return w


def spin(lo,hi,n):
    w=QSpinBox()
    w.setRange(lo,hi)
    w.setValue(n)
    return w


def choose(parent,save=False,pattern='所有文件 (*)',name=''):
    fn=QFileDialog.getSaveFileName if save else QFileDialog.getOpenFileName
    s=fn(parent,'保存文件' if save else '打开文件',name,pattern)[0]
    return Path(s) if s else None


class Job(QThread):
    update_stats=Signal(object)

    def __init__(self,path,device,seconds):
        super().__init__()
        self.path,self.device,self.seconds=path,device,seconds
        self.stats=capture.Stats()
        self.stop_event=Event()
        self.last=0
        self.sent=0
        self.sampler=None
        self.error=''

    def collect(self,t,d):
        if not self.stats.add(t,d):
            self.stop_event.set()
        if monotonic()-self.last>.35:
            self.last=monotonic()
            self.publish()

    def publish(self):
        s=self.stats
        end=max(s.series,default=0)
        line=[s.series[k] for k in range(max(min(s.series,default=0),end-59),end+1)] if s.series else []
        snapshot=self.sampler.snapshot if self.sampler else owners.Snapshot(offline=True)
        self.update_stats.emit((len(s.records),s.size,len(s.sources),s.sources.most_common(100),
                                s.protocols.most_common(),line,s.records[self.sent:],snapshot))
        self.sent=len(s.records)

    def run(self):
        try:
            if self.path:
                for t,d in capture.offline(self.path,self.stop_event):
                    self.collect(t,d)
            else:
                with owners.Sampler() as self.sampler:
                    capture.live(self.device,self.seconds,self.stop_event,self.collect)
        except Exception as exc:
            self.error=str(exc)
        finally:
            self.publish()


class Window(QMainWindow):
    names=['实验概览','校验和计算','数据包封装','IPv4 解析','流量监控','子网计算']
    def __init__(self,test=False):
        super().__init__()
        self.setWindowTitle('NetScope   /   IP 网络分析工具')
        self.setWindowIcon(QIcon(str(Path(__file__).with_name('netscope.ico'))))
        self.setMinimumSize(920,640)
        screen=QApplication.primaryScreen().availableGeometry()
        self.resize(min(1160,screen.width()-36),min(930,screen.height()-56))
        root=Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
        root.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(':memory:' if test else root/'history.db')
        self.db.execute('CREATE TABLE IF NOT EXISTS history (ts TEXT, tool TEXT, result TEXT)')
        self.job=None
        self.stats=capture.Stats()
        self.output=None
        shell=QWidget()
        self.setCentralWidget(shell)
        root_layout=QVBoxLayout(shell)
        root_layout.setContentsMargins(0,0,0,0)
        root_layout.setSpacing(0)
        top=box(root_layout,'top',True)
        top.setContentsMargins(18,8,14,8)
        top.setSpacing(10)
        mark=QLabel()
        mark.setPixmap(glyph(8,'white').pixmap(26,26))
        top.addWidget(mark)
        top.addWidget(label('NetScope','logo'))
        top.addStretch()
        self.search=QLineEdit()
        self.search.setObjectName('search')
        self.search.setPlaceholderText('搜索工具或页面                              Ctrl + K')
        self.search.setMinimumWidth(310)
        self.search.setMaximumWidth(420)
        self.search.setClearButtonEnabled(True)
        self.search.addAction(glyph(9,'white'),QLineEdit.LeadingPosition)
        self.destinations={name:(lambda i=i:self.go(i)) for i,name in enumerate(self.names)}
        self.destinations.update({'计算历史':self.history,'打开 PCAP':self.import_file})
        for i,text in enumerate(['流量统计','数据包列表','应用流量']):
            self.destinations[text]=lambda i=i:self.monitor_tab(i)
        self.finder=QCompleter(list(self.destinations),self)
        self.finder.setFilterMode(Qt.MatchContains)
        self.finder.setCaseSensitivity(Qt.CaseInsensitive)
        self.search.setCompleter(self.finder)
        self.finder.activated[str].connect(self.open_tool)
        self.search.returnPressed.connect(lambda:self.open_tool(self.search.text()))
        self.quick=QShortcut(QKeySequence('Ctrl+K'),self)
        self.quick.activated.connect(self.focus_search)
        top.addWidget(self.search,1)
        top.addStretch()
        history=btn('  计算历史',self.history,'topAction')
        history.setIcon(glyph(7,'white'))
        history.setIconSize(QSize(19,19))
        top.addWidget(history)
        outer=QHBoxLayout()
        root_layout.addLayout(outer,1)
        outer.setSpacing(0)
        side=box(outer,'side')
        side.parentWidget().setFixedWidth(190)
        side.setContentsMargins(10,18,10,14)
        side.setSpacing(5)
        self.stack=QStackedWidget()
        outer.addWidget(self.stack,1)
        self.nav=[]
        for i,title in enumerate(self.names):
            if i in (1,4):
                side.addSpacing(14)
                side.addWidget(label('   '+('报文工具' if i==1 else '网络工具'),'brand'))
                side.addSpacing(2)
            b=btn('   '+title,lambda i=i:self.go(i),'nav')
            b.setIcon(glyph(i))
            b.setIconSize(QSize(20,20))
            b.setCheckable(True)
            self.nav.append(b)
            side.addWidget(b)
        side.addStretch()
        side.addWidget(label('   IPv4    /    v2.1.0','brand'))
        for i,make in enumerate([self.home,self.check_page,self.build_page,self.parse_page,self.monitor_page,self.net_page]):
            area=QScrollArea()
            area.setWidgetResizable(True)
            body=QWidget()
            body.setObjectName('page')
            area.setWidget(body)
            self.stack.addWidget(area)
            layout=QVBoxLayout(body)
            layout.setContentsMargins(28,22,28,20)
            layout.setSpacing(16)
            if i==0:
                row(layout,label(self.names[i],'title'),None,btn('打开 PCAP',self.import_file,'primary'))
            else:
                layout.addWidget(label(self.names[i],'title'))
            make(layout)
            layout.addStretch()
        self.go(0)
        self.statusBar().showMessage('就绪   ·   原始数据包仅在手动保存时写入磁盘')

    def monitor_tab(self,i):
        self.go(4)
        self.tabs.setCurrentIndex(i)

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()
        self.finder.setCompletionPrefix('')
        self.finder.complete()

    def open_tool(self,text):
        if not self.search.text() and not self.search.hasFocus():
            return
        name=text.strip()
        if not name:
            return
        match=next((k for k in self.destinations if name.casefold() in k.casefold()),None)
        if match:
            self.search.clear()
            self.search.clearFocus()
            self.finder.popup().hide()
            self.destinations[match]()
        else:
            self.statusBar().showMessage('未找到匹配的工具',3000)

    def go(self,n):
        self.stack.setCurrentIndex(n)
        for i,b in enumerate(self.nav):
            b.setChecked(i==n)
            b.setIcon(glyph(i,"#0864cd" if i==n else "#46596e"))

    def record(self,name,result):
        with self.db:
            self.db.execute("INSERT INTO history VALUES(datetime('now','localtime'),?,?)",(name,str(result)))
            self.db.execute('DELETE FROM history WHERE rowid NOT IN (SELECT rowid FROM history ORDER BY rowid DESC LIMIT 200)')
        self.statusBar().showMessage(name+'   ·   已完成')

    def history(self):
        dialog=QDialog(self)
        dialog.setWindowTitle('本地计算历史 · 最近 200 条')
        dialog.resize(800,440)
        layout=QVBoxLayout(dialog)
        t=table(['本地时间','功能','结果摘要'],320)
        fill(t,self.db.execute('SELECT * FROM history ORDER BY rowid DESC').fetchall())
        layout.addWidget(t)
        def clear():
            if QMessageBox.question(dialog,'清空记录','确定删除全部本地计算历史？')==QMessageBox.Yes:
                with self.db:
                    self.db.execute('DELETE FROM history')
                t.setRowCount(0)
        row(layout,None,btn('清空历史',clear),btn('关闭',dialog.accept))
        dialog.exec()

    def home(self,l):
        l.addWidget(label('快速访问','heading'))
        grid=QGridLayout()
        grid.setSpacing(14)
        l.addLayout(grid)
        for i,(title,desc) in enumerate(zip(self.names[1:]+['报文联动演示'],
            ['分步查看 16 位反码求和','生成 IPv4 包或 802.3 帧','对照报文字段与原始字节','查看数据包、进程和流量','计算网络地址和主机范围','打开示例并验证首部校验和'])):
            card=QFrame()
            card.setObjectName('card')
            c=QVBoxLayout(card)
            c.setContentsMargins(14,15,14,17)
            c.setSpacing(7)
            link=btn('  '+title,lambda i=i:self.go(i+1) if i<5 else self.show_packet(core.build(
                '192.0.2.1','198.51.100.8',b'NetScope')),'link')
            link.setIcon(glyph(i+1,'#0969da'))
            link.setIconSize(QSize(22,22))
            c.addWidget(link)
            c.addWidget(label('  '+desc,'muted'))
            grid.addWidget(card,i//3,i%3)
            grid.setColumnStretch(i%3,1)
        l.addSpacing(6)
        status=box(l)
        self.summary=label('尚未开始采集','metric')
        row(status,label('最近一次流量统计','heading'),None,btn('进入流量监控',lambda:self.go(4)))
        status.addWidget(self.summary)
        self.origin=label('支持本机网卡和经典 PCAP 文件','muted')
        status.addWidget(self.origin)

    def check_page(self,l):
        c=box(l)
        self.mode=combo('IPv4 首部 · 计算并验证','任意数据 · 反码求和')
        row(c,'计算模式',self.mode,None,btn('导入二进制',lambda:self.load_hex(self.hexin)))
        self.hexin=edit(core.SAMPLE,68)
        c.addWidget(self.hexin)
        self.verdict=label('输入十六进制字节，按空格或换行分隔。','muted')
        row(c,btn('计算校验和',self.check,'primary'),btn('载入示例',lambda:self.hexin.setPlainText(core.SAMPLE)),self.verdict)
        self.words=Words()
        self.word_table=view(self.words,205)
        head=self.word_table.horizontalHeader()
        for k,width in [(0,52),(2,186),(4,60)]:
            head.setSectionResizeMode(k,QHeaderView.Fixed)
            head.resizeSection(k,width)
        self.word_table.selectionModel().currentRowChanged.connect(self.describe_step)
        self.prev_btn=btn('上一步',lambda:self.move_step(-1))
        self.next_btn=btn('下一步',lambda:self.move_step(1))
        self.first_btn=btn('从头演示',lambda:self.move_step(0))
        row(c,label('16 位分组','heading'),None,self.first_btn,self.prev_btn,self.next_btn)
        c.addWidget(self.word_table)
        self.step_text=label('','muted')
        self.step_text.setStyleSheet('background:#eef5ff;color:#254167;border-radius:7px;padding:10px;font-size:11pt')
        c.addWidget(self.step_text)
        self.step_text.setMinimumHeight(68)
        self.reset_check()
        self.hexin.textChanged.connect(self.reset_check)
        self.mode.currentIndexChanged.connect(self.reset_check)

    def reset_check(self):
        self.words.load([])
        self.step_text.setText('首部校验时会先将校验和字段置零。通用数据为奇数字节时在末尾补零。')
        for b in (self.first_btn,self.prev_btn,self.next_btn):
            b.setEnabled(False)
        self.verdict.setText('等待计算')

    def load_hex(self,w):
        p=choose(self)
        if p:
            if p.stat().st_size>65535:
                raise ValueError('界面最多导入 65535 字节，更大的文件请用命令行。')
            w.setPlainText(p.read_bytes().hex(' ').upper())

    def check(self):
        d=bytes.fromhex(self.hexin.toPlainText())
        if not d:
            raise ValueError('请输入数据。')
        verdict=''
        if self.mode.currentIndex()==0:
            d=core.header(d)
            verdict='原首部校验失败' if core.checksum(d) else '原首部校验通过'
            d=d[:10]+b'\0\0'+d[12:]
        steps=[]
        n=core.checksum(d,steps)
        self.words.load(steps,self.mode.currentIndex()==0)
        self.first_btn.setEnabled(True)
        self.move_step(0)
        result=f'0x{n:04X}    {verdict}'
        self.verdict.setText(result)
        self.verdict.setStyleSheet('font-weight:bold;color:'+('#bd3a49' if '失败' in result else '#087671'))
        self.record('校验和',result)

    def move_step(self,delta):
        i=self.word_table.currentIndex().row()+delta if delta else 0
        self.word_table.setCurrentIndex(self.words.index(i,0))

    def describe_step(self,index,*args):
        if not index.isValid():
            return
        i=index.row()
        before,w,raw,total=self.words.steps[i]
        last=i==len(self.words.steps)-1
        self.prev_btn.setEnabled(i>0)
        self.next_btn.setEnabled(not last)
        carry=raw>>16
        text=(f'第 {i+1} / {len(self.words.steps)} 组　　{before:04X} + {w:04X} = {raw:05X}　　'
              f'高位进位 <b style="color:#bb530f">{carry}</b>，低 16 位 {raw&65535:04X} + {carry} = <b>{total:04X}</b>'
              f'<br><code>{before:016b} + {w:016b} = {carry} | {raw&65535:016b}</code>')
        if last:
            text+=f'<br>按位取反　~{total:04X} = <b>0x{total^65535:04X}</b>　<code>{total^65535:016b}</code>'
        self.step_text.setText(text)

    def build_page(self,l):
        c=box(l)
        self.kind=combo('IPv4 数据包','IEEE 802.3 帧')
        self.encoding=combo('UTF-8 文本','十六进制')
        row(c,self.kind,self.encoding,None,btn('导入二进制',self.load_payload))
        self.addr=QStackedWidget()
        self.addr.setFixedHeight(58)
        c.addWidget(self.addr)
        self.src,self.dst=QLineEdit('192.0.2.1'),QLineEdit('198.51.100.8')
        self.mac1,self.mac2=QLineEdit('02:00:00:00:00:01'),QLineEdit('02:00:00:00:00:02')
        self.ttl,self.proto=spin(1,255,64),spin(0,255,253)
        for items in [('源 IP',self.src,'目的 IP',self.dst,'TTL',self.ttl,'协议号',self.proto),('源 MAC',self.mac1,'目的 MAC',self.mac2)]:
            page=QWidget()
            row(QVBoxLayout(page),*items)
            self.addr.addWidget(page)
        self.kind.currentIndexChanged.connect(self.addr.setCurrentIndex)
        self.advanced=QCheckBox('高级首部配置   ·   标识、分片、DSCP / ECN 和选项')
        c.addWidget(self.advanced)
        self.options_panel=QWidget()
        adv=QVBoxLayout(self.options_panel)
        adv.setContentsMargins(0,0,0,0)
        self.ident=spin(0,65535,1)
        self.dscp=spin(0,63,0)
        self.ecn=spin(0,3,0)
        self.offset=spin(0,8191,0)
        self.df=QCheckBox('DF 禁止分片')
        self.df.setChecked(True)
        self.mf=QCheckBox('MF 后续有片')
        self.opts=QLineEdit()
        self.opts.setPlaceholderText('十六进制，最多 40 B，自动补零对齐到 4 B，例如 01 01 00')
        row(adv,'标识',self.ident,'DSCP',self.dscp,'ECN',self.ecn,'片偏移 × 8 B',self.offset)
        row(adv,self.df,self.mf,'选项',self.opts)
        c.addWidget(self.options_panel)
        self.advanced.toggled.connect(self.invalidate)
        self.payload=edit('Hello, NetScope!',70)
        c.addWidget(self.payload)
        self.send=btn('送去解析  →',lambda:self.show_packet(self.output))
        self.save_btn=btn('保存二进制',self.save_packet)
        row(c,btn('生成报文',self.make_packet,'primary'),self.save_btn,self.send,None)
        self.build_info=label('协议号 253 用于实验。载荷按输入原样封装，不自动添加传输层首部。','muted')
        c.addWidget(self.build_info)
        self.map=HeaderMap()
        c.addWidget(self.map)
        self.preview=QTextBrowser()
        self.preview.setFixedHeight(150)
        c.addWidget(self.preview)
        for s in [self.kind.currentIndexChanged,self.encoding.currentIndexChanged,self.ttl.valueChanged,self.proto.valueChanged,
                  self.ident.valueChanged,self.dscp.valueChanged,self.ecn.valueChanged,self.offset.valueChanged,
                  self.df.toggled,self.mf.toggled,self.opts.textChanged,self.payload.textChanged,*[w.textChanged for w in (self.src,self.dst,self.mac1,self.mac2)]]:
            s.connect(self.invalidate)
        self.invalidate()

    def invalidate(self):
        self.output=None
        self.advanced.setVisible(not self.kind.currentIndex())
        self.options_panel.setVisible(not self.kind.currentIndex() and self.advanced.isChecked())
        self.map.hide()
        self.preview.clear()
        self.save_btn.setEnabled(False)
        self.send.setEnabled(False)
        self.build_info.setText('协议号 253 用于实验。载荷按输入原样封装。' if not self.kind.currentIndex() else '每帧最多 1500 字节，末帧不足 46 字节补零。')

    def load_payload(self):
        p=choose(self)
        if p:
            if p.stat().st_size>65535:
                raise ValueError('界面限制 65535 字节。较大文件请使用 framer。')
            self.encoding.setCurrentIndex(1)
            self.payload.setPlainText(p.read_bytes().hex(' '))

    def make_packet(self):
        text=self.payload.toPlainText()
        data=bytes.fromhex(text) if self.encoding.currentIndex() else text.encode()
        if len(data)>65535:
            raise ValueError('界面限制 65535 字节。')
        if self.kind.currentIndex():
            fs=list(core.frames(data,self.mac1.text(),self.mac2.text()))
            self.output=b''.join(fs)
            f=fs[0]
            parts=[('前导与定界',f[:8]),('目的 MAC',f[8:14]),('源 MAC',f[14:20]),('长度',f[20:22]),('数据与填充',f[22:-4]),('FCS',f[-4:])]
            note=f'{len(fs)} 帧  ·  预览第 1 帧'
        else:
            advanced={}
            if self.advanced.isChecked():
                advanced=dict(ident=self.ident.value(),df=self.df.isChecked(),mf=self.mf.isChecked(),
                              offset=self.offset.value(),dscp=self.dscp.value(),ecn=self.ecn.value(),
                              options=bytes.fromhex(self.opts.text()))
            f=self.output=core.build(self.src.text(),self.dst.text(),data,self.ttl.value(),self.proto.value(),**advanced)
            n=len(core.header(f))
            self.map.display(f)
            self.map.show()
            parts=[('控制字段',f[:10]),('校验和',f[10:12]),('源 IP',f[12:16]),('目的 IP',f[16:20]),('选项',f[20:n]),('载荷',f[n:])]
            note=f'首部 {n} B  ·  第 14–15 位为 ECN，标志位按 R / DF / MF 排列'
            self.send.setEnabled(True)
        self.save_btn.setEnabled(True)
        result=note+f'  ·  输出共 {len(self.output)} B'
        self.build_info.setText(result)
        self.preview.setHtml('<br>'.join(f'<b style="color:{color}">{name}</b>　{v.hex(" ").upper()}' for (name,v),color in zip(parts,['#335ec0','#008777','#7c4eba','#b25a08','#187799','#c34252'])))
        self.record('数据封装',result)

    def save_packet(self):
        path=choose(self,True,'二进制 (*.bin)','packet.bin')
        if path:
            path.write_bytes(self.output)

    def parse_page(self,l):
        c=box(l)
        self.raw=edit(core.build('192.0.2.1','198.51.100.8',b'NetScope').hex(' ').upper(),66)
        c.addWidget(self.raw)
        self.verify=btn('验证首部校验和',self.to_check)
        row(c,btn('解析 IPv4',self.parse,'primary'),btn('导入二进制',lambda:self.load_hex(self.raw)),self.verify,None)
        c.addWidget(label('点击字段或十六进制字节双向定位。重复点击同一字节可切换共用该字节的字段。','muted'))
        self.dump=BytesView()
        self.dump.picked.connect(self.pick_byte)
        c.addWidget(self.dump)
        self.fields=table(['字段','解析值','字节偏移','十六进制'],260)
        self.fields.setVerticalScrollMode(QTableWidget.ScrollPerPixel)
        c.addWidget(self.fields)
        self.fields.currentCellChanged.connect(self.highlight)
        self.raw.textChanged.connect(self.clear_fields)
        self.clear_fields()

    def clear_fields(self):
        self.last_byte=None
        self.dump.source.load(b'')
        self.fields.setRowCount(0)
        self.verify.setEnabled(False)

    def show_packet(self,d,partial=False):
        self.go(3)
        self.raw.setPlainText(d.hex(' ').upper())
        self.parse(partial)

    def parse(self,partial=False):
        d=bytes.fromhex(self.raw.toPlainText())
        self.raw.setPlainText(d.hex(' ').upper())
        self.decoded=core.fields(d,partial)
        self.dump.source.load(d)
        if len(d)<int.from_bytes(d[2:4],'big'):
            self.decoded.append(('抓包已截断',f'只捕获 {len(d)} B',0,len(core.header(d))))
        fill(self.fields,[(k,v,str(a) if b==a+1 else f'{a}–{b-1}',d[a:b if k=='载荷' else min(b,a+12)].hex(' ').upper()) for k,v,a,b in self.decoded])
        for i,(name,_,_,_) in enumerate(self.decoded):
            if name=='载荷':
                self.fields.verticalHeader().setSectionResizeMode(i,QHeaderView.ResizeToContents)
        self.verify.setEnabled(True)
        self.fields.setCurrentCell(0,0)
        self.highlight(0)
        self.record('IPv4 解析',f'{core.dotted(d[12:16])} → {core.dotted(d[16:20])}')

    def pick_byte(self,offset):
        matches=[i for i,(_,_,a,b) in enumerate(self.decoded) if a<=offset<b and self.decoded[i][0]!='抓包已截断']
        if matches:
            current=self.fields.currentRow()
            target=matches[0]
            if self.last_byte==offset and current in matches:
                target=matches[(matches.index(current)+1)%len(matches)]
            self.last_byte=offset
            self.fields.setCurrentCell(target,0)
            self.highlight(target)

    def highlight(self,i,*args):
        if i>=0:
            _,_,a,b=self.decoded[i]
            b=min(b,len(self.dump.source.buf))
            if b<=a:
                return
            self.dump.mark(a,b)
            cursor=self.raw.textCursor()
            cursor.setPosition(3*a)
            cursor.setPosition(3*b-1,QTextCursor.KeepAnchor)
            self.raw.setTextCursor(cursor)

    def to_check(self):
        self.mode.setCurrentIndex(0)
        self.hexin.setPlainText(core.header(bytes.fromhex(self.raw.toPlainText())).hex(' ').upper())
        self.go(1)
        self.check()

    def net_page(self,l):
        c=box(l)
        self.a,self.b,self.mask=[QLineEdit(s) for s in ('192.168.1.10','192.168.2.20','24')]
        row(c,'主机 A',self.a,'主机 B',self.b,'掩码',self.mask)
        row(c,btn('判断子网',self.net,'primary'),btn('试用 /16',lambda:self.try_mask('16')),btn('试用 /24',lambda:self.try_mask('24')),None)
        self.same=label('支持前缀长度和点分十进制掩码','metric')
        c.addWidget(self.same)
        self.network=table(['项目','计算结果'],445)
        self.network.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents)
        self.bits=label('','muted')
        c.addWidget(self.bits)
        c.addWidget(self.network)
        for w in (self.a,self.b,self.mask):
            w.textChanged.connect(self.net_reset)

    def net_reset(self):
        self.bits.clear()
        self.network.setRowCount(0)
        self.same.setText('等待判断')

    def try_mask(self,n):
        self.mask.setText(n)
        self.net()

    def net(self):
        values=core.subnet(self.a.text(),self.b.text(),self.mask.text())
        fill(self.network,list(values.items()))
        prefix=int(values['网络 A'].split('/')[-1])
        def color(key):
            raw=values[key].replace('.','')
            def group(start,stop):
                return ''.join((' ' if i and i%8==0 else '')+raw[i] for i in range(start,stop))
            return (f'{key}　<span style="color:#165ac8">{group(0,prefix)}</span>'
                    f'<span style="color:#09846a">{group(prefix,32)}</span>')
        self.bits.setText('<b style="color:#165ac8">网络位</b>　<b style="color:#09846a">主机位</b>'
                          +'<pre style="font: bold 12pt Consolas">'+color('A')+'<br>'+color('B')+'</pre>')
        self.same.setText(values['子网判断'])
        self.record('子网计算',values['网络 A']+' · '+values['子网判断'])

    def monitor_page(self,l):
        c=box(l)
        self.iface=combo('请先检测本机网卡')
        self.iface.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.iface.setMinimumWidth(120)
        self.scan=btn('检测网卡',self.detect)
        self.seconds=spin(1,3600,60)
        self.start_btn=btn('开始采集',self.begin,'primary')
        self.stop_btn=btn('停止',lambda:self.job.stop_event.set())
        self.stop_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        row(c,self.iface,self.scan,'秒数',self.seconds,self.start_btn,self.stop_btn).setStretch(0,1)
        self.loader=btn('打开 PCAP',self.import_file)
        self.saver=btn('保存 PCAP',self.save_capture)
        self.export=btn('导出 CSV',lambda:self.report(True))
        self.log=btn('统计日志',lambda:self.report(False))
        self.actions=[self.saver,self.export,self.log]
        for b in self.actions:
            b.setEnabled(False)
        row(c,self.loader,*self.actions,None)
        self.info=label('未开始   ·   本机实时采集需要 Npcap，离线文件无需驱动。','muted')
        c.addWidget(self.info)
        self.total=label('0 包     /     0 B     /     0 个源地址','metric')
        c.addWidget(self.total)
        self.tabs=QTabWidget()
        c.addWidget(self.tabs)
        overview=QWidget()
        self.tabs.addTab(overview,'流量统计')
        c=QVBoxLayout(overview)
        self.packets=PacketPane(lambda d:self.show_packet(d,True))
        self.tabs.addTab(self.packets,'数据包列表')
        self.apps=Applications(self.filter_app)
        self.tabs.addTab(self.apps,'应用流量')
        self.plot=Chart()
        c.addWidget(self.plot)
        self.rank=table(['源 IPv4 · 前 100','包数','占比'],160)
        c.addWidget(self.rank)

    def filter_app(self,name):
        self.packets.reset()
        self.packets.search.setText(name)
        self.packets.filter(exact=True)
        self.tabs.setCurrentWidget(self.packets)

    def detect(self):
        self.iface.clear()
        self.start_btn.setEnabled(False)
        try:
            mapping=capture.devices()
            for title,device in mapping.items():
                self.iface.addItem(title,device)
            self.start_btn.setEnabled(bool(mapping))
            if not mapping:
                self.iface.addItem('未找到可用网卡')
        except Exception as e:
            self.iface.addItem('实时采集不可用')
            self.info.setText(str(e))

    def import_file(self):
        self.go(4)
        if self.job:
            return
        p=choose(self,False,'PCAP (*.pcap *.cap);;所有文件 (*)')
        if p:
            self.begin(p)

    def begin(self,path=None):
        if self.job:
            return
        for b in [self.scan,self.loader,self.start_btn,self.iface,self.seconds,*self.actions]:
            b.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.stats=capture.Stats()
        self.source='离线 · '+path.name if path else '实时 · '+self.iface.currentText()
        self.info.setText(self.source+'   /   运行中')
        self.origin.setText(self.source)
        self.packets.reset(True)
        self.apps.clear(bool(path))
        self.render_stats((0,0,0,[],[],[],[],owners.Snapshot(offline=bool(path))))
        self.job=Job(path,self.iface.currentData(),self.seconds.value())
        self.job.update_stats.connect(self.render_stats)
        self.job.finished.connect(self.complete)
        self.job.start()

    def render_stats(self,state):
        n,size,count,top,protocols,line,batch,snapshot=state
        info=[snapshot.lookup(d) for _,d in batch]
        self.packets.append_batch(batch,info)
        iface=self.iface.currentData()
        local=getattr(iface,'ip','') if iface else ''
        self.apps.add(batch,info,local,snapshot.error)
        text=f'{n:,} 包     /     {size:,} B     /     {count:,} 个源地址'
        self.summary.setText(text)
        self.total.setText(text)
        fill(self.rank,[(k,v,f'{v/n:.2%}') for k,v in top])
        self.plot.line=line
        self.plot.pie=protocols if len(protocols)<=5 else protocols[:4]+[('其他',sum(v for _,v in protocols[4:]))]
        self.plot.update()

    def complete(self):
        from datetime import datetime
        job=self.job
        self.job=None
        self.stats=job.stats
        for b in [self.scan,self.loader,self.iface,self.seconds]:
            b.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.start_btn.setEnabled(self.iface.currentData() is not None)
        for b in self.actions:
            b.setEnabled(bool(self.stats.records))
        msg='已完成' if self.stats.records else '未发现 IPv4 数据'
        if self.stats.records:
            times=self.stats.series
            msg+='   '+datetime.fromtimestamp(min(times)).strftime('%m-%d %H:%M:%S')+' – '+datetime.fromtimestamp(max(times)).strftime('%m-%d %H:%M:%S')
        if job.stop_event.is_set():
            msg='已提前停止'
        if self.stats.limit:
            msg='已达到 10 万包或 64 MiB 限制，保留部分结果'
        self.info.setText(self.source+'   /   '+(job.error or msg))
        if job.error:
            for b in self.actions:
                b.setEnabled(False)
        self.origin.setText(self.info.text())
        job.deleteLater()

    def save_capture(self):
        p=choose(self,True,'PCAP (*.pcap)','capture.pcap')
        if p:
            capture.save(p,self.stats.records)
            self.statusBar().showMessage('已保存 IPv4 数据包到 '+str(p))

    def report(self,is_csv):
        p=choose(self,True,'CSV (*.csv)' if is_csv else '日志 (*.txt)','stats.csv' if is_csv else 'stats.txt')
        if p:
            with p.open('w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f,delimiter=',' if is_csv else '\t')
                writer.writerows(self.stats.rows())
            self.statusBar().showMessage('已导出 '+str(p))

    def closeEvent(self,event):
        if self.job:
            self.job.stop_event.set()
            self.statusBar().showMessage('正在停止，请稍后再次关闭。')
            event.ignore()
            return
        self.db.close()
        super().closeEvent(event)


def start(test=False):
    app=QApplication([sys.argv[0]])
    app.setApplicationName('NetScope')
    app.setStyle('Fusion')
    app.setStyleSheet(CSS)
    def error(kind,exc,tb):
        traceback.print_exception(kind,exc,tb)
        if test or not QApplication.topLevelWidgets():
            return
        message=str(exc)
        if 'fromhex' in message:
            message='请输入完整的十六进制字节，例如 45 00 00 14。'
        QMessageBox.warning(QApplication.activeWindow(),'请检查输入或运行环境',message)
    sys.excepthook=error
    win=Window(test)
    if test:
        win.make_packet()
        win.show_packet(win.output)
        win.to_check()
        win.net()
        if '通过' not in win.verdict.text() or win.same.text()!='不同子网':
            return 1
        import psutil
        from scapy.all import IP,conf
        if bytes(IP(win.output))!=win.output:
            return 2
        print('NetScope OK')
        win.close()
        return 0
    win.show()
    return app.exec()

