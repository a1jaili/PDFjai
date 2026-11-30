"""Local PDF operations. No network calls."""
from io import BytesIO
from pathlib import Path
import os, tempfile
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Highlight, Text, FreeText
from pypdf.generic import ArrayObject, FloatObject
from PIL import Image, ImageOps
from annotation_tools import add_markup, erase


def read(data, password=None):
    r = PdfReader(BytesIO(data), strict=False)
    if r.is_encrypted and (password is None or not r.decrypt(password)):
        raise PermissionError('This PDF requires the correct password.')
    return r


def serialize(w, password=None):
    if password is not None: w.encrypt(password, algorithm='AES-256')
    buf = BytesIO(); w.write(buf); return buf.getvalue()


def opened(data, password=None):
    r = read(data, password)
    return (serialize(PdfWriter(clone_from=r)) if r.is_encrypted else data, r.is_encrypted)


def atomic_write(path, data):
    path = Path(path); tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.pdfjai-', delete=False) as f:
            tmp = f.name; f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp and os.path.exists(tmp): os.unlink(tmp)


def page_indices(spec, count):
    result=[]
    for part in spec.split(','):
        ends=part.strip().split('-')
        if len(ends) not in (1,2) or not all(x.strip().isdigit() for x in ends): raise ValueError('Use page numbers like 1,3-5.')
        a=int(ends[0]); b=int(ends[-1]); step=1 if b>=a else -1
        if min(a,b)<1 or max(a,b)>count: raise ValueError(f'Page numbers must be between 1 and {count}.')
        result.extend(i-1 for i in range(a,b+step,step))
    if not result: raise ValueError('Select at least one page.')
    return result


def edit(data, action, page=0, value=None):
    r=read(data); w=PdfWriter(clone_from=r)
    if action=='rotate': w.pages[page].rotate(value or 90)
    elif action=='delete':
        if len(w.pages)<2: raise ValueError('A PDF must retain at least one page.')
        w.remove_page(page)
    elif action=='blank':
        p=w.pages[page]; w.insert_blank_page(width=float(p.mediabox.width),height=float(p.mediabox.height),index=page+1)
    elif action=='compress':
        for p in w.pages: p.compress_content_streams()
        w.compress_identical_objects(remove_identicals=True,remove_orphans=True)
    elif action=='markup':
        add_markup(w,page,value['tool'],value)
    elif action=='erase':
        if not erase(w,page,value):return data
    elif action=='highlight':
        x1,y1,x2,y2=value
        q=ArrayObject([FloatObject(x) for x in (x1,y2,x2,y2,x1,y1,x2,y1)])
        w.add_annotation(page,Highlight(rect=value,quad_points=q,highlight_color='f4cf39',printing=True))
    elif action=='note':
        rect, text=value; w.add_annotation(page,Text(rect=rect,text=text,flags=4))
    elif action=='text':
        rect,text=value; w.add_annotation(page,FreeText(rect=rect,text=text,font_size='12pt',border_color=None,background_color=None))
    else: raise ValueError('Unknown edit.')
    out=serialize(w)
    return data if action=='compress' and len(out)>=len(data) else out


def select(data, indices):
    w=PdfWriter(); w.append(read(data),pages=indices,import_outline=False); return serialize(w)


def merge(documents):
    w=PdfWriter()
    for data in documents: w.append(read(data),import_outline=True)
    return serialize(w)


def images_to_pdf(paths):
    w=PdfWriter()
    for path in paths:
        with Image.open(path) as raw:
            for i in range(getattr(raw,'n_frames',1)):
                raw.seek(i); img=ImageOps.exif_transpose(raw).convert('RGBA')
                bg=Image.new('RGB',img.size,'white'); bg.paste(img,mask=img.getchannel('A'))
                buf=BytesIO(); bg.save(buf,format='PDF',resolution=150); w.append(PdfReader(buf))
    return serialize(w)
