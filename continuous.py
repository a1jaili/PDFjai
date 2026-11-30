"""Virtualized continuous PDF pages; only the visible pages hold bitmaps."""
import math, bisect
from PIL import ImageTk

class ContinuousMixin:
    def init_continuous(self):
        self.continuous=True;self.layout=[];self.starts=[];self.page_images={};self.scroll_job=None;self.rendered_index=None;self.layout_key=None;self.layout_pdf=None;self.selected_text='';self.selection_page=None;self.scroll_busy=False
    def clear_pages(self):
        if self.scroll_job:
            self.root.after_cancel(self.scroll_job);self.scroll_job=None
        self.page_images.clear();self.layout=[];self.starts=[];self.layout_key=None;self.layout_pdf=None;self.rendered_index=None;self.selected_text='';self.selection_page=None
    def page_scale(self,w,h,cw,ch):
        d=self.doc;mode=d.view_mode;base=self.dpi_scale()
        if mode=='width':requested=max(.05,(cw-40)/w)
        elif mode=='page':requested=max(.05,min((cw-40)/w,(ch-32)/h))
        else:requested=d.zoom*base
        return max(.001,min(requested,8192/max(w,h),math.sqrt(24_000_000/(w*h))))
    def draw(self,reset=True,anchor=None):
        if not self.doc or not self.pdf or self.home_mode:return
        cw=max(100,self.canvas.winfo_width());ch=max(100,self.canvas.winfo_height());idx=self.doc.page
        if not reset and self.layout and self.layout_pdf is self.pdf:
            ax,ay=anchor or (cw/2,0);cx,cy=self.canvas.canvasx(ax),self.canvas.canvasy(ay)
            if anchor is not None and self.continuous and self.doc.view_mode!='page' and len(self.starts)>1 and self.starts[-1]>self.starts[0]:idx=max(0,min(len(self.layout)-1,bisect.bisect_right(self.starts,cy)-1))
            old=self.layout[idx];u=max(0,min(1,(cx-old[0])/old[2]));v=max(0,min(1,(cy-old[1])/old[3]));position=(ax,ay,u,v)
        else:position=None
        if self.scroll_job:self.root.after_cancel(self.scroll_job);self.scroll_job=None
        self.scroll_busy=True
        try:
            self.release_render();self.canvas.delete('all');self.page_images.clear();self.rendered_index=None;self.selected_text='';self.selection_page=None
            if self.layout_pdf is not self.pdf or len(self.layout)!=len(self.pdf):self.page_sizes=[self.pdf.get_page_size(i) for i in range(len(self.pdf))]
            self.layout_pdf=self.pdf
            single=not self.continuous or self.doc.view_mode=='page';self.layout=[];y=16;maxw=cw
            for i,(pw,ph) in enumerate(self.page_sizes):
                sc=self.page_scale(pw,ph,cw,ch);w,h=math.ceil(pw*sc),math.ceil(ph*sc);x=max(18,(cw-w)/2);yy=max(16,(ch-h)/2) if single and h<ch-32 else y if not single else 16
                self.layout.append((x,yy,w,h,sc));maxw=max(maxw,x+w+18) if not single or i==idx else maxw
                if not single:y+=h+24
            self.starts=[p[1] for p in self.layout];x,y,w,h,sc=self.layout[idx];self.region=(maxw,max(ch,y+h+16) if single else max(ch,self.layout[-1][1]+self.layout[-1][3]+16));self.canvas.configure(scrollregion=(0,0,*self.region))
            if position:
                ax,ay,u,v=position;self.canvas.xview_moveto(max(0,(x+u*w-ax)/self.region[0]));self.canvas.yview_moveto(max(0,(y+v*h-ay)/self.region[1]))
            else:self.canvas.xview_moveto(0);self.canvas.yview_moveto(max(0,(y-16)/self.region[1]))
            self.activate_page(idx);self.render_visible(update_current=False);self.update_page_status();self.mark_search()
        finally:self.scroll_busy=False
    def activate_page(self,i):
        if self.rendered_index==i and self.bitmap:return
        self.release_render();self.doc.page=i;self.rendered_index=i;self.render_page=self.pdf[i];x,y,w,h,s=self.layout[i];self.scale=s;self.offset=(x,y);self.bitmap=self.render_page.render(scale=s,draw_annots=True,fill_color=(255,255,255,255));self.photo=ImageTk.PhotoImage(self.bitmap.to_pil())
        if i not in self.page_images:self.paint_page(i,self.photo)
        else:self.photo=self.page_images[i][0]
    def paint_page(self,i,photo):
        x,y,w,h,s=self.layout[i];tag=f'pdfpage{i}';self.canvas.create_rectangle(x+3,y+4,x+w+3,y+h+4,fill='#a3acb8',outline='',tags=(tag,'page'));self.canvas.create_image(x,y,anchor='nw',image=photo,tags=(tag,'page'));self.canvas.tag_lower(tag);self.page_images[i]=(photo,tag)
    def on_scroll(self,first,last):
        self.vscroll.set(first,last)
        if self.scroll_busy or self.home_mode or not self.layout or not self.doc:return
        if self.scroll_job is None:self.scroll_job=self.root.after(16,self.after_scroll)
    def after_scroll(self):
        self.scroll_job=None
        if not self.home_mode and self.layout and self.doc and self.layout_pdf is self.pdf:self.guard(self.render_visible)
    def render_visible(self,update_current=True):
        if not self.layout:return
        top=self.canvas.canvasy(0);bottom=top+self.canvas.winfo_height();single=not self.continuous or self.doc.view_mode=='page'
        if single:visible=[self.doc.page]
        else:
            a=max(0,bisect.bisect_right(self.starts,top)-1);b=min(len(self.layout),bisect.bisect_right(self.starts,bottom)+1);visible=[i for i in range(a,b) if self.layout[i][1]+self.layout[i][3]>=top-8 and self.layout[i][1]<=bottom+8]
            if not visible:visible=[a]
        if update_current and not self.origin and not single:
            # Keep the topmost substantially visible page active; clicking another activates it.
            i=max(visible,key=lambda i:max(0,min(bottom,self.layout[i][1]+self.layout[i][3])-max(top,self.layout[i][1])))
            if i!=self.doc.page:self.activate_page(i);self.update_page_status();self.canvas.delete('search');self.canvas.delete('textsel');self.selected_text='';self.mark_search()
        keep=set(visible+[self.doc.page]);
        # Evict off-screen images before loading new ones.
        for i in list(self.page_images):
            if i not in keep:self.canvas.delete(self.page_images.pop(i)[1])
        # Cap total cached pixel area. Extremely zoomed pages need only the active page.
        used=sum(p[0].width()*p[0].height() for p in self.page_images.values())
        for i in visible:
            if i in self.page_images:continue
            x,y,w,h,s=self.layout[i]
            if used+w*h>32_000_000:continue
            pg=self.pdf[i];bm=pg.render(scale=s,draw_annots=True,fill_color=(255,255,255,255));photo=ImageTk.PhotoImage(bm.to_pil());bm.close();pg.close();self.paint_page(i,photo);used+=w*h
    def update_page_status(self):
        if not self.doc:return
        for i,b in self.thumb_buttons.items():b.configure(bg=self.colors()[-1] if i==self.doc.page else self.colors()[0])
        if self.root.focus_get() is not self.page_entry:self.pagevar.set(str(self.doc.page+1))
        self.prev_button.state(['disabled'] if self.doc.page==0 else ['!disabled']);self.next_button.state(['disabled'] if self.doc.page==len(self.pdf)-1 else ['!disabled']);self.scroll_mode_button.configure(text='Continuous' if self.continuous and self.doc.view_mode!='page' else 'Single page');self.total.config(text=f'/ {len(self.pdf)}');self.zoomlabel.config(text=f'{self.scale/self.dpi_scale()*100:.0f}% · '+('Continuous' if self.continuous and self.doc.view_mode!='page' else 'Single page'));self.zoomvar.set({'width':'Fit width','page':'Fit page'}.get(self.doc.view_mode,f'{self.scale/self.dpi_scale()*100:.0f}%'));self.status.config(text=self.doc.name+('  •  Modified' if self.doc.dirty else '')+('  •  Protected source' if self.doc.protected else ''))
    def toggle_continuous(self):
        self.require();self.continuous=not (self.continuous and self.doc.view_mode!='page')
        if self.continuous and self.doc.view_mode=='page':self.doc.view_mode='width'
        self.draw();self.status.config(text='Continuous scrolling' if self.continuous else 'Single-page view')
    def target_click(self,e):
        if not self.doc or not self.layout:return False
        p=self.canvas_point(e)
        if self.continuous and self.doc.view_mode!='page':
            i=max(0,bisect.bisect_right(self.starts,p[1])-1)
        else:i=self.doc.page
        x,y,w,h,s=self.layout[i]
        if not (x<=p[0]<=x+w and y<=p[1]<=y+h):return False
        self.activate_page(i);self.update_page_status();return True
    def select_text(self,start,end):
        p=self.page_point(start);q=self.page_point(end);l,b,r,t=min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1]);self.canvas.delete('textsel');self.selected_text=''
        if r-l<1 or t-b<1:return
        tp=self.render_page.get_textpage()
        try:self.selected_text=tp.get_text_bounded(l,b,r,t).strip()
        finally:tp.close()
        if self.selected_text:
            self.canvas.create_rectangle(*start,*end,outline='#168ac4',width=2,fill='#94bde8',stipple='gray25',tags='textsel');self.selection_page=self.doc.page;self.status.config(text='Text selected • Ctrl+C to copy')
        else:self.status.config(text='No selectable text in this area (scans may require OCR)')
    def copy_selection(self):
        if not self.selected_text:return
        self.root.clipboard_clear();self.root.clipboard_append(self.selected_text);self.status.config(text='Selected text copied')
