from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb, simpledialog as sd, colorchooser
import os, sys, threading, math
from dataclasses import dataclass,field
from PIL import Image, ImageTk
import pypdfium2 as pdfium
import pdfcore as core
import windows_integration as win
from print_panel import PrintPanel
from workspace import WorkspaceMixin, LocalState
from continuous import ContinuousMixin
from toolbar import Tooltip
from tabstrip import DocumentTabs

APP='PDFJai'; VERSION='1.0.0'
CREATOR='Aljaili Abdulqadir Siddiq'
COPYRIGHT=f'© 2026 {CREATOR}'
ASSETS=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))
BG='#f5f6f8'; PANEL='#ffffff'; INK='#172333'; SUB='#64748b'; ACC='#c71928'; LINE='#e1e6eb'; DESK='#e5e9ee'
DARK={'BG':'#151b22','PANEL':'#202832','INK':'#f1f5f9','SUB':'#a8b7c8','ACC':'#ff858e','LINE':'#35404c','DESK':'#11161c'}
LIGHT={x:globals()[x] for x in DARK}
@dataclass
class Document:
    data:bytes
    path:str|None=None
    password:str|None=None
    protected:bool=False
    page:int=0
    zoom:float=0
    view_mode:str="width"
    history:list=field(default_factory=list)
    future:list=field(default_factory=list)
    saved:bytes|None=None
    last_saved_path:str|None=None
    @property
    def dirty(self): return self.data!=self.saved
    @property
    def name(self): return Path(self.path).name if self.path else 'Untitled.pdf'
    def change(self,data):
        if self.data==data: return
        self.history.append(self.data); self.history=self.history[-8:]; self.future.clear(); self.data=data
    def undo(self):
        if self.history: self.future.append(self.data); self.data=self.history.pop()
    def redo(self):
        if self.future: self.history.append(self.data); self.data=self.future.pop()

class App(WorkspaceMixin, ContinuousMixin):
    def __init__(self,root):
        self.root=root; root.title(APP+' — PDF workspace'); root.geometry('1280x820'); root.minsize(1000,650)
        self.docs=[]; self.index=-1; self.pdf=None; self.render_page=None; self.bitmap=None; self.photo=None; self.thumbs=[]; self.thumbs_job=None; self.tool=None; self.origin=None; self.selection=None; self.query=''; self.matches=[]; self.match_idx=-1; self.dark=False; self.sidebar=True; self.resize_job=None; self.switching=False; self.scale=1; self.offset=(0,0)
        self.local=LocalState(); self.dark=self.local.data['dark']; globals().update(DARK if self.dark else LIGHT); self.home_mode=True; self.home_section='Home'; self.icons={}; self.init_continuous(); self.pen_color="#1668d9"; self.highlight_color="#f4cf39"; self.stroke_width=2; self.stroke=[]; self.make_ui(); self.bindings(); self.root.protocol('WM_DELETE_WINDOW',self.quit)
        for p in sys.argv[1:]:
            if p.lower().endswith('.pdf'): self.guard(lambda p=p:self.open_path(p))
    @property
    def doc(self): return self.docs[self.index] if 0<=self.index<len(self.docs) else None
    def guard(self,fn):
        try: return fn()
        except Exception as e: mb.showerror(APP,str(e),parent=self.root)
    def button(self,parent,text,command,accent=False,icon_name=None,icon_only=False,tip=None):
        mapping={'Open PDF':'open','Save as':'save','Print':'print','Pages':'pages','−':'zoomout','+':'zoomin','Fit width':'fit','Fit page':'page','Rotate ↻':'rotate','Undo':'undo','Redo':'redo','Find ›':'find','Hand':'hand','Pen':'pen','Highlight':'highlight','Underline':'underline','Eraser':'erase','Text':'text','Note':'note','Select':'select','Shapes ▾':'shape'}
        ic=icon_name or mapping.get(text);opts={}
        if ic:opts={'image':self.keep_icon(ic,('#281014' if self.dark else '#ffffff') if accent else INK,size=20),'compound':'left'}
        b=ttk.Button(parent,text='' if icon_only else text,width=0,command=lambda:self.guard(command),style='Primary.TButton' if accent else 'Icon.TButton' if icon_only else 'TButton',**opts)
        Tooltip(b,tip or text)
        return b
    def make_ui(self):
        self.cancel_resize();self.clear_pages();self.icons={}
        for w in self.root.winfo_children(): w.destroy()
        s=ttk.Style(self.root); s.theme_use('clam'); self.root.configure(bg=BG)
        s.configure('.',font=('Segoe UI',10),background=PANEL,foreground=INK); s.configure('TFrame',background=PANEL); s.configure('TLabel',background=PANEL,foreground=INK); s.configure('TButton',background=PANEL,foreground=INK,borderwidth=0,padding=(7,6)); s.map('TButton',background=[('active',LINE),('disabled',PANEL)],foreground=[('disabled',SUB)]); s.configure('Primary.TButton',background=ACC,foreground=('#281014' if self.dark else '#ffffff'),padding=(16,9)); s.map('Primary.TButton',background=[('active','#a91422' if not self.dark else '#ffabb1')]); s.configure('TEntry',fieldbackground=PANEL,foreground=INK,insertcolor=INK,bordercolor=LINE,padding=6); s.configure('Vertical.TScrollbar',background=LINE,troughcolor=DESK,arrowcolor=SUB); s.configure('Horizontal.TScrollbar',background=LINE,troughcolor=DESK,arrowcolor=SUB)
        s.configure('Icon.TButton',padding=(8,7));s.configure('Nav.TButton',padding=(8,7),background=BG,borderwidth=1,bordercolor=LINE,lightcolor=LINE,darkcolor=LINE);s.map('Nav.TButton',background=[('active',LINE),('disabled',PANEL)]);s.configure('Primary.TButton',padding=(10,7));s.configure('Vertical.TScrollbar',width=16,arrowsize=15,borderwidth=0,relief='flat',lightcolor=LINE,darkcolor=LINE);s.configure('Horizontal.TScrollbar',arrowsize=14,borderwidth=0,relief='flat',lightcolor=LINE,darkcolor=LINE);s.map('Vertical.TScrollbar',background=[('active',SUB)]);s.configure('Tile.TButton',padding=(12,14),background=BG,foreground=INK,borderwidth=1,relief='flat',bordercolor=LINE,lightcolor=LINE,darkcolor=LINE);s.map('Tile.TButton',background=[('active',LINE)]);s.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=INK,rowheight=34,borderwidth=0,bordercolor=LINE,lightcolor=LINE,darkcolor=LINE);s.configure('Treeview.Heading',background=BG,foreground=SUB,padding=8,relief='flat',bordercolor=LINE,lightcolor=LINE,darkcolor=LINE);s.map('Treeview',background=[('selected',ACC)],foreground=[('selected','#ffffff' if not self.dark else '#281014')]);
        asset=ASSETS/'PDFJai.ico'
        with Image.open(asset) as icon_image:
            self.brand_photo=ImageTk.PhotoImage(icon_image.ico.getimage((128,128)).resize((34,34),Image.Resampling.LANCZOS));self.brand_tab=ImageTk.PhotoImage(icon_image.ico.getimage((20,20)))
            self.window_icons=[ImageTk.PhotoImage(icon_image.ico.getimage((n,n))) for n in (16,20,24,32,40,48,64,128,256)]
        if not getattr(self, '_window_icon_initialized', False):
            if sys.platform=='win32':
                win.install_window_icons(self.root, ASSETS/'PDFJaiApp.ico')
            else:
                with Image.open(ASSETS/'PDFJaiApp.ico') as app_icon:
                    self.app_window_icons=[ImageTk.PhotoImage(app_icon.ico.getimage((n,n))) for n in (16,24,32,48,64,128,256)]
                self.root.iconphoto(True,*self.app_window_icons)
            self._window_icon_initialized=True
        top=tk.Frame(self.root,bg=PANEL,padx=14,pady=7); top.pack(fill='x');tk.Label(top,image=self.brand_photo,bg=PANEL).pack(side='left',padx=(0,5)); tk.Label(top,text='PDF',font=('Segoe UI',22,'bold'),fg=INK,bg=PANEL).pack(side='left'); tk.Label(top,text='Jai',font=('Segoe UI',22,'bold'),fg=ACC,bg=PANEL).pack(side='left'); self.button(top,'Home',self.open_home,icon_name='home').pack(side='left',padx=12);self.button(top,'Create',self.create_menu,icon_name='plus').pack(side='left');self.button(top,'All tools',lambda:self.open_home('All tools'),icon_name='tools').pack(side='left',padx=4)
        self.button(top,'Open PDF',self.open_dialog,True).pack(side='right',padx=(8,0)); self.button(top,'Save as',self.save).pack(side='right'); self.button(top,'Print',self.print_pdf).pack(side='right'); self.button(top,'Light mode' if self.dark else 'Dark mode',self.theme,icon_name='sun' if self.dark else 'moon',icon_only=True).pack(side='right')
        self.tabs=DocumentTabs(self.root,self);self.tabs.pack(fill='x',padx=12,pady=(4,0));tk.Frame(self.root,bg=LINE,height=1).pack(fill='x')
        footer=tk.Frame(self.root,bg=PANEL,padx=14,pady=4);footer.pack(side='bottom',fill='x');self.creator_credit=tk.Button(footer,text='Created by '+CREATOR,bg=PANEL,fg=SUB,activebackground=BG,activeforeground=ACC,bd=0,highlightthickness=0,font=('Segoe UI',9),cursor='hand2',command=self.about_pdfjai);self.creator_credit.pack(side='right');Tooltip(self.creator_credit,'About PDFJai • Copyright and credits')
        self.home=tk.Frame(self.root,bg=PANEL);self.viewer=tk.Frame(self.root,bg=PANEL);self.viewer.pack(fill='both',expand=True)
        bar=tk.Frame(self.viewer,bg=PANEL,padx=10,pady=4);bar.pack(fill='x')
        self.button(bar,'Pages',self.toggle_sidebar,icon_only=True,tip='Show or hide page thumbnails').pack(side='left',padx=(0,4)); self.prev_button=self.button(bar,'Previous page',lambda:self.go(-1),icon_name='up',icon_only=True,tip='Previous page');self.prev_button.configure(style='Nav.TButton');self.prev_button.pack(side='left',padx=2);self.pagevar=tk.StringVar(value='1'); self.page_entry=ttk.Entry(bar,width=4,textvariable=self.pagevar,justify='center'); self.page_entry.pack(side='left'); self.page_entry.bind('<Return>',lambda e:self.guard(self.jump));self.total=tk.Label(bar,text='/ —',bg=PANEL,fg=SUB);self.total.pack(side='left',padx=4);self.next_button=self.button(bar,'Next page',lambda:self.go(1),icon_name='down',icon_only=True,tip='Next page');self.next_button.configure(style='Nav.TButton');self.next_button.pack(side='left',padx=2)
        ttk.Separator(bar,orient='vertical').pack(side='left',fill='y',padx=5)
        self.button(bar,'Zoom out',lambda:self.zoom(-1),icon_name='zoomout',icon_only=True,tip='Zoom out (Ctrl+−)').pack(side='left'); self.zoomvar=tk.StringVar(value='Fit width'); self.zoom_entry=ttk.Combobox(bar,width=10,textvariable=self.zoomvar,values=['Fit width','Fit page','50%','75%','100%','125%','150%','200%','300%','400%']);self.zoom_entry.pack(side='left',padx=2);self.zoom_entry.bind('<<ComboboxSelected>>',lambda e:self.guard(self.apply_zoom));self.zoom_entry.bind('<Return>',lambda e:self.guard(self.apply_zoom));self.button(bar,'Zoom in',lambda:self.zoom(1),icon_name='zoomin',icon_only=True,tip='Zoom in (Ctrl++)').pack(side='left')
        self.button(bar,'Fit width',self.fit,icon_only=True,tip='Fit width (Ctrl+0)').pack(side='left');self.button(bar,'Fit page',self.fit_page,icon_only=True).pack(side='left');self.button(bar,'Rotate ↻',lambda:self.modify('rotate',90),icon_only=True,tip='Rotate page clockwise').pack(side='left')
        self.scroll_mode_button=self.button(bar,'Continuous',self.toggle_continuous,icon_name='scroll',tip='Switch continuous / single-page view');self.scroll_mode_button.pack(side='left');tools=self.button(bar,'Tools',lambda:self.popup(bar),icon_name='more',icon_only=True,tip='More PDF tools');tools.pack(side='right');
        marks=tk.Frame(self.viewer,bg=PANEL,padx=10,pady=3);marks.pack(fill='x');self.toolbuttons={}
        for name,mode in [('Select','select'),('Hand','pan'),('Pen','pen'),('Highlight','highlight'),('Underline','underline'),('Eraser','erase'),('Text','text'),('Note','note')]:
            btn=self.button(marks,name,lambda m=mode:self.set_tool(m));btn.pack(side='left',padx=2);self.toolbuttons[mode]=btn
        ttk.Separator(marks,orient='vertical').pack(side='left',fill='y',padx=5)
        self.button(marks,'Shapes ▾',self.shape_menu).pack(side='left');self.button(marks,'Undo',self.undo).pack(side='left');self.button(marks,'Redo',self.redo).pack(side='left');
        self.searchvar=tk.StringVar(); self.button(bar,'Find',self.search,icon_name='find',icon_only=True,tip='Find next match (Ctrl+F to search)').pack(side='right');se=ttk.Entry(bar,textvariable=self.searchvar,width=12);se.pack(side='right',padx=4);self.search_entry=se;se.bind('<Return>',lambda e:self.guard(self.search))
        options=tk.Frame(self.viewer,bg=PANEL,padx=12,pady=3);self.mark_options=options
        tk.Label(options,text='Ink',bg=PANEL,fg=SUB).pack(side='left',padx=(2,5))
        for color in ['#172333','#1668d9','#d32f38','#15803d','#8734b8']:
            tk.Button(options,bg=color,activebackground=color,width=2,relief='flat',command=lambda c=color:self.choose_ink(c)).pack(side='left',padx=2)
        self.button(options,'Custom',self.custom_color).pack(side='left');tk.Label(options,text='Width',bg=PANEL,fg=SUB).pack(side='left',padx=(10,3));self.widthvar=tk.StringVar(value=str(self.stroke_width));ww=ttk.Combobox(options,textvariable=self.widthvar,width=4,state='readonly',values=['1','2','3','5','8','12']);ww.pack(side='left');ww.bind('<<ComboboxSelected>>',lambda e:setattr(self,'stroke_width',float(self.widthvar.get())))
        tk.Label(options,text='Highlight',bg=PANEL,fg=SUB).pack(side='left',padx=(12,4))
        for color in ['#f4cf39','#92d572','#f59bc5','#75c8f2']:
            tk.Button(options,bg=color,activebackground=color,width=2,relief='flat',command=lambda c=color:self.choose_highlight(c)).pack(side='left',padx=2)
        # Shapes remain in the annotation toolbar.
        self.body=tk.Frame(self.viewer,bg=DESK);self.body.pack(fill='both',expand=True)
        self.side=tk.Frame(self.body,bg=PANEL,width=180);self.side.pack(side='left',fill='y');self.side.pack_propagate(False);tk.Label(self.side,text='PAGES',font=('Segoe UI',9,'bold'),fg=SUB,bg=PANEL).pack(anchor='w',padx=14,pady=12)
        self.thumbcanvas=tk.Canvas(self.side,bg=PANEL,highlightthickness=0,width=160); ts=ttk.Scrollbar(self.side,orient='vertical',command=self.thumbcanvas.yview); self.thumbcanvas.configure(yscrollcommand=ts.set);ts.pack(side='right',fill='y');self.thumbcanvas.pack(side='left',fill='both',expand=True);self.thumbframe=tk.Frame(self.thumbcanvas,bg=PANEL);self.thumbcanvas.create_window(0,0,anchor='nw',window=self.thumbframe);self.thumbframe.bind('<Configure>',lambda e:self.thumbcanvas.configure(scrollregion=self.thumbcanvas.bbox('all')));self.thumbcanvas.bind('<MouseWheel>',lambda e:self.thumbcanvas.yview_scroll(-int(e.delta/120),'units'))
        pane=tk.Frame(self.body,bg=DESK);pane.pack(side='left',fill='both',expand=True);pane.rowconfigure(0,weight=1);pane.columnconfigure(0,weight=1)
        self.canvas=tk.Canvas(pane,bg=DESK,highlightthickness=0,yscrollincrement=1,xscrollincrement=1);vs=ttk.Scrollbar(pane,orient='vertical',command=self.vertical_scroll);hs=ttk.Scrollbar(pane,orient='horizontal',command=self.canvas.xview);self.vscroll=vs;self.canvas.configure(xscrollcommand=hs.set,yscrollcommand=self.on_scroll);self.canvas.grid(row=0,column=0,sticky='nsew');vs.grid(row=0,column=1,sticky='ns');hs.grid(row=1,column=0,sticky='ew');self.canvas.bind('<Configure>',self.resize);self.canvas.bind('<MouseWheel>',self.wheel);self.canvas.bind('<Button-4>',lambda e:self.wheel(e));self.canvas.bind('<Button-5>',lambda e:self.wheel(e));self.canvas.bind('<Enter>',lambda e:self.canvas.focus_set() if self.root.focus_get() is None else None);self.canvas.bind('<ButtonPress-1>',self.start_selection);self.canvas.bind('<B1-Motion>',self.drag_selection);self.canvas.bind('<ButtonRelease-1>',lambda e:self.guard(lambda:self.end_selection(e)))
        bottom=tk.Frame(self.viewer,bg=PANEL,padx=14,pady=7);bottom.pack(fill='x'); self.status=tk.Label(bottom,text='Local workspace • No uploads',bg=PANEL,fg=SUB,anchor='w');self.status.pack(side='left',fill='x',expand=True);self.zoomlabel=tk.Label(bottom,text='Fit',bg=PANEL,fg=SUB);self.zoomlabel.pack(side='right',padx=8)
        self.rebuild_tabs(); self.show();self.install_drop(self.canvas)
        if self.home_mode:self.open_home(self.home_section)
        if not self.sidebar:self.side.pack_forget()
    def bindings(self):
        self.root.bind('<Control-c>',self.handle_copy)
        self.root.bind('<Destroy>',self.on_destroy,add='+')
        for key,action in {'<Up>':'up','<Down>':'down','<Prior>':'pageup','<Next>':'pagedown','<Home>':'home','<End>':'end','<Control-Home>':'home','<Control-End>':'end','<space>':'pagedown','<Shift-space>':'pageup'}.items():self.root.bind(key,lambda e,a=action:self.navigation_key(e,a))
        for key,fn in {'<Control-o>':self.open_dialog,'<Control-p>':self.print_pdf,'<Control-s>':self.save,'<Control-w>':self.close_tab,'<Control-z>':self.undo,'<Control-y>':self.redo,'<Control-f>':self.focus_find,'<Escape>':self.cancel_tool,'<Control-0>':self.fit,'<Control-1>':self.actual_size,'<Control-plus>':lambda:self.zoom(1),'<Control-equal>':lambda:self.zoom(1),'<Control-minus>':lambda:self.zoom(-1)}.items(): self.root.bind(key,lambda e,f=fn:(self.guard(f),'break')[1])
    def popup(self,bar):
        m=tk.Menu(self.root,tearoff=False,bg=PANEL,fg=INK,activebackground=LINE,activeforeground=INK)
        groups=[ [('Actual size (100%)',self.actual_size)], [('Highlight area',lambda:self.set_tool('highlight')),('Add note',lambda:self.set_tool('note')),('Add text annotation',lambda:self.set_tool('text')),('Copy page text',self.copy_text)], [('Rotate right',lambda:self.modify('rotate',90)),('Rotate left',lambda:self.modify('rotate',-90)),('Delete current page',self.delete_page),('Insert blank page',lambda:self.modify('blank')),('Extract / reorder pages…',self.extract),('Merge PDFs…',self.merge),('Images to PDF…',self.images_pdf)], [('Export page as PNG…',self.export_png),('Export document text…',self.export_text),('Lossless compress…',self.compress),('Password-protected copy…',self.protect),('Print…',self.print_pdf),('Register Windows Open with…',self.register_open_with)], [('About PDFJai',self.about_pdfjai)]]
        for i,g in enumerate(groups):
            if i:m.add_separator()
            for title,fn in g:m.add_command(label=title,command=lambda f=fn:self.guard(f))
        m.tk_popup(self.root.winfo_pointerx(),bar.winfo_rooty()+bar.winfo_height())
    def about_pdfjai(self):
        existing=getattr(self,'about_window',None)
        if existing is not None and existing.winfo_exists():
            existing.lift();existing.focus_set();return existing
        w=tk.Toplevel(self.root);self.about_window=w;w.title('About PDFJai');w.transient(self.root);w.configure(bg=PANEL);w.resizable(False,False)
        box=tk.Frame(w,bg=PANEL,padx=38,pady=28);box.pack(fill='both',expand=True)
        tk.Label(box,image=self.brand_photo,bg=PANEL).pack(pady=(0,5))
        header=tk.Frame(box,bg=PANEL);header.pack()
        tk.Label(header,text='PDF',font=('Segoe UI',28,'bold'),bg=PANEL,fg=INK).pack(side='left');tk.Label(header,text='Jai',font=('Segoe UI',28,'bold'),bg=PANEL,fg=ACC).pack(side='left')
        tk.Label(box,text='Version '+VERSION,bg=PANEL,fg=SUB,font=('Segoe UI',10)).pack(pady=(0,20))
        tk.Label(box,text='Designed and developed by',bg=PANEL,fg=SUB,font=('Segoe UI',10)).pack(pady=(0,5))
        tk.Label(box,text=CREATOR,bg=PANEL,fg=INK,font=('Segoe UI',18,'bold')).pack(pady=(0,8))
        tk.Label(box,text='Copyright '+COPYRIGHT+'.',bg=PANEL,fg=INK,font=('Segoe UI',10)).pack()
        self.about_text=tk.Label(box,text='All rights reserved for original application materials.',bg=PANEL,fg=SUB,font=('Segoe UI',9),wraplength=400,justify='center');self.about_text.pack(pady=(5,20))
        ttk.Separator(box).pack(fill='x')
        tk.Label(box,text='Professional PDF tools. Simply free.',bg=PANEL,fg=INK,font=('Segoe UI',11)).pack(pady=(18,5))
        tk.Label(box,text='Private by design. Powerful by choice.',bg=PANEL,fg=SUB,font=('Segoe UI',9)).pack(pady=(0,12))
        self.legal_link=tk.Button(box,text='Legal information · Open-source licenses',bg=PANEL,fg=SUB,activebackground=PANEL,activeforeground=ACC,bd=0,highlightthickness=1,highlightbackground=PANEL,highlightcolor=ACC,font=('Segoe UI',9,'underline'),cursor='hand2',command=lambda:self.show_legal(w));self.legal_link.pack(pady=(0,16))
        self.button(box,'Close',w.destroy,True).pack()
        w.bind('<Escape>',lambda e:w.destroy());w.update_idletasks();w.geometry(f'+{max(0,self.root.winfo_rootx()+(self.root.winfo_width()-w.winfo_reqwidth())//2)}+{max(0,self.root.winfo_rooty()+(self.root.winfo_height()-w.winfo_reqheight())//2)}');return w
    def show_legal(self,parent):
        existing=getattr(self,'legal_window',None)
        if existing is not None and existing.winfo_exists():
            existing.lift();existing.focus_set();return existing
        w=tk.Toplevel(parent);self.legal_window=w;w.title('PDFJai — Legal information');w.transient(parent);w.configure(bg=PANEL);w.resizable(False,False)
        box=tk.Frame(w,bg=PANEL,padx=25,pady=22);box.pack(fill='both',expand=True)
        tk.Label(box,text='Legal information',bg=PANEL,fg=INK,font=('Segoe UI',18,'bold')).pack(anchor='w',pady=(0,12))
        tk.Label(box,text=(ASSETS/'COPYRIGHT.txt').read_text(encoding='utf-8'),bg=PANEL,fg=INK,font=('Segoe UI',10),justify='left',wraplength=440).pack(anchor='w',pady=(0,15))
        row=tk.Frame(box,bg=PANEL);row.pack(fill='x');self.licenses_button=self.button(row,'Open-source licenses',lambda:self.show_licenses(w));self.licenses_button.pack(side='left');self.button(row,'Close',w.destroy,True).pack(side='right')
        w.bind('<Escape>',lambda e:w.destroy());return w
    def show_licenses(self,parent):
        w=tk.Toplevel(parent);w.title('PDFJai — Open-source licenses');w.geometry('760x540');w.transient(parent)
        frame=tk.Frame(w,bg=PANEL);frame.pack(fill='both',expand=True,padx=12,pady=12);text=tk.Text(frame,wrap='word',bg=PANEL,fg=INK,font=('Consolas',10));scroll=ttk.Scrollbar(frame,command=text.yview);text.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');text.pack(fill='both',expand=True);text.insert('1.0',(ASSETS/'THIRD_PARTY_NOTICES.txt').read_text(encoding='utf-8',errors='replace'));text.configure(state='disabled');self.button(w,'Close',w.destroy).pack(pady=(0,10));w.bind('<Escape>',lambda e:w.destroy());return w
    def theme(self):
        self.dark=not self.dark;self.local.data['dark']=self.dark;self.local.save();globals().update(DARK if self.dark else LIGHT);self.cancel_thumbs();self.make_ui()
    def toggle_sidebar(self):
        self.sidebar=not self.sidebar
        if self.sidebar:self.side.pack(side='left',fill='y',before=self.body.winfo_children()[-1])
        else:self.side.pack_forget()
    def rebuild_tabs(self):
        self.tabs.rebuild()
    def select_tab(self,i):
        if not 0<=i<len(self.docs):return
        if self.home_mode or self.index!=i:
            self.remember_current();self.index=i;self.open_viewer();self.query='';self.matches=[];self.match_idx=-1;self.rebuild_tabs();self.show()
    def close_tab_at(self,i):
        if not 0<=i<len(self.docs):return
        # Closing an inactive tab must never accidentally close the active one.
        previous=self.doc;was_home=self.home_mode;target=self.docs[i]
        if target.dirty:
            self.select_tab(i)
            if not self.can_close(target):return
        if target.path:self.local.remember(target.path,target.page)
        self.docs.pop(i)
        if previous is not target and any(d is previous for d in self.docs):
            self.index=next(j for j,d in enumerate(self.docs) if d is previous)
        else:self.index=min(i,len(self.docs)-1)
        self.query='';self.matches=[];self.match_idx=-1
        if not self.docs:self.show()
        elif was_home:self.open_home(self.home_section)
        else:self.open_viewer();self.rebuild_tabs();self.show()
    def open_dialog(self):
        for p in fd.askopenfilenames(filetypes=[('PDF document','*.pdf')],parent=self.root):self.guard(lambda p=p:self.open_path(p))
    def load_file(self,p):
        data=Path(p).read_bytes();pw=None
        try: out,protected=core.opened(data)
        except PermissionError:
            pw=sd.askstring(APP,'PDF password:',show='*',parent=self.root)
            if pw is None:raise ValueError('Opening cancelled.')
            out,protected=core.opened(data,pw)
        return out,pw,protected
    def open_path(self,p):
        p=str(Path(p).resolve())
        for i,d in enumerate(self.docs):
            if d.path==p:self.remember_current();self.index=i;self.open_viewer();self.rebuild_tabs();self.show();return
        data,pw,prot=self.load_file(p);self.new(data,p,pw,prot)
    def new(self,data,path=None,pw=None,prot=False):
        test=pdfium.PdfDocument(data); count=len(test);test.close()
        if not count:raise ValueError('Document has no pages.')
        self.remember_current();self.docs.append(Document(data,path,pw,prot,page=min(count-1,self.local.position(path)) if path else 0,saved=data if path else None));self.index=len(self.docs)-1;self.open_viewer();self.query='';self.matches=[];self.rebuild_tabs();self.show();self.remember_current()
    def require(self):
        if not self.doc:raise ValueError('Open a PDF first.')
        if self.home_mode:self.open_viewer();self.rebuild_tabs();self.show()
        return self.doc
    def cancel_thumbs(self):
        if self.thumbs_job:
            self.root.after_cancel(self.thumbs_job);self.thumbs_job=None
    def release_render(self):
        if self.bitmap:self.bitmap.close();self.bitmap=None
        if self.render_page:self.render_page.close();self.render_page=None
    def show(self):
        self.cancel_thumbs(); self.release_render(); self.clear_pages()
        if self.pdf:self.pdf.close();self.pdf=None
        self.cancel_tool();
        for child in self.canvas.winfo_children():child.destroy()
        self.canvas.delete('all');self.thumbs=[];self.thumb_buttons={}
        for w in self.thumbframe.winfo_children():w.destroy()
        if not self.doc:
            self.total.config(text='/ —');self.pagevar.set('');self.status.config(text='Local workspace • No uploads');self.open_home();return
        self.pdf=pdfium.PdfDocument(self.doc.data);self.doc.page=max(0,min(self.doc.page,len(self.pdf)-1));self.root.update_idletasks();self.cancel_resize();self.draw();self.load_thumbs(0)
    def dpi_scale(self):
        # Tk canvas coordinates are native pixels in the DPI-aware Windows process.
        return max(.75, min(4., self.root.winfo_fpixels('1i') / 72.))
    def handle_copy(self,e):
        if not self.home_mode and e.widget is self.canvas and self.selected_text:self.copy_selection();return 'break'
    def cancel_resize(self):
        if self.resize_job:
            self.root.after_cancel(self.resize_job);self.resize_job=None
    def on_destroy(self,e):
        if e.widget is self.root:
            self.cancel_resize();self.cancel_thumbs();self.clear_pages()
    def resize(self,e):
        if self.resize_job:self.root.after_cancel(self.resize_job)
        self.resize_job=self.root.after(100,self.finish_resize)
    def finish_resize(self):
        self.resize_job=None
        if not self.home_mode and self.doc and not self.origin:self.guard(lambda:self.draw(reset=False))
    def load_thumbs(self,i):
        self.thumbs_job=None
        if not self.pdf:return
        # Limit initial work on long textbooks. Jump to any page using the page field.
        limit=min(len(self.pdf),200)
        if i>=limit:
            if len(self.pdf)>limit:tk.Label(self.thumbframe,text='More pages: use\npage number above',fg=SUB,bg=PANEL).pack(pady=8)
            return
        p=self.pdf[i];bm=p.render(scale=min(115/p.get_size()[0],145/p.get_size()[1]));photo=ImageTk.PhotoImage(bm.to_pil());bm.close();p.close();self.thumbs.append(photo)
        b=tk.Button(self.thumbframe,image=photo,text=str(i+1),compound='top',highlightthickness=0,bg=LINE if i==self.doc.page else PANEL,fg=INK,activebackground=LINE,relief='flat',borderwidth=0,pady=6,padx=12,command=lambda j=i:self.goto(j));b.pack(fill='x',padx=5,pady=2);self.thumb_buttons[i]=b;b.bind('<MouseWheel>',lambda e:self.thumbcanvas.yview_scroll(-int(e.delta/120),'units'));self.thumbs_job=self.root.after(12,lambda:self.guard(lambda:self.load_thumbs(i+1)))
    def goto(self,p):
        d=self.require();target=max(0,min(p,len(self.pdf)-1));self.cancel_tool()
        if self.continuous and d.view_mode!='page' and self.layout and self.layout_pdf is self.pdf:
            if self.scroll_job:self.root.after_cancel(self.scroll_job);self.scroll_job=None
            self.scroll_busy=True
            try:
                self.canvas.yview_moveto(max(0,(self.layout[target][1]-16)/self.region[1]));self.activate_page(target);self.render_visible(update_current=False);self.update_page_status();self.canvas.delete('search');self.mark_search()
            finally:self.scroll_busy=False
        else:d.page=target;self.draw()
        self.canvas.focus_set();self.pagevar.set(str(self.doc.page+1))
    def go(self,n):self.goto(self.require().page+n)
    def jump(self):self.goto(int(self.pagevar.get())-1)
    def zoom(self,n,anchor=None):
        d=self.require();d.zoom=max(.10,min(8,self.scale/self.dpi_scale()*(1.2 if n>0 else 1/1.2)));d.view_mode='manual';self.draw(reset=False,anchor=anchor)
    def apply_zoom(self):
        choice=self.zoomvar.get().strip().lower()
        if choice=='fit width':return self.fit()
        if choice=='fit page':return self.fit_page()
        value=float(choice.rstrip('%'))
        if not math.isfinite(value) or not 10<=value<=800:raise ValueError('Enter a zoom between 10% and 800%.')
        d=self.require();d.zoom=value/100;d.view_mode='manual';self.draw(reset=False)
    def fit(self):
        self.require().view_mode='width';self.draw()
    def fit_page(self):
        self.require().view_mode='page';self.draw()
    def actual_size(self):
        d=self.require();d.view_mode='manual';d.zoom=1.;self.draw()
    def vertical_scroll(self,*args):
        if args and args[0]=='scroll' and len(args)==3 and args[2]=='units':self.scroll_pixels(int(args[1])*48)
        else:self.canvas.yview(*args)
    def scroll_pixels(self,pixels):
        if self.home_mode or not self.doc:return
        if not self.continuous or self.doc.view_mode=='page':
            first,last=self.canvas.yview()
            if pixels<0 and first<=.00001:self.go(-1);return
            if pixels>0 and last>=.99999:self.go(1);return
        self.canvas.yview_scroll(round(pixels),'units')
    def navigation_key(self,e,action):
        if self.home_mode or not self.doc:return
        if isinstance(e.widget,(tk.Entry,ttk.Entry,ttk.Combobox,tk.Text,ttk.Button,tk.Button)):return
        if action in ('home','end'):self.guard(lambda:self.goto(0 if action=='home' else len(self.pdf)-1))
        else:self.guard(lambda:self.scroll_pixels({'up':48,'down':48,'pageup':max(48,self.canvas.winfo_height()-64),'pagedown':max(48,self.canvas.winfo_height()-64)}[action]*(-1 if action in ('up','pageup') else 1)))
        return 'break'
    def wheel(self,e):
        delta=120 if getattr(e,'num',None)==4 else -120 if getattr(e,'num',None)==5 else getattr(e,'delta',0)
        if not delta:return 'break'
        if e.state&4:self.guard(lambda:self.zoom(1 if delta>0 else -1,(e.x,e.y)))
        elif e.state&1:self.canvas.xview_scroll(round(-delta/120*120),'units')
        else:self.guard(lambda:self.scroll_pixels(-delta/120*120))
        return 'break'
    def search(self):
        d=self.require();q=self.searchvar.get().strip()
        if not q:return
        # Search forward from current page; repeat cycles through matches, one page at a time.
        if q!=self.query:self.query=q;self.matches=[];self.match_idx=-1
        if self.matches and self.match_idx+1<len(self.matches):self.match_idx+=1;self.mark_search();return
        start=(d.page+1)%len(self.pdf) if self.matches else d.page
        self.matches=[]
        for offset in range(len(self.pdf)):
            idx=(start+offset)%len(self.pdf);p=self.pdf[idx];t=p.get_textpage();s=t.search(q);matches=[]
            while True:
                hit=s.get_next()
                if hit is None:break
                matches.append(hit)
                if len(matches)>=1000:break
            s.close();t.close();p.close()
            if matches:self.matches=matches;self.match_idx=0;d.page=idx;self.draw();return
        self.match_idx=-1;self.status.config(text=f'No results for “{q}”. Scanned pages may need OCR.')
    def mark_search(self):
        self.canvas.delete('search');
        if not self.query or not self.render_page:return
        t=self.render_page.get_textpage();s=t.search(self.query);actual=[]
        while True:
            hit=s.get_next()
            if hit is None or len(actual)>=1000:break
            actual.append(hit)
        s.close();self.matches=actual
        if actual:
            self.match_idx=max(0,min(self.match_idx,len(actual)-1));start,count=actual[self.match_idx];conv=self.bitmap.get_posconv(self.render_page);x,y=self.offset
            for k in range(t.count_rects(start,count)):
                l,b,r,top=t.get_rect(k);a,c=conv.to_bitmap(l,b);u,v=conv.to_bitmap(r,top);self.canvas.create_rectangle(x+min(a,u),y+min(c,v),x+max(a,u),y+max(c,v),outline='#d88b16',width=2,tags='search')
            self.status.config(text=f'Find “{self.query}” • page {self.doc.page+1} • match {self.match_idx+1}/{len(actual)} on page')
        t.close()
    def modify(self,action,value=None):d=self.require();d.change(core.edit(d.data,action,d.page,value));self.rebuild_tabs();self.show()
    def delete_page(self):
        if mb.askyesno(APP,'Delete the current page? You can undo this.',parent=self.root):self.modify('delete')
    def undo(self):self.require().undo();self.rebuild_tabs();self.show()
    def redo(self):self.require().redo();self.rebuild_tabs();self.show()
    def choose_ink(self,color):
        self.pen_color=color
        if self.doc and self.tool not in ('pen','line','rectangle','ellipse','underline','strike','text'):self.set_tool('pen')
        self.status.config(text='Ink color '+color)
    def choose_highlight(self,color):
        self.highlight_color=color
        if self.doc:self.set_tool('highlight')
    def custom_color(self):
        _,c=colorchooser.askcolor(self.pen_color,parent=self.root)
        if c:self.choose_ink(c)
    def shape_menu(self):
        m=tk.Menu(self.root,tearoff=False)
        for label,mode in [('Line','line'),('Rectangle','rectangle'),('Ellipse','ellipse'),('Strikethrough','strike')]:m.add_command(label=label,command=lambda t=mode:self.guard(lambda:self.set_tool(t)))
        m.tk_popup(self.root.winfo_pointerx(),self.root.winfo_pointery())
    def set_tool(self,tool):
        self.require();self.cancel_tool();self.tool=tool
        self.canvas.config(cursor='fleur' if tool=='pan' else 'xterm' if tool=='select' else 'crosshair')
        if tool in ('pen','highlight','line','rectangle','ellipse','underline','strike','text'):self.mark_options.pack(fill='x',before=self.body)
        if tool in self.toolbuttons:self.toolbuttons[tool].configure(style='Primary.TButton',image=self.keep_icon({'select':'select','pan':'hand','pen':'pen','highlight':'highlight','underline':'underline','erase':'erase','text':'text','note':'note'}[tool], '#281014' if self.dark else '#ffffff',size=20))
        instructions={'select':'Drag over text, then Ctrl+C to copy','pan':'Drag to pan','pen':'Draw freely with mouse or stylus','erase':'Click a markup to remove it','highlight':'Drag over text or area','underline':'Drag along text','strike':'Drag along text','line':'Drag to draw a line','rectangle':'Drag to draw a rectangle','ellipse':'Drag to draw an ellipse','note':'Click to add a note','text':'Click or drag to add text'}
        self.status.config(text=instructions[tool]+' • Esc to exit tool')
    def cancel_tool(self):
        self.tool=None;self.origin=None;self.selection=None;self.stroke=[];self.canvas.delete('selection');self.canvas.config(cursor='')
        for mode,b in self.toolbuttons.items():b.configure(style='TButton',image=self.keep_icon({'select':'select','pan':'hand','pen':'pen','highlight':'highlight','underline':'underline','erase':'erase','text':'text','note':'note'}[mode],size=20))
        self.mark_options.pack_forget()
    def canvas_point(self,e):return (self.canvas.canvasx(e.x),self.canvas.canvasy(e.y))
    def page_point(self,p):
        x,y=self.offset;w,h=self.photo.width(),self.photo.height();return self.bitmap.get_posconv(self.render_page).to_page(round(max(0,min(w,p[0]-x))),round(max(0,min(h,p[1]-y))))
    def inside_page(self,p):
        x,y=self.offset;return self.photo and x<=p[0]<=x+self.photo.width() and y<=p[1]<=y+self.photo.height()
    def start_selection(self,e):
        if self.tool=='pan':self.canvas.scan_mark(e.x,e.y)
        elif (self.tool or self.doc) and self.target_click(e):
            if not self.tool:self.set_tool('select')
            self.canvas.focus_set();self.canvas.delete('textsel');self.selected_text=''
            self.origin=self.canvas_point(e);self.stroke=[self.origin]
    def drag_selection(self,e):
        if self.tool=='pan':self.canvas.scan_dragto(e.x,e.y,gain=1);return
        if not self.origin:return
        x,y=self.origin;u,v=self.canvas_point(e);ox,oy=self.offset;u=max(ox,min(ox+self.photo.width(),u));v=max(oy,min(oy+self.photo.height(),v))
        if self.tool=='pen':
            px,py=self.stroke[-1];self.canvas.create_line(px,py,u,v,fill=self.pen_color,width=max(1,self.stroke_width*self.scale),capstyle='round',tags='selection');self.stroke.append((u,v));return
        self.canvas.delete('selection')
        if self.tool=='line':self.canvas.create_line(x,y,u,v,fill=self.pen_color,width=max(1,self.stroke_width*self.scale),tags='selection')
        elif self.tool=='ellipse':self.canvas.create_oval(x,y,u,v,outline=self.pen_color,width=max(1,self.stroke_width*self.scale),tags='selection')
        elif self.tool not in ('erase','note'):self.canvas.create_rectangle(x,y,u,v,outline=self.highlight_color if self.tool=='highlight' else self.pen_color,width=2,dash=(4,3),tags='selection')
    def end_selection(self,e):
        if not self.origin or not self.tool:return
        start=self.origin;end=self.canvas_point(e);tool=self.tool;stroke=self.stroke;self.origin=None;self.stroke=[];self.canvas.delete('selection')
        if tool=='select':return self.select_text(start,end)
        p=self.page_point(start);q=self.page_point(end);rect=(min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1]));value={'tool':tool,'rect':rect,'color':self.highlight_color if tool=='highlight' else self.pen_color,'width':self.stroke_width}
        if tool=='erase':return self.commit_markup('erase',p,tool)
        if tool=='pen':
            pts=[self.page_point(t) for t in stroke+[end]]
            if len(pts)<2 or all(t==pts[0] for t in pts):return
            value['points']=pts
        elif tool=='line':
            if p==q:return
            value['points']=[p,q]
        elif tool in ('text','note'):
            text=sd.askstring(APP,'Annotation text:',parent=self.root)
            if not text:return
            if abs(end[0]-start[0])<5 or abs(end[1]-start[1])<5:
                value['rect']=(p[0],p[1]-24,p[0]+(24 if tool=='note' else 180),p[1])
            value['text']=text
        elif tool in ('underline','strike'):
            if abs(rect[2]-rect[0])<2:return
            if rect[3]-rect[1]<2:value['rect']=(rect[0],rect[1],rect[2],rect[1]+2)
        elif rect[2]-rect[0]<2 or rect[3]-rect[1]<2:return
        self.commit_markup('markup',value,tool)
    def commit_markup(self,action,value,tool):
        d=self.require();xf=self.canvas.xview()[0];yf=self.canvas.yview()[0];before=d.data
        d.change(core.edit(d.data,action,d.page,value))
        if d.data==before:self.status.config(text='No annotation found');return
        self.rebuild_tabs();self.show();self.canvas.xview_moveto(xf);self.canvas.yview_moveto(yf);self.set_tool(tool)
    def install_drop(self,w):
        if not hasattr(w,'drop_target_register'):return
        try:
            from tkinterdnd2 import DND_FILES
            w.drop_target_register(DND_FILES);w.dnd_bind('<<Drop>>',self.drop_files)
        except (ImportError,tk.TclError):pass
    def drop_files(self,e):
        for p in self.root.tk.splitlist(e.data):
            if p.lower().endswith('.pdf'):self.guard(lambda p=p:self.open_path(p))
        return 'copy'
    def create_menu(self):
        menu=tk.Menu(self.root,tearoff=False);menu.add_command(label='Blank A4 PDF',command=lambda:self.guard(self.create_blank));menu.add_command(label='PDF from images…',command=lambda:self.guard(self.images_pdf));menu.tk_popup(self.root.winfo_pointerx(),self.root.winfo_pointery())
    def focus_find(self):
        if self.home_mode and hasattr(self,'home_search_entry') and self.home_search_entry.winfo_exists():self.home_search_entry.focus_set();return
        if self.home_mode:return
        self.search_entry.focus_set()
    def copy_text(self):
        self.require();t=self.render_page.get_textpage();text=t.get_text_range();t.close();self.root.clipboard_clear();self.root.clipboard_append(text);self.status.config(text='Page text copied to clipboard')
    def export_text(self):
        d=self.require();p=fd.asksaveasfilename(defaultextension='.txt',initialfile=Path(d.name).stem+'.txt',filetypes=[('Text','*.txt')],parent=self.root)
        if p:
            parts=[]
            for i in range(len(self.pdf)):
                pg=self.pdf[i];t=pg.get_textpage();parts.append(t.get_text_range());t.close();pg.close()
            core.atomic_write(p,'\n\n'.join(parts).encode('utf-8'));self.status.config(text='Text exported')
    def export_png(self):
        d=self.require();p=fd.asksaveasfilename(defaultextension='.png',initialfile=f'{Path(d.name).stem}-{d.page+1}.png',filetypes=[('PNG','*.png')],parent=self.root)
        if p:
            bm=self.render_page.render(scale=min(2,6000/max(self.render_page.get_size())));bm.to_pil().save(p);bm.close();self.status.config(text='Page exported as PNG')
    def extract(self):
        d=self.require();s=sd.askstring(APP,'Enter pages in desired order, e.g. 3,1-2,5:',initialvalue=str(d.page+1),parent=self.root)
        if s:
            if not mb.askyesno(APP,'Create a separate PDF? Document-level features such as bookmarks and signatures may not carry over.',parent=self.root):return
            self.new(core.select(d.data,core.page_indices(s,len(self.pdf))),pw=d.password,prot=d.protected)
    def merge(self):
        paths=fd.askopenfilenames(filetypes=[('PDF','*.pdf')],parent=self.root)
        if not paths:return
        # Native multi-select order may be platform-dependent; make order explicit.
        dialog=tk.Toplevel(self.root);dialog.title('Merge — order documents');dialog.geometry('650x380');dialog.transient(self.root);dialog.grab_set();items=list(paths);lb=tk.Listbox(dialog,font=('Segoe UI',10),selectmode='single');lb.pack(fill='both',expand=True,padx=14,pady=14)
        def update(i=0):
            lb.delete(0,'end');[lb.insert('end',Path(p).name) for p in items];lb.selection_set(i)
        def move(delta):
            if not lb.curselection():return
            i=lb.curselection()[0];j=i+delta
            if 0<=j<len(items):items[i],items[j]=items[j],items[i];update(j)
        def finish():
            loaded=[self.load_file(p) for p in items];protected=any(x[2] for x in loaded);pw=None
            if protected:
                pw=sd.askstring(APP,'Set a password for the merged PDF:',show='*',parent=dialog)
                if not pw:return
            data=core.merge([x[0] for x in loaded]);dialog.destroy();self.new(data,pw=pw,prot=protected)
        update();bar=ttk.Frame(dialog);bar.pack(fill='x',padx=14,pady=10);self.button(bar,'Move up',lambda:move(-1)).pack(side='left');self.button(bar,'Move down',lambda:move(1)).pack(side='left');self.button(bar,'Merge',finish,True).pack(side='right')
    def images_pdf(self):
        paths=fd.askopenfilenames(filetypes=[('Images','*.png *.jpg *.jpeg *.webp *.tif *.tiff *.bmp')],parent=self.root)
        if paths:self.new(core.images_to_pdf(paths))
    def compress(self):
        d=self.require();before=len(d.data);self.modify('compress');after=len(d.data);mb.showinfo(APP,f'Lossless compression: {(before-after)/1024:.1f} KB saved. Already compressed PDFs may not shrink.',parent=self.root)
    def protect(self):
        d=self.require();pw=sd.askstring(APP,'New PDF password (at least 8 characters):',show='*',parent=self.root)
        if not pw:return
        if len(pw)<8:raise ValueError('Choose at least 8 characters.')
        if pw!=sd.askstring(APP,'Confirm password:',show='*',parent=self.root):raise ValueError('Passwords do not match.')
        p=fd.asksaveasfilename(defaultextension='.pdf',initialfile=Path(d.name).stem+'-protected.pdf',filetypes=[('PDF','*.pdf')],parent=self.root)
        if p:
            if d.path and Path(p).resolve()==Path(d.path).resolve():raise ValueError('Choose a new filename to protect a copy.')
            from pypdf import PdfWriter
            core.atomic_write(p,core.serialize(PdfWriter(clone_from=core.read(d.data)),pw));self.status.config(text='AES-256 protected copy saved')
    def save(self):
        d=self.require();p=fd.asksaveasfilename(defaultextension='.pdf',initialfile=Path(d.name).stem+('-edited' if d.path else '')+'.pdf',filetypes=[('PDF','*.pdf')],parent=self.root)
        if not p:return False
        if any(x.path and Path(p).resolve()==Path(x.path).resolve() for x in self.docs):raise ValueError('Choose a different filename. PDFJai keeps open original files untouched.')
        data=d.data
        if d.protected:
            from pypdf import PdfWriter
            pw=d.password
            if not pw:pw=sd.askstring(APP,'Choose a password for this protected copy:',show='*',parent=self.root)
            if not pw:return False
            data=core.serialize(PdfWriter(clone_from=core.read(data)),pw);d.password=pw
        core.atomic_write(p,data);d.saved=d.data;d.last_saved_path=p;self.local.remember(p,d.page);self.rebuild_tabs();self.draw();self.status.config(text=f'Saved copy • {Path(p).name}');return True
    def print_pdf(self):
        d=self.require()
        PrintPanel(self.root,d.data,d.name,d.page,on_print=lambda:self.status.config(text='Print job sent to the selected printer'),dark=self.dark)
    def register_open_with(self):
        if not mb.askyesno(APP,'Add PDFJai to Windows Open with for PDF files? This will not change your default PDF viewer.',parent=self.root):return
        win.register_open_with();mb.showinfo(APP,'PDFJai registered. Right-click a PDF → Open with → PDFJai (or Choose another app). Windows Settings controls the default viewer. Keep PDFJai in its current folder.',parent=self.root)
    def can_close(self,d):
        if not d.dirty:return True
        answer=mb.askyesnocancel(APP,f'Save changes to {d.name} before closing?',parent=self.root)
        return False if answer is None else (self.save() if answer else True)
    def close_tab(self):
        if not self.home_mode and self.doc:self.close_tab_at(self.index)
    def quit(self):
        if self.docs:self.open_viewer()
        for i,d in enumerate(self.docs):
            self.index=i;self.remember_current();self.rebuild_tabs();self.show()
            if not self.can_close(d):self.rebuild_tabs();self.show();return
        self.cancel_resize();self.cancel_thumbs();self.release_render();self.clear_pages()
        if self.pdf:self.pdf.close()
        self.root.destroy()

def enable_windows_dpi_awareness():
    # Must be called before creating any Tk windows to avoid Windows bitmap scaling.
    if sys.platform != 'win32':return
    import ctypes
    try:
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):return
    except (AttributeError,OSError):pass
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(1)==0:return
    except (AttributeError,OSError):pass
    try:ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError,OSError):pass

def main():
    enable_windows_dpi_awareness()
    win.set_app_identity()
    try:
        from tkinterdnd2 import TkinterDnD,DND_FILES
        root=TkinterDnD.Tk()
    except (ImportError,tk.TclError):
        root=tk.Tk()
    a=App(root)
    a.install_drop(root)
    root.mainloop()
if __name__=='__main__':main()
