"""Standard PDF markup, with explicit appearance streams for ink and shapes."""
import math
from pypdf.generic import (ArrayObject, FloatObject, NameObject, NumberObject,
    DictionaryObject, DecodedStreamObject, RectangleObject)
from pypdf.annotations import Highlight, FreeText, Text


def nums(values): return ArrayObject([FloatObject(v) for v in values])
def rgb(color): return tuple(int(color.lstrip('#')[i:i+2],16)/255 for i in (0,2,4))
def name(s): return NameObject(s)

def add_markup(w, page, action, value):
    color=value.get('color','#1668d9'); width=float(value.get('width',2)); c=rgb(color)
    if action=='highlight':
        rect=value['rect']; x1,y1,x2,y2=rect
        w.add_annotation(page,Highlight(rect=rect,quad_points=nums((x1,y2,x2,y2,x1,y1,x2,y1)),highlight_color=color.lstrip('#'),printing=True)); return
    if action=='text':
        w.add_annotation(page,FreeText(rect=value['rect'],text=value['text'],font_size=f"{value.get('font_size',12)}pt",font_color=color.lstrip('#'),border_color=None,background_color=None));return
    if action=='note':
        w.add_annotation(page,Text(rect=value['rect'],text=value['text'],flags=4));return
    if action=='pen':
        points=value['points']; x1=min(p[0] for p in points);y1=min(p[1] for p in points);x2=max(p[0] for p in points);y2=max(p[1] for p in points)
    else: x1,y1,x2,y2=value['rect']
    pad=max(width,1); rect=(x1-pad,y1-pad,x2+pad,y2+pad); ox,oy=rect[:2]; bw,bh=rect[2]-ox,rect[3]-oy
    subtype={'pen':'/Ink','rectangle':'/Square','ellipse':'/Circle','line':'/Line','underline':'/Underline','strike':'/StrikeOut'}[action]
    a=DictionaryObject({name('/Type'):name('/Annot'),name('/Subtype'):name(subtype),name('/Rect'):RectangleObject(rect),name('/C'):nums(c),name('/F'):NumberObject(4),name('/BS'):DictionaryObject({name('/W'):FloatObject(width),name('/S'):name('/S')})})
    def xy(p):return f'{p[0]-ox:.5f} {p[1]-oy:.5f}'
    if action=='pen':
        a[name('/InkList')]=ArrayObject([nums([v for p in points for v in p])]); path=xy(points[0])+' m '+' '.join(xy(p)+' l' for p in points[1:])
    elif action=='rectangle':path=f'{pad} {pad} {x2-x1} {y2-y1} re'
    elif action=='ellipse':
        rx=(x2-x1)/2;ry=(y2-y1)/2;cx=pad+rx;cy=pad+ry;k=.55228475
        path=f'{cx+rx} {cy} m {cx+rx} {cy+k*ry} {cx+k*rx} {cy+ry} {cx} {cy+ry} c {cx-k*rx} {cy+ry} {cx-rx} {cy+k*ry} {cx-rx} {cy} c {cx-rx} {cy-k*ry} {cx-k*rx} {cy-ry} {cx} {cy-ry} c {cx+k*rx} {cy-ry} {cx+rx} {cy-k*ry} {cx+rx} {cy} c h'
    else:
        if action=='line': p,q=value['points'];a[name('/L')]=nums((*p,*q))
        else:
            yy=y1 if action=='underline' else (y1+y2)/2;p,q=(x1,yy),(x2,yy)
            a[name('/QuadPoints')]=nums((x1,y2,x2,y2,x1,y1,x2,y1))
        path=xy(p)+' m '+xy(q)+' l'
    stream=DecodedStreamObject();stream.set_data((f'q {c[0]} {c[1]} {c[2]} RG {width} w 1 J 1 j {path} S Q').encode('ascii'))
    stream.update({name('/Type'):name('/XObject'),name('/Subtype'):name('/Form'),name('/BBox'):RectangleObject((0,0,bw,bh)),name('/Resources'):DictionaryObject()})
    a[name('/AP')]=DictionaryObject({name('/N'):w._add_object(stream)})
    w.add_annotation(page,a)

def erase(w,page,point,tolerance=4):
    ann=w.pages[page].get('/Annots'); x,y=point
    if not ann:return False
    ann=ann.get_object()
    allowed={'/Ink','/Square','/Circle','/Line','/Underline','/StrikeOut','/Highlight','/Text','/FreeText'}
    for i in range(len(ann)-1,-1,-1):
        a=ann[i].get_object()
        if a.get('/Subtype') not in allowed:continue
        r=a.get('/Rect')
        if r and float(r[0])-tolerance<=x<=float(r[2])+tolerance and float(r[1])-tolerance<=y<=float(r[3])+tolerance:
            if a.get('/Subtype')=='/Ink':
                def near(a,b):
                    dx=b[0]-a[0];dy=b[1]-a[1];t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy))) if dx or dy else 0
                    return math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)<=tolerance+float(a_width)/2
                a_width=a.get('/BS',{}).get('/W',1)
                if not any(near(p,q) for stroke in a.get('/InkList',[]) for pts in [list(zip(map(float,stroke[::2]),map(float,stroke[1::2])))] for p,q in zip(pts,pts[1:])):continue
            del ann[i];return True
    return False
