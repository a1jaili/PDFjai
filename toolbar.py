"""Small delayed tooltips for the desktop toolbar (no dependencies)."""
import tkinter as tk

class Tooltip:
    def __init__(self,widget,text):
        self.widget=widget;self.text=text;self.job=None;self.popup=None
        widget.bind('<Enter>',self.enter,add='+');widget.bind('<Leave>',self.hide,add='+');widget.bind('<ButtonPress>',self.hide,add='+');widget.bind('<Destroy>',self.hide,add='+')
    def enter(self,event=None):
        self.hide();self.job=self.widget.after(450,self.show)
    def show(self):
        self.job=None
        if not self.widget.winfo_exists():return
        w=self.widget;self.popup=tk.Toplevel(w);self.popup.overrideredirect(True);self.popup.attributes('-topmost',True)
        tk.Label(self.popup,text=self.text,bg='#22313d',fg='white',padx=9,pady=6,font=('Segoe UI',9)).pack()
        self.popup.update_idletasks();x=min(w.winfo_rootx(),w.winfo_screenwidth()-self.popup.winfo_reqwidth()-8);y=w.winfo_rooty()+w.winfo_height()+5
        if y+self.popup.winfo_reqheight()>w.winfo_screenheight():y=w.winfo_rooty()-self.popup.winfo_reqheight()-5
        self.popup.geometry(f'+{max(0,x)}+{max(0,y)}')
    def hide(self,event=None):
        if self.job is not None:
            try:self.widget.after_cancel(self.job)
            except tk.TclError:pass
            self.job=None
        if self.popup is not None:
            try:self.popup.destroy()
            except tk.TclError:pass
            self.popup=None
