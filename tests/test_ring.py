import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from netscope import ui
from netscope.ring import percentage, label_positions


def test_ring_labels():
    assert percentage(.975)=='97.5%'
    assert percentage(.025)=='2.5%'
    assert percentage(1)=='100.0%'
    assert percentage(.00001)=='<0.1%'
    assert percentage(.99999)=='>99.9%'
    for positions in ([0,1,2,3],[120,122,124,125]):
        ys=label_positions(positions,155,36)
        assert ys[0]>=18 and ys[-1]<=137
        assert all(b-a>=36 for a,b in zip(ys,ys[1:]))


def test_ring_rendering():
    app=ui.QApplication.instance() or ui.QApplication([])
    chart=ui.Chart()
    chart.show()
    app.processEvents()
    for width in (540,1100):
        chart.resize(width,155)
        for values in ([1],[975,25],[990,4,3,2,1],[35,25,20,15,5],[1,1,1,1,1]):
            data=list(zip(['TCP','UDP','ICMP','ESP','其他'],values))
            chart.transition([1,2,3],data,100)
            for phase in ((0,.5,1) if chart.old_line else (1,)):
                chart.frame(phase)
                assert not chart.grab().isNull()
            assert chart.pie==data
    chart.close()
