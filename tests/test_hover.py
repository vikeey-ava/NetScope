import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtCore import QPoint,QEvent
from PySide6.QtTest import QTest
from netscope import ui, core


def test_hover_seconds():
    app=ui.QApplication.instance() or ui.QApplication([])
    job=ui.Job(None,None,1)
    chart=ui.Chart()
    chart.resize(690,155)
    chart.show()
    snapshots=[]
    job.update_stats.connect(snapshots.append)
    packet=core.build('192.0.2.1','198.51.100.8',b'abc')
    for second in [1,60,60,62]:
        job.stats.add(second*1000000,packet)
    job.publish()
    _,_,_,_,pie,line,_,_,end,counts=snapshots[-1]
    chart.transition(line,pie,end,counts)
    assert len(line)==60
    assert chart.sample(0)==(3,0,0)
    assert chart.sample(57)==(60,2*len(packet),2)
    assert chart.sample(58)==(61,0,0)
    assert chart.sample(59)==(62,len(packet),1)
    for x in (8,204,400):
        QTest.mouseMove(chart,QPoint(x,80))
        chart.grab()
        assert chart.hover_x==x
    QTest.mouseMove(chart,QPoint(500,80))
    assert chart.hover_x is None
    chart.transition([23],pie,63,[1])
    QTest.mouseMove(chart,QPoint(8,80))
    assert chart.sample(0)==(63,23,1)
    app.sendEvent(chart,QEvent(QEvent.Leave))
    assert chart.hover_x is None
    chart.transition([],[],0)
    chart.grab()
    chart.close()
