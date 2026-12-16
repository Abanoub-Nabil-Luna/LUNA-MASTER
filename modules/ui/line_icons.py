"""Theme-aware line icons drawn with QPainter for VEIO."""
from __future__ import annotations
from functools import lru_cache

OPS = {
 "home":(("poly",((3,11),(12,3),(21,11))),("poly",((6,10),(6,21),(18,21),(18,10))),("line",(10,21),(10,15))),
 "chat":(("rect",(3,4,18,14,4)),("poly",((8,18),(8,21),(12,18)))),
 "projects":(("poly",((3,8),(3,20),(21,20),(21,8),(11,8),(9,5),(3,5),(3,8))),),
 "settings":(("circle",(12,12,7)),("circle",(12,12,2.5)),("line",(12,2),(12,4)),("line",(12,20),(12,22)),("line",(2,12),(4,12)),("line",(20,12),(22,12))),
 "plus":(("line",(12,5),(12,19)),("line",(5,12),(19,12))),
 "file":(("poly",((6,3),(14,3),(19,8),(19,21),(6,21),(6,3))),("line",(14,3),(14,8)),("line",(14,8),(19,8))),
 "book":(("poly",((3,5),(10,7),(10,20),(3,18),(3,5))),("poly",((14,7),(21,5),(21,18),(14,20),(14,7))),("line",(12,7),(12,20))),
 "paperclip":(("poly",((8,14),(15,7),(19,11),(10,20),(5,15),(14,6),(17,9))),),
 "mic":(("rect",(9,3,6,12,3)),("arc",(6,8,12,12,180,180)),("line",(12,20),(12,16)),("line",(8,21),(16,21))),
 "send":(("poly",((3,4),(21,12),(3,20),(6,12),(3,4))),("line",(6,12),(21,12))),
 "infinity":(("curve",((3,12),(6,5),(9,5),(12,12),(15,19),(18,19),(21,12),(18,5),(15,5),(12,12),(9,19),(6,19),(3,12))),),
 "memory":(("rect",(6,6,12,12,2)),("rect",(9,9,6,6,1))),
 "team":(("circle",(9,8,3)),("circle",(17,9,2)),("arc",(3,12,12,9,0,180))),
 "globe":(("circle",(12,12,8)),("line",(4,12),(20,12)),("arc",(8,4,8,16,0,360))),
 "search":(("circle",(10,10,6)),("line",(14,14),(21,21))),
 "copy":(("rect",(8,8,12,12,2)),("poly",((15,8),(15,5),(5,5),(5,16),(8,16)))),
 "speaker":(("poly",((4,10),(8,10),(14,6),(14,18),(8,14),(4,14))),("arc",(12,7,9,10,-60,120))),
 "refresh":(("arc",(5,5,14,14,35,280)),("poly",((17,3),(19,8),(14,8)))),
 "link":(("arc",(3,9,10,10,45,220)),("arc",(11,5,10,10,225,220))),
 "image":(("rect",(3,4,18,16,3)),("circle",(9,10,1.5)),("poly",((4,18),(10,13),(14,17),(18,13),(21,17))),),
 "more":(("circle",(5,12,1.2)),("circle",(12,12,1.2)),("circle",(19,12,1.2))),
 "collapse":(("poly",((15,6),(9,12),(15,18))),),
 "expand":(("poly",((9,6),(15,12),(9,18))),),
 "share":(("circle",(6,12,2)),("circle",(18,6,2)),("circle",(18,18,2)),("line",(8,11),(16,7)),("line",(8,13),(16,17))),
 "arrow_down":(("line",(12,4),(12,19)),("poly",((6,13),(12,19),(18,13))),),
 "close":(("line",(6,6),(18,18)),("line",(18,6),(6,18))),
 "minimize":(("line",(5,18),(19,18)),),
 "maximize":(("rect",(5,5,14,14,1)),),
 "bell":(("arc",(6,3,12,14,180,180)),("line",(6,14),(6,18)),("line",(18,14),(18,18)),("line",(4,18),(20,18)),("arc",(9,17,6,4,180,180))),

 "sparkle":(("poly",((12,2),(14,10),(22,12),(14,14),(12,22),(10,14),(2,12),(10,10),(12,2))),),
}
ALIASES={"history":"chat","folder":"projects","gear":"settings","agents":"team","listen":"speaker","attachment":"paperclip","study":"book","microphone":"mic"}

def icon_names():
    return tuple(OPS)

def resolve(name):
    return ALIASES.get(str(name),str(name))

@lru_cache(maxsize=256)
def line_icon(name,color="#ffffff",size=20,stroke=1.7):
    try:
        from PySide6.QtCore import Qt,QRectF,QPointF
        from PySide6.QtGui import QColor,QIcon,QPainter,QPainterPath,QPen,QPixmap
    except Exception:
        return None
    ops=OPS.get(resolve(name))
    pix=QPixmap(max(1,int(size*2)),max(1,int(size*2))); pix.fill(Qt.transparent)
    if not ops: return QIcon(pix)
    scale=size*2/24
    painter=QPainter(pix); painter.setRenderHint(QPainter.Antialiasing,True)
    pen=QPen(QColor(color),max(1.0,stroke*scale/2)); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen); painter.setBrush(Qt.NoBrush)
    def pt(xy): return QPointF(xy[0]*scale,xy[1]*scale)
    for op in ops:
        kind,data=op[0],op[1]
        if kind=="line": painter.drawLine(pt(data),pt(op[2]))
        elif kind in ("poly","shape"):
            path=QPainterPath(pt(data[0]))
            for xy in data[1:]: path.lineTo(pt(xy))
            if kind=="shape": path.closeSubpath()
            painter.drawPath(path)
        elif kind=="rect":
            x,y,w,h,r=data; painter.drawRoundedRect(QRectF(x*scale,y*scale,w*scale,h*scale),r*scale,r*scale)
        elif kind=="circle":
            x,y,r=data; painter.drawEllipse(pt((x,y)),r*scale,r*scale)
        elif kind=="arc":
            x,y,w,h,start,span=data; painter.drawArc(QRectF(x*scale,y*scale,w*scale,h*scale),int(start*16),int(span*16))
        elif kind=="curve":
            path=QPainterPath(pt(data[0]))
            for i in range(1,len(data),3):
                if i+2 < len(data):
                    path.cubicTo(pt(data[i]),pt(data[i+1]),pt(data[i+2]))
            painter.drawPath(path)
    painter.end(); pix.setDevicePixelRatio(2)
    return QIcon(pix)

def apply_icon(button,name,color,size=20):
    icon=line_icon(name,color,size)
    if icon is None: return False
    try:
        from PySide6.QtCore import QSize
        button.setIcon(icon); button.setIconSize(QSize(size,size)); return True
    except Exception:
        return False

def clear_cache():
    line_icon.cache_clear()
