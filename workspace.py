"""Local workspace navigation, recent files and original line icons."""
import os, json, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog as fd, messagebox as mb
from datetime import datetime
from PIL import Image, ImageDraw, ImageTk

class LocalState:
    def __init__(self,path=None):
        self.path=Path(path or os.environ.get('PDFJAI_STATE_FILE') or (Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local'/'share'))/'PDFJai'/'workspace.json'))
        self.data={'recent':{},'favorites':[],'folders':[],'dark':False}
        try:
            d=json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(d,dict):
                for k,t in [('recent',dict),('favorites',list),('folders',list),('dark',bool)]:
                    if isinstance(d.get(k),t):self.data[k]=d[k]
            self.data['recent']={k:v for k,v in self.data['recent'].items() if isinstance(k,str) and isinstance(v,dict)}
            for k in ('favorites','folders'):self.data[k]=[x for x in self.data[k] if isinstance(x,str)]
        except (OSError,ValueError):pass
    def save(self):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True);p=self.path.with_suffix('.tmp');p.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(p,self.path)
        except OSError:pass
    def remember(self,path,page=0):
        if not path:return
        p=str(Path(path).resolve());self.data['recent'][p]={'page':max(0,int(page)),'opened':datetime.now().isoformat(timespec='seconds')}
        self.data['recent']=dict(sorted(self.data['recent'].items(),key=lambda x:str(x[1].get('opened','')),reverse=True)[:100]);self.save()
    def position(self,path):
        try:return max(0,int(self.data['recent'].get(path,{}).get('page',0)))
        except (TypeError,ValueError):return 0
    def toggle(self,key,path):
        a=self.data[key]
        if path in a:a.remove(path)
        else:a.append(path)
        self.save()

# Icons drawn at 3x size and downsampled; no external fonts or icon assets.
def icon(name,color,size=18):
    k=3;im=Image.new('RGBA',(24*k,24*k));d=ImageDraw.Draw(im)
    def line(points):d.line([(round(x*k),round(y*k)) for x,y in points],fill=color,width=2*k,joint='curve')
    def rect(x,y,u,v):line([(x,y),(u,y),(u,v),(x,v),(x,y)])
    def circ(x,y,r):d.ellipse(((x-r)*k,(y-r)*k,(x+r)*k,(y+r)*k),outline=color,width=2*k)
    if name=='home':line([(3,11),(12,3),(21,11)]);line([(6,10),(6,21),(10,21),(10,15),(14,15),(14,21),(18,21),(18,10)])
    elif name=='open':line([(3,19),(3,5),(10,5),(12,8),(20,8),(20,10)]);line([(3,19),(7,10),(22,10),(18,19),(3,19)])
    elif name=='save':line([(4,3),(17,3),(21,7),(21,21),(3,21),(3,3),(4,3)]);rect(8,3,16,9);rect(7,13,17,21)
    elif name=='print':rect(7,2,17,8);line([(7,17),(3,17),(3,8),(21,8),(21,17),(17,17)]);rect(7,13,17,22);line([(17,11),(18,11)])
    elif name in ('minus','plus','zoomin','zoomout','find'):
        if name in ('zoomin','zoomout','find'):circ(10,10,6);line([(15,15),(21,21)]);cx,cy=10,10
        else:cx,cy=12,12
        if name!='find':line([(cx-4,cy),(cx+4,cy)])
        if name in ('plus','zoomin'):line([(cx,cy-4),(cx,cy+4)])
    elif name=='fit':rect(6,3,18,21);line([(2,12),(9,12)]);line([(6,9),(2,12),(6,15)]);line([(22,12),(15,12)]);line([(18,9),(22,12),(18,15)])
    elif name=='page':rect(6,4,18,20);line([(2,7),(2,2),(7,2)]);line([(17,2),(22,2),(22,7)]);line([(2,17),(2,22),(7,22)]);line([(17,22),(22,22),(22,17)])
    elif name in ('up','down'):line([(5,15),(12,8),(19,15)] if name=='up' else [(5,9),(12,16),(19,9)])
    elif name=='scroll':rect(6,2,18,22);line([(9,7),(15,7)]);line([(9,12),(15,12)]);line([(9,17),(15,17)])
    elif name=='more':
        for x in (5,12,19):d.ellipse(((x-1.5)*k,10.5*k,(x+1.5)*k,13.5*k),fill=color)
    elif name=='moon':d.arc((3*k,3*k,21*k,21*k),45,305,fill=color,width=2*k);line([(18,5),(12,7),(10,12),(12,17),(18,19)])
    elif name=='sun':circ(12,12,5);line([(12,1),(12,4)]);line([(12,20),(12,23)]);line([(1,12),(4,12)]);line([(20,12),(23,12)]);line([(4,4),(6,6)]);line([(18,18),(20,20)]);line([(4,20),(6,18)]);line([(18,6),(20,4)])
    elif name=='pages':rect(3,3,21,21);line([(9,3),(9,21)]);line([(5,7),(7,7)]);line([(5,12),(7,12)])
    elif name=='erase':line([(3,15),(12,4),(22,13),(14,22),(9,22),(3,15)]);line([(8,10),(18,19)]);line([(14,22),(23,22)])
    elif name=='highlight':line([(4,18),(5,12),(15,2),(22,9),(12,19),(7,19),(4,22),(4,18)]);line([(11,6),(18,13)]);line([(3,23),(15,23)])
    elif name=='pen':
        line([(4,19),(5,13),(16,2),(22,8),(11,19),(4,21),(4,19)]);line([(13,5),(19,11)]);line([(5,13),(11,19)])
        if name=='highlight':line([(3,23),(14,23)])
        if name=='erase':line([(11,19),(22,19)])
    elif name=='text':line([(4,4),(20,4)]);line([(12,4),(12,20)]);line([(7,20),(17,20)])
    elif name=='note':rect(3,3,21,19);line([(8,19),(8,23),(13,19)]);line([(7,8),(17,8)]);line([(7,12),(15,12)])
    elif name=='underline':line([(6,3),(6,12),(8,15),(16,15),(18,12),(18,3)]);line([(4,21),(20,21)])
    elif name=='hand':line([(5,13),(5,8),(8,8),(8,4),(11,4),(11,2),(14,2),(14,5),(17,5),(17,8),(20,8),(20,16),(16,21),(9,21),(3,14),(5,13)])
    elif name=='select':line([(5,2),(19,14),(12,14),(16,21),(12,23),(8,15),(5,19),(5,2)])
    elif name in ('undo','redo','rotate'):
        pts=[(4,11),(7,5),(15,5),(20,10),(20,16),(15,20),(9,20)];arrow=[(4,3),(4,11),(12,11)]
        if name=='redo':pts=[(24-x,y) for x,y in pts];arrow=[(24-x,y) for x,y in arrow]
        line(pts);line(arrow)
    elif name=='star':line([(12,2),(15,9),(23,9),(17,14),(19,22),(12,17),(5,22),(7,14),(1,9),(9,9),(12,2)])
    elif name=='clock':circ(12,12,9);line([(12,6),(12,12),(16,15)])
    elif name=='tools':
        for x in (3,14):
            for y in (3,14):rect(x,y,x+7,y+7)
    elif name=='settings':circ(12,12,8);circ(12,12,3);line([(12,1),(12,4)]);line([(12,20),(12,23)]);line([(1,12),(4,12)]);line([(20,12),(23,12)])
    elif name=='merge':rect(2,2,12,15);rect(12,9,22,22);line([(5,19),(10,19)])
    elif name=='split':line([(3,3),(21,21)]);line([(21,3),(3,21)]);circ(4,20,3);circ(20,20,3)
    elif name=='compress':rect(6,6,18,18);line([(2,2),(6,6),(2,6)]);line([(22,22),(18,18),(22,18)])
    elif name=='image':rect(3,3,21,21);circ(8,8,2);line([(3,18),(10,11),(15,16),(18,13),(21,17)])
    elif name=='lock':rect(5,10,19,21);line([(8,10),(8,5),(10,3),(14,3),(16,5),(16,10)]);circ(12,15,1)
    elif name=='shape':rect(3,3,13,13);circ(15,15,6)
    else:line([(5,2),(15,2),(20,7),(20,22),(5,22),(5,2)]);line([(15,2),(15,7),(20,7)]);line([(8,12),(17,12)]);line([(8,16),(17,16)])
    return ImageTk.PhotoImage(im.resize((size,size),Image.Resampling.LANCZOS))

class WorkspaceMixin:
    def colors(self):
        # Running as __main__ uses its own globals; use the actual App module.
        import sys
        a=sys.modules[self.__class__.__module__]
        return a.PANEL,a.BG,a.INK,a.SUB,a.ACC,a.LINE
    def keep_icon(self,name,color=None,size=18):
        color=color or self.colors()[2];key=(name,color,size)
        if key not in self.icons:self.icons[key]=icon(name,color,size)
        return self.icons[key]
    def remember_current(self):
        if self.doc and self.doc.path:self.local.remember(self.doc.path,self.doc.page)
    def open_home(self,section='Home'):
        self.remember_current();self.cancel_thumbs();self.cancel_resize();self.home_mode=True;self.home_section=section
        self.viewer.pack_forget();self.home.pack(fill='both',expand=True);self.rebuild_tabs();self.build_home()
    def open_viewer(self):
        self.home_mode=False;self.home.pack_forget();self.viewer.pack(fill='both',expand=True)
    def build_home(self):
        panel,bg,ink,sub,acc,line=self.colors()
        for w in self.home.winfo_children():w.destroy()
        nav=tk.Frame(self.home,bg=bg,width=208,padx=12,pady=14);nav.pack(side='left',fill='y');nav.pack_propagate(False)
        main=tk.Frame(self.home,bg=panel);main.pack(side='left',fill='both',expand=True);self.install_drop(main)
        def navitem(title,ic,action,active=False):
            b=tk.Button(nav,text=title,image=self.keep_icon(ic,acc if active else sub),compound='left',anchor='w',padx=11,pady=9,bd=0,highlightthickness=0,relief='flat',bg=('#48252d' if self.dark else '#fce8e9') if active else bg,fg=acc if active else ink,activebackground=('#48252d' if self.dark else '#fce8e9'),activeforeground=acc,font=('Segoe UI',10),command=lambda:self.guard(action));b.pack(fill='x',pady=2)
        for title,ic in [('Home','home'),('Recent','clock'),('Favorites','star')]:navitem(title,ic,lambda t=title:self.open_home(t),self.home_section==title)
        tk.Label(nav,text='FILES',fg=sub,bg=bg,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=10,pady=(24,6))
        navitem('Your computer','open',lambda:self.open_home('Your computer'),self.home_section=='Your computer')
        for title in ('Downloads','Documents','Desktop'):
            navitem(title,'open',lambda t=title:self.browse_folder(Path.home()/t))
        navitem('Add folder','plus',self.add_folder)
        tk.Label(nav,text='WORKSPACE',fg=sub,bg=bg,font=('Segoe UI',9,'bold')).pack(anchor='w',padx=10,pady=(24,6))
        navitem('All tools','tools',lambda:self.open_home('All tools'),self.home_section=='All tools');navitem('Settings','settings',lambda:self.open_home('Settings'),self.home_section=='Settings')
        # Reserve sidebar footer space even when display scaling is high.
        self.copyright_box=tk.Button(nav,text='© 2026 PDFJai\nAbout & copyright',justify='left',anchor='w',padx=10,pady=8,bg=panel,fg=sub,activebackground=line,activeforeground=acc,relief='flat',bd=0,highlightthickness=1,highlightbackground=line,cursor='hand2',font=('Segoe UI',9),command=self.about_pdfjai);self.copyright_box.pack(side='bottom',fill='x',pady=(8,0),before=nav.winfo_children()[0]);
        content=tk.Frame(main,bg=panel,padx=30,pady=24);content.pack(fill='both',expand=True)
        section=self.home_section
        def title(t,subtitle=None):
            tk.Label(content,text=t,font=('Segoe UI',24,'bold'),bg=panel,fg=ink).pack(anchor='w')
            if subtitle:tk.Label(content,text=subtitle,font=('Segoe UI',10),bg=panel,fg=sub).pack(anchor='w',pady=(3,12))
        def actionbar():
            a=tk.Frame(content,bg=panel);a.pack(fill='x',pady=(10,18));self.button(a,'Open PDF',self.open_dialog,True,icon_name='open').pack(side='left');self.button(a,'Create PDF',self.create_blank,icon_name='plus').pack(side='left',padx=9);self.button(a,'From images',self.images_pdf,icon_name='image').pack(side='left')
        if section=='Settings':
            title('Settings','Control your local PDF workspace.')
            self.button(content,'Switch to '+('light' if self.dark else 'dark')+' mode',self.theme,icon_name='settings').pack(anchor='w',pady=8)
            self.button(content,'Register Windows Open with',self.register_open_with,icon_name='open').pack(anchor='w',pady=8)
            self.button(content,'About PDFJai / Copyright',self.about_pdfjai).pack(anchor='w',pady=8)
            self.button(content,'Clear recent files and reading history',self.clear_recents,icon_name='erase').pack(anchor='w',pady=8)
            tk.Label(content,text='Recent files and settings are stored only on this computer. No account, cloud, ads or telemetry.',bg=panel,fg=sub,wraplength=600,justify='left').pack(anchor='w',pady=16);return
        if section=='All tools':
            title('All PDF tools','Choose a task. Tools that need a document will ask you to open one.')
            self.tool_grid(content);return
        if section=='Your computer':
            title('Your computer','Browse local folders or pin a folder for quick access.');actionbar()
            folders=[str(Path.home()/x) for x in ('Downloads','Documents','Desktop')]+self.local.data['folders'];folders=list(dict.fromkeys(folders))
            for p in folders:
                r=tk.Frame(content,bg=panel);r.pack(fill='x',pady=4);self.button(r,Path(p).name or p,lambda p=p:self.browse_folder(p),icon_name='open').pack(side='left');tk.Label(r,text=p,bg=panel,fg=sub,anchor='w').pack(side='left',fill='x',expand=True)
                if p in self.local.data['folders']:self.button(r,'Remove',lambda p=p:self.remove_folder(p)).pack(side='right')
                ttk.Separator(content).pack(fill='x')
            return
        title('Your documents' if section=='Home' else section,'Open, read and organize PDFs — entirely on your computer.')
        actionbar()
        if section=='Home':
            tk.Label(content,text='Quick actions',font=('Segoe UI',12,'bold'),fg=ink,bg=panel).pack(anchor='w',pady=(0,8));r=tk.Frame(content,bg=panel);r.pack(fill='x',pady=(0,22))
            for i,(t,ic,fn) in enumerate([('Merge PDFs','merge',self.merge),('Extract pages','split',lambda:self.with_doc(self.extract)),('Compress','compress',lambda:self.with_doc(self.compress)),('All tools','tools',lambda:self.open_home('All tools'))]):
                r.columnconfigure(i,weight=1);b=ttk.Button(r,text=t,image=self.keep_icon(ic,acc,25),compound='top',style='Tile.TButton',command=lambda f=fn:self.guard(f));b.grid(row=0,column=i,sticky='ew',padx=(0,8))
        heading=tk.Frame(content,bg=panel);heading.pack(fill='x',pady=(0,7));tk.Label(heading,text='Favorite documents' if section=='Favorites' else 'Recent documents',font=('Segoe UI',13,'bold'),bg=panel,fg=ink).pack(side='left');self.button(heading,'Browse…',self.open_dialog).pack(side='right')
        self.home_search=tk.StringVar();entry=ttk.Entry(content,textvariable=self.home_search);self.home_search_entry=entry;entry.pack(fill='x',pady=(0,8));entry.insert(0,'');tk.Label(content,text='Search by filename or folder',bg=panel,fg=sub,font=('Segoe UI',9)).pack(anchor='w')
        tableframe=tk.Frame(content,bg=panel);tableframe.pack(fill='both',expand=True,pady=(5,0));self.recent_table=ttk.Treeview(tableframe,columns=('name','folder','opened','page'),show='headings',selectmode='browse',height=7)
        for col,label,width in [('name','Name',200),('folder','Folder',230),('opened','Last opened',125),('page','Page',52)]:self.recent_table.heading(col,text=label);self.recent_table.column(col,width=width,minwidth=45,stretch=col in ('name','folder'))
        sb=ttk.Scrollbar(tableframe,command=self.recent_table.yview);self.recent_table.config(yscrollcommand=sb.set);sb.pack(side='right',fill='y');self.recent_table.pack(fill='both',expand=True);self.install_drop(self.recent_table)
        self.recent_table.bind('<Double-1>',lambda e:self.guard(self.open_selected));self.recent_table.bind('<Return>',lambda e:self.guard(self.open_selected));self.home_search.trace_add('write',lambda *_:self.populate_recent());self.populate_recent()
        r=tk.Frame(content,bg=panel);r.pack(side='bottom',fill='x',pady=(8,0),before=tableframe);self.button(r,'Open selected',self.open_selected,True,icon_name='open').pack(side='left');self.button(r,'Toggle favorite',self.favorite_selected,icon_name='star').pack(side='left',padx=6);self.button(r,'Remove from list',self.remove_selected).pack(side='left');tk.Label(r,text='Double-click a file to open it',bg=panel,fg=sub,font=('Segoe UI',9)).pack(side='right')
    def populate_recent(self):
        if not self.recent_table.winfo_exists():return
        selected=self.selected_path() if hasattr(self,'recent_paths') else None;self.recent_table.delete(*self.recent_table.get_children());self.recent_paths={};q=self.home_search.get().casefold();recent=self.local.data['recent'];paths=self.local.data['favorites'] if self.home_section=='Favorites' else list(recent)
        for i,p in enumerate(paths):
            if q not in p.casefold():continue
            meta=recent.get(p,{});f=Path(p);name=('★ ' if p in self.local.data['favorites'] else '')+f.name
            if not f.is_file():name+=' (missing)'
            key=str(i);self.recent_paths[key]=p;self.recent_table.insert('','end',iid=key,values=(name,str(f.parent),str(meta.get('opened','')).replace('T',' ')[:16],self.local.position(p)+1))
            if p==selected:self.recent_table.selection_set(key)
    def selected_path(self):
        s=self.recent_table.selection();return self.recent_paths.get(s[0]) if s else None
    def open_selected(self):
        p=self.selected_path()
        if p:self.open_path(p)
    def favorite_selected(self):
        p=self.selected_path()
        if p:self.local.toggle('favorites',p);self.populate_recent()
    def remove_selected(self):
        p=self.selected_path()
        if p:
            if self.home_section=='Favorites':self.local.toggle('favorites',p)
            else:self.local.data['recent'].pop(p,None);self.local.save()
            self.populate_recent()
    def clear_recents(self):
        if mb.askyesno('PDFJai','Clear recent files and saved page positions? Your PDFs will not be deleted.',parent=self.root):self.local.data['recent'].clear();self.local.save()
    def browse_folder(self,p):
        if not Path(p).is_dir():p=Path.home()
        for f in fd.askopenfilenames(initialdir=p,filetypes=[('PDF document','*.pdf')],parent=self.root):self.guard(lambda f=f:self.open_path(f))
    def add_folder(self):
        p=fd.askdirectory(parent=self.root)
        if p and p not in self.local.data['folders']:self.local.toggle('folders',p);self.open_home('Your computer')
    def remove_folder(self,p):self.local.toggle('folders',p);self.open_home('Your computer')
    def create_blank(self):
        from pypdf import PdfWriter
        import pdfcore as core
        w=PdfWriter();w.add_blank_page(595.28,841.89);self.new(core.serialize(w))
    def with_doc(self,fn):
        if not self.doc:self.open_dialog()
        if self.doc:self.open_viewer();self.show();return fn()
    def tool_grid(self,content):
        panel,bg,ink,sub,acc,line=self.colors()
        groups=[('Organize',[('Merge PDFs','merge',self.merge),('Extract / reorder','split',self.extract),('Rotate page','rotate',lambda:self.modify('rotate',90)),('Delete page','erase',self.delete_page)]),('Create & convert',[('Blank A4','plus',self.create_blank),('Images to PDF','image',self.images_pdf),('Page to PNG','image',self.export_png),('Export text','text',self.export_text)]),('Annotate & protect',[('Pen','pen',lambda:self.set_tool('pen')),('Highlight','highlight',lambda:self.set_tool('highlight')),('Compress','compress',self.compress),('Password protect','lock',self.protect)]),('Output',[('Print PDF','print',self.print_pdf),('Save a copy','save',self.save)])]
        direct={'Merge PDFs','Blank A4','Images to PDF'}
        for name,items in groups:
            tk.Label(content,text=name,bg=panel,fg=ink,font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(13,6));row=tk.Frame(content,bg=panel);row.pack(fill='x')
            for i,(t,ic,fn) in enumerate(items):
                row.columnconfigure(i,weight=1,uniform='tile');ttk.Button(row,text=t,image=self.keep_icon(ic,acc,25),compound='top',style='Tile.TButton',command=lambda t=t,f=fn:self.guard(f if t in direct else lambda:self.with_doc(f))).grid(row=0,column=i,sticky='ew',padx=(0,8))
