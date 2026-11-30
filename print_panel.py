"""PDFJai print workspace, including preview before any printer is opened."""
import tkinter as tk
from tkinter import ttk, messagebox as mb, filedialog as fd
from PIL import Image, ImageTk
import pypdfium2 as pdfium
import pdfcore as core
import windows_integration as win
import sys

class PrintPanel:
    def __init__(self,root,data,title,current,on_print=lambda:None,dark=False):
        self.root=root;self.data=data;self.pdf=pdfium.PdfDocument(data);self.title=title;self.current=current;self.on_print=on_print;self.pos=0;self.photo=None;self.job=None
        self.win=tk.Toplevel(root);self.win.title('PDFJai — Print');self.win.geometry('1000x780');self.win.minsize(760,650);self.win.transient(root);self.win.grab_set();self.win.protocol('WM_DELETE_WINDOW',self.close);self.win.bind('<Escape>',lambda e:self.close())
        panel='#202832' if dark else '#ffffff';ink='#f1f5f9' if dark else '#172333';muted='#a8b7c8' if dark else '#64748b';desk='#11161c' if dark else '#e5e9ee'
        self.win.configure(bg=panel);head=tk.Frame(self.win,bg=panel,padx=18,pady=12);head.pack(fill='x');tk.Label(head,text='Print',font=('Segoe UI',22,'bold'),fg=ink,bg=panel).pack(side='left');tk.Label(head,text=title,fg=muted,bg=panel).pack(side='right')
        body=tk.Frame(self.win,bg=panel);body.pack(fill='both',expand=True);leftwrap=tk.Frame(body,bg=panel,width=318);leftwrap.pack(side='left',fill='y');leftwrap.pack_propagate(False);lc=tk.Canvas(leftwrap,bg=panel,highlightthickness=0);ls=ttk.Scrollbar(leftwrap,command=lc.yview);lc.config(yscrollcommand=ls.set);ls.pack(side='right',fill='y');lc.pack(side='left',fill='both',expand=True);left=tk.Frame(lc,bg=panel,padx=18,pady=8);lw=lc.create_window(0,0,anchor='nw',window=left);lc.bind('<Configure>',lambda e:lc.itemconfigure(lw,width=e.width));left.bind('<Configure>',lambda e:lc.configure(scrollregion=lc.bbox('all')))
        self.paper=tk.StringVar(value='A4');self.orientation=tk.StringVar(value='Portrait');self.range_mode=tk.StringVar(value='All pages');self.range_text=tk.StringVar(value=f'1-{len(self.pdf)}');self.copies=tk.StringVar(value='1');self.scaling=tk.StringVar(value='Fit');self.annotations=tk.BooleanVar(value=True);self.color=tk.StringVar(value='Color');self.per_sheet=tk.StringVar(value='1');self.duplex=tk.StringVar(value='Printer default')
        try:names,default=win.printer_list()
        except Exception as e:names,default=[],None;mb.showwarning('PDFJai',str(e),parent=self.win)
        self.printer=tk.StringVar(value=default if default in names else (names[0] if names else 'No printer available'))
        def label(text):tk.Label(left,text=text,bg=panel,fg=ink,font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(4,2))
        def combo(var,values):ttk.Combobox(left,textvariable=var,values=values,state='readonly').pack(fill='x')
        label('Printer');combo(self.printer,names or ['No printer available'])
        label('Pages');combo(self.range_mode,['All pages','Current page','Custom range']);ttk.Entry(left,textvariable=self.range_text).pack(fill='x',pady=(4,0))
        label('Copies');ttk.Spinbox(left,from_=1,to=99,textvariable=self.copies).pack(fill='x')
        label('Paper size');combo(self.paper,list(win.PAPERS))
        label('Orientation');combo(self.orientation,['Portrait','Landscape'])
        label('Page scaling');combo(self.scaling,['Fit','Actual size']);label('Color');combo(self.color,['Color','Grayscale']);label('Pages per sheet');combo(self.per_sheet,['1','2','4']);label('Double-sided');combo(self.duplex,['Printer default','One-sided','Long edge','Short edge'])
        ttk.Checkbutton(left,text='Include annotations',variable=self.annotations).pack(anchor='w',pady=9)
        tk.Label(left,text='Preview uses approximate margins.\nActual margins depend on the printer.',bg=panel,fg=muted,justify='left',wraplength=260).pack(anchor='w',pady=4)
        right=tk.Frame(body,bg=desk);right.pack(side='left',fill='both',expand=True);self.canvas=tk.Canvas(right,bg=desk,highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.schedule())
        nav=tk.Frame(right,bg=panel,pady=5);nav.pack(fill='x');ttk.Button(nav,text='‹ Previous',command=lambda:self.move(-1)).pack(side='left',padx=8);ttk.Button(nav,text='Next ›',command=lambda:self.move(1)).pack(side='right',padx=8);self.counter=tk.Label(nav,bg=panel,fg=ink);self.counter.pack(expand=True)
        footer=tk.Frame(self.win,bg=panel,padx=18,pady=10);footer.pack(fill='x');self.status=tk.Label(footer,bg=panel,fg=muted);self.status.pack(side='left');ttk.Button(footer,text='Cancel',command=self.close).pack(side='right',padx=5);self.print_button=ttk.Button(footer,text='Print',style='Primary.TButton',command=self.submit);self.print_button.pack(side='right',padx=5)
        if not names:self.print_button.state(['disabled'])
        for v in (self.paper,self.orientation,self.range_mode,self.range_text,self.scaling,self.annotations,self.copies,self.color,self.per_sheet,self.duplex):v.trace_add('write',lambda *_:self.schedule())
        self.schedule()
    def pages(self):
        mode=self.range_mode.get()
        return list(range(len(self.pdf))) if mode=='All pages' else [self.current] if mode=='Current page' else core.page_indices(self.range_text.get(),len(self.pdf))
    def move(self,n):self.pos=max(0,self.pos+n);self.schedule()
    def schedule(self):
        if self.job:self.win.after_cancel(self.job)
        self.job=self.win.after(90,self.preview)
    def preview(self):
        if self.job:
            self.win.after_cancel(self.job);self.job=None
        self.canvas.delete('all')
        try:
            pages=self.pages();n=int(self.per_sheet.get());sheets=[pages[i:i+n] for i in range(0,len(pages),n)];self.pos=min(self.pos,len(sheets)-1);sheet=sheets[self.pos];mmw,mmh,_=win.PAPERS[self.paper.get()]
            if self.orientation.get()=='Landscape':mmw,mmh=mmh,mmw
            cw,ch=max(100,self.canvas.winfo_width()),max(100,self.canvas.winfo_height());ratio=min((cw-36)/mmw,(ch-36)/mmh);w,h=max(1,int(mmw*ratio)),max(1,int(mmh*ratio));margin=max(1,round(6*ratio));image=Image.new('RGB',(w,h),'white');printable=Image.new('RGB',(w-2*margin,h-2*margin),'white')
            for i,(left,top,right,bottom) in zip(sheet,win.sheet_slots(*printable.size,n,self.orientation.get()=='Landscape')):
                pg=self.pdf[i]
                try:
                    pw,ph=pg.get_size();rect=win.layout_rect(right-left,bottom-top,pw,ph,ratio*25.4,ratio*25.4,'Fit' if n>1 else self.scaling.get());tw,th=rect[2]-rect[0],rect[3]-rect[1];scale=min(max(tw/pw,th/ph),4096/max(pw,ph));bm=pg.render(scale=scale,draw_annots=self.annotations.get(),fill_color=(255,255,255,255))
                    try:
                        rendered=bm.to_pil().convert('RGB').resize((max(1,tw),max(1,th)),Image.Resampling.LANCZOS);cell=Image.new('RGB',(right-left,bottom-top),'white');cell.paste(rendered,rect[:2]);printable.paste(cell,(left,top))
                    finally:bm.close()
                finally:pg.close()
            image.paste(printable,(margin,margin))
            if self.color.get()=='Grayscale':image=image.convert('L').convert('RGB')
            self.photo=ImageTk.PhotoImage(image);self.canvas.create_image(cw/2,ch/2,image=self.photo);self.counter.config(text=f'Sheet side {self.pos+1} / {len(sheets)}  ·  Pages '+', '.join(str(i+1) for i in sheet))
            copies=int(self.copies.get());self.status.config(text=f'{len(sheets)} sheet sides × {copies} copies' if 1<=copies<=99 else 'Enter 1–99 copies')
        except Exception as e:self.status.config(text=str(e));self.counter.config(text='Preview unavailable')
    def submit(self):
        try:
            pages=self.pages();copies=int(self.copies.get())
            if not 1<=copies<=99:raise ValueError('Enter 1–99 copies.')
            printer=self.printer.get();output=None
            if 'Microsoft Print to PDF' in printer:
                output=fd.asksaveasfilename(parent=self.win,defaultextension='.pdf',filetypes=[('PDF','*.pdf')]);
                if not output:return
            self.print_button.state(['disabled']);self.status.config(text='Sending print job…');self.win.update_idletasks()
            win.print_selected(self.pdf,self.title,printer,pages,self.paper.get(),self.orientation.get(),copies,self.scaling.get(),self.annotations.get(),output,grayscale=self.color.get()=='Grayscale',per_sheet=int(self.per_sheet.get()),duplex=self.duplex.get())
            self.on_print();self.close()
        except Exception as e:mb.showerror('PDFJai — Print',str(e),parent=self.win);self.print_button.state(['!disabled'])
    def close(self):
        if self.job:self.win.after_cancel(self.job);self.job=None
        self.pdf.close();self.win.destroy()
