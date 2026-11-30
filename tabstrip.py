"""Compact document tabs with bounded labels and explicit close buttons."""
import tkinter as tk
from tkinter import font as tkfont
from toolbar import Tooltip


def shorten_filename(name, measure, limit):
    """Keep the extension and leading filename; never change the real path."""
    if measure(name) <= limit:
        return name
    suffix = '.pdf' if name.lower().endswith('.pdf') else ''
    stem = name[:-len(suffix)] if suffix else name
    tail = '…' + suffix
    while stem and measure(stem + tail) > limit:
        stem = stem[:-1]
    return stem + tail


class DocumentTabs(tk.Frame):
    def __init__(self, parent, app):
        panel, bg, ink, sub, accent, line = app.colors()
        super().__init__(parent, bg=bg)
        self.app = app
        self.panel, self.bg, self.ink, self.sub, self.accent, self.line = panel, bg, ink, sub, accent, line
        self.tint = '#48252d' if app.dark else '#fce8e9'
        self.font = tkfont.Font(root=parent, family='Segoe UI', size=10)
        self.tab_width = max(172, self.font.measure('MMMMMMMMMMMMMMMM') + 58)
        self.tab_height = max(35, self.font.metrics('linespace')+17)
        self.home = self.button(self, 'Home', app.open_home, image=app.keep_icon('home',accent,17), compound='left', padx=12)
        self.home.pack(side='left', fill='y', padx=(0,6))
        self.menu_button = self.button(self, '▾', self.show_menu, padx=9)
        self.menu_button.pack(side='right', fill='y')
        Tooltip(self.menu_button, 'All open documents')
        self.right = self.button(self, '›', lambda:self.scroll(1), padx=8)
        self.right.pack(side='right', fill='y')
        Tooltip(self.right, 'More tabs to the right')
        self.left = self.button(self, '‹', lambda:self.scroll(-1), padx=8)
        self.left.pack(side='right', fill='y')
        Tooltip(self.left, 'More tabs to the left')
        self.canvas = tk.Canvas(self, bg=bg, height=self.tab_height, highlightthickness=0, bd=0, xscrollincrement=1)
        self.canvas.pack(side='left', fill='x', expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window(0,0,anchor='nw',window=self.inner)
        self.inner.bind('<Configure>', self.update_region)
        self.canvas.bind('<Configure>', self.update_region)
        self.canvas.bind('<MouseWheel>', lambda e:self.scroll(-1 if e.delta>0 else 1))
        self.cells=[]; self.labels=[]; self.closes=[]
        self.canvas.configure(xscrollcommand=self.update_buttons)

    def button(self,parent,text,command,background=None,foreground=None,**kw):
        background=background or self.bg;foreground=foreground or self.ink
        b=tk.Button(parent,text=text,command=lambda:self.app.guard(command),font=self.font,bg=background,fg=foreground,activebackground=self.tint,activeforeground=self.accent,bd=0,relief='flat',overrelief='flat',highlightthickness=0,takefocus=True,cursor='hand2',**kw)
        b.bind('<Enter>',lambda e:b.configure(bg=self.tint))
        b.bind('<Leave>',lambda e:b.configure(bg=background if b!=b.focus_get() else self.tint))
        b.bind('<FocusIn>',lambda e:b.configure(bg=self.tint))
        b.bind('<FocusOut>',lambda e:b.configure(bg=background))
        b.bind('<Return>',lambda e:(b.invoke(),'break')[1])
        return b

    def update_region(self,event=None):
        self.canvas.configure(scrollregion=(0,0,max(self.inner.winfo_reqwidth(),self.canvas.winfo_width()),self.tab_height))

    def update_buttons(self, first, last):
        self.left.configure(state='normal' if float(first)>0.001 else 'disabled')
        self.right.configure(state='normal' if float(last)<0.999 else 'disabled')

    def scroll(self,direction):
        self.canvas.xview_scroll(direction*self.tab_width,'units')

    def rebuild(self):
        app=self.app
        for w in self.inner.winfo_children():w.destroy()
        self.cells=[]; self.labels=[]; self.closes=[]
        active=-1 if app.home_mode else app.index
        self.home.configure(bg=self.tint if active<0 else self.bg,fg=self.accent if active<0 else self.ink)
        # The home button keeps its selected appearance after hovering.
        self.home.bind('<Leave>',lambda e:self.home.configure(bg=self.tint if app.home_mode else self.bg))
        self.home.bind('<FocusOut>',lambda e:self.home.configure(bg=self.tint if app.home_mode else self.bg))
        for i,d in enumerate(app.docs):
            selected=i==active; color=self.panel if selected else self.bg
            cell=tk.Frame(self.inner,bg=color,width=self.tab_width,height=self.tab_height)
            cell.pack(side='left',padx=(0,3));cell.pack_propagate(False)
            tk.Frame(cell,bg=self.accent if selected else self.line,height=3 if selected else 1).pack(side='bottom',fill='x')
            body=tk.Frame(cell,bg=color);body.pack(fill='both',expand=True)
            close=self.button(body,'×',lambda i=i:app.close_tab_at(i),background=color,foreground=self.sub,padx=7,pady=0)
            close.pack(side='right',fill='y'); Tooltip(close,'Close '+d.name)
            marker='● ' if d.dirty else ''
            name=shorten_filename(d.name,self.font.measure,self.tab_width-65-self.font.measure(marker))
            label=self.button(body,marker+name,lambda i=i:app.select_tab(i),background=color,foreground=self.accent if selected else self.ink,image=app.brand_tab,compound='left',anchor='w',padx=5,pady=0)
            label.pack(side='left',fill='both',expand=True)
            Tooltip(label,(d.path or d.name)+ (' — Unsaved changes' if d.dirty else ''))
            self.cells.append(cell);self.labels.append(label);self.closes.append(close)
        self.inner.update_idletasks();self.update_region()
        if active>=0 and active<len(self.cells):
            self.reveal(active)
        elif not self.cells:self.canvas.xview_moveto(0)

    def reveal(self,index):
        width=max(1,self.inner.winfo_reqwidth(),self.canvas.winfo_width());visible=self.canvas.winfo_width()
        x=self.cells[index].winfo_x();end=x+self.tab_width;start=self.canvas.canvasx(0)
        if x<start:self.canvas.xview_moveto(x/width)
        elif end>start+visible:self.canvas.xview_moveto(max(0,end-visible)/width)

    def show_menu(self):
        m=tk.Menu(self,tearoff=False,bg=self.panel,fg=self.ink,activebackground=self.tint,activeforeground=self.accent)
        m.add_command(label='Home',command=self.app.open_home)
        if self.app.docs:m.add_separator()
        for i,d in enumerate(self.app.docs):
            m.add_command(label=('✓  ' if not self.app.home_mode and i==self.app.index else '    ')+d.name,command=lambda i=i:self.app.guard(lambda:self.app.select_tab(i)))
        m.tk_popup(self.menu_button.winfo_rootx(),self.menu_button.winfo_rooty()+self.menu_button.winfo_height())
