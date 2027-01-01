"""Projected protocol ring with direct labels. All angles follow packet counts."""
from math import cos, sin, radians
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen


def label_positions(anchors, height, spacing):
    """Keep callouts in vertical order and inside the chart."""
    result=[]
    for i,y in enumerate(anchors):
        lower=result[-1]+spacing if result else spacing/2
        upper=height-(len(anchors)-i-.5)*spacing
        result.append(min(upper,max(lower,y)))
    return result


def sector(cx,cy,rx,ry,start,span):
    outer=QRectF(cx-rx,cy-ry,2*rx,2*ry)
    inner=outer.adjusted(rx*.39,ry*.39,-rx*.39,-ry*.39)
    path=QPainterPath()
    path.arcMoveTo(outer,-start)
    path.arcTo(outer,-start,-span)
    path.arcTo(inner,-start-span,span)
    path.closeSubpath()
    return path,outer,inner


def percentage(share):
    if 0<share<.0005:
        return '<0.1%'
    if .9995<=share<1:
        return '>99.9%'
    return f'{share:.1%}'


def draw_ring(p,area,pie,old,phase):
    total=sum(n for _,n in pie)
    if not total:
        return
    p.save()
    p.translate(area.topLeft())
    width,height=area.width(),area.height()
    font=p.font()
    font.setPixelSize(12 if width<330 else 13)
    font.setWeight(font.Weight.Medium)
    p.setFont(font)
    metrics=p.fontMetrics()
    reserve=max(metrics.horizontalAdvance('>99.9%'),metrics.horizontalAdvance('OSPF'))+14
    rx=min((width-2*max(reserve,71))/2,86)
    ry=rx*.62
    cx,cy=width/2,height/2-6
    # Highlight, main face, soft edge, shaded wall, light wall, label ink.
    colors=[
        ('#4597f5','#147cde','#0bcbd0','#8ac5fa','#d9f4ff','#075a99'),
        ('#35e0de','#00b9c6','#67ede0','#75d5ed','#d6fcff','#057682'),
        ('#97caff','#589df6','#8fcfff','#bbdbff','#eef7ff','#215cab'),
        ('#48c8ed','#139ad3','#70e0fb','#9fe6f5','#e0fcff','#11658f'),
        ('#8cabe9','#546fc8','#799bf2','#afc6f3','#dceaff','#414f99'),
    ]
    prior=sum(old.get(name,0) for name,_ in pie)
    shares=[(phase*n/total+(1-phase)*old.get(name,0)/prior) if prior else n/total
            for name,n in pie]
    # Centre the largest share on the left, leaving small slices facing right.
    compact=min(shares)<.05
    start=193+21*max(0,1-min(shares)/.05)-180*shares[0]
    pieces=[]
    labels={-1:[],1:[]}
    for i,((name,n),share) in enumerate(zip(pie,shares)):
        span=360*share
        mid=radians(start+span/2)
        dx,dy=cos(mid),sin(mid)
        offset=0 if len(pie)==1 or compact else 3.5
        depth=17 if compact else 8+14*share
        x,y=cx+offset*dx,cy+offset*dy-(5 if compact else 14*share-4)
        color=colors[i]
        shape,outer,inner=sector(x,y,rx,ry,start,span)
        walls=[shape]
        if compact:
            # Adjacent slices share a height, so radial walls are internal.
            walls=[]
            for ellipse,angle,sweep in ((outer,-start,-span),(inner,-start-span,span)):
                arc=QPainterPath()
                arc.arcMoveTo(ellipse,angle)
                arc.arcTo(ellipse,angle,sweep)
                walls.append(arc)
        pieces.append((dy,shape,color,depth,span,walls))
        point=QPointF(x+.81*rx*dx,y+.81*ry*dy)
        labels[1 if dx>=0 else -1].append((point,name,percentage(n/total),color))
        start+=span

    # Draw the visible sides back to front before the top faces.
    p.setPen(Qt.NoPen)
    pieces.sort(key=lambda part:part[0])
    for _,shape,color,depth,_,walls in pieces:
        p.fillPath(shape.translated(0,depth+2),QColor(41,96,69,16))
        bounds=shape.boundingRect()
        wall=QLinearGradient(bounds.left(),0,bounds.right(),0)
        wall.setColorAt(0,QColor(color[3]))
        wall.setColorAt(.52,QColor(color[4]))
        wall.setColorAt(1,QColor(color[3]))
        # Connect each visible edge to its lower copy to form solid walls.
        wall_path=QPainterPath()
        wall_path.setFillRule(Qt.WindingFill)
        for wall_shape in walls:
            for polygon in wall_shape.toSubpathPolygons():
                for a,b in zip(polygon,list(polygon)[1:]):
                    if b.x()>=a.x():
                        continue
                    wall_path.moveTo(a)
                    wall_path.lineTo(b)
                    wall_path.lineTo(b.x(),b.y()+depth)
                    wall_path.lineTo(a.x(),a.y()+depth)
                    wall_path.closeSubpath()
        p.fillPath(wall_path,wall)
    for _,shape,color,_,span,_ in pieces:
        bounds=shape.boundingRect()
        top=QLinearGradient(bounds.topLeft(),bounds.bottomRight())
        top.setColorAt(0,QColor(color[0]))
        top.setColorAt(.38,QColor(color[1]))
        top.setColorAt(1,QColor(color[2]))
        p.fillPath(shape,top)
        if span>2 and len(pie)>1:
            p.setPen(QPen(QColor(255,255,255,200),.8))
            p.setBrush(Qt.NoBrush)
            p.drawPath(shape)

    for side,items in labels.items():
        items.sort(key=lambda item:item[0].y())
        spacing=min(height/max(1,len(items)),2*metrics.height()+6)
        targets=label_positions([a.y()+.36*(a.y()-cy) for a,*_ in items],height,spacing)
        for (point,name,value,color),y in zip(items,targets):
            outer=width-2 if side>0 else 2
            elbow=cx+side*(rx+7)
            ink=QColor(color[5])
            p.setPen(QPen(ink.lighter(148),1.05))
            p.setBrush(ink.lighter(155))
            p.drawEllipse(point,2,2)
            p.drawLine(point,QPointF(elbow,y))
            p.drawLine(QPointF(elbow,y),QPointF(outer,y))
            p.setPen(ink)
            left=min(outer,elbow)
            h=metrics.height()
            p.drawText(QRectF(left,y-h-1,abs(outer-elbow),h),Qt.AlignCenter,name)
            p.drawText(QRectF(left,y+1,abs(outer-elbow),h),Qt.AlignCenter,value)
    p.restore()
