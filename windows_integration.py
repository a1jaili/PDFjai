"""Windows-only desktop integration. Imported safely on other platforms."""
import sys
from pathlib import Path


def set_app_identity():
    """Give the taskbar a stable app identity before creating any Tk windows."""
    if sys.platform != 'win32':return
    import ctypes as c
    try:
        fn=c.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        fn.argtypes=[c.c_wchar_p];fn.restype=c.c_long
        fn('PDFJai.Desktop.Reader')
    except (AttributeError,OSError):pass


def install_window_icons(root, asset):
    """Set native small/large icons on the actual Tk top-level HWND, per monitor DPI."""
    if sys.platform != 'win32':return
    import ctypes as c
    from ctypes import wintypes as w
    u=c.WinDLL('user32',use_last_error=True)
    asset=str(Path(asset).resolve())
    # Set the default for any secondary windows, but use native exact-size handles
    # for the main taskbar window rather than Tk's resized PhotoImage.
    try:root.iconbitmap(default=asset)
    except Exception:pass
    u.GetAncestor.argtypes=[w.HWND,w.UINT];u.GetAncestor.restype=w.HWND
    u.GetSystemMetrics.argtypes=[c.c_int];u.GetSystemMetrics.restype=c.c_int
    u.LoadImageW.argtypes=[w.HINSTANCE,w.LPCWSTR,w.UINT,c.c_int,c.c_int,w.UINT];u.LoadImageW.restype=w.HANDLE
    u.SendMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM];u.SendMessageW.restype=c.c_ssize_t
    u.DestroyIcon.argtypes=[w.HANDLE];u.DestroyIcon.restype=w.BOOL
    dpi_fn=getattr(u,'GetDpiForWindow',None)
    if dpi_fn:dpi_fn.argtypes=[w.HWND];dpi_fn.restype=w.UINT
    metrics_fn=getattr(u,'GetSystemMetricsForDpi',None)
    if metrics_fn:metrics_fn.argtypes=[c.c_int,w.UINT];metrics_fn.restype=c.c_int
    state={'key':None,'handles':(), 'job':None}
    def refresh():
        state['job']=None
        if not root.winfo_exists():return
        hwnd=u.GetAncestor(root.winfo_id(),2) or root.winfo_id() # GA_ROOT
        dpi=(dpi_fn(hwnd) if dpi_fn else 96) or 96
        def metric(i):return (metrics_fn(i,dpi) if metrics_fn else u.GetSystemMetrics(i)) or 32
        sizes=((metric(49),metric(50)),(metric(11),metric(12)))
        key=(hwnd,sizes)
        if state['key']==key:
            for kind,h in enumerate(state['handles']):
                if u.SendMessageW(hwnd,0x007F,kind,0)!=h: # WM_GETICON
                    u.SendMessageW(hwnd,0x0080,kind,h)
            return
        handles=[]
        for width,height in sizes:
            h=u.LoadImageW(None,asset,1,width,height,0x0010) # IMAGE_ICON, LR_LOADFROMFILE
            if not h:
                for owned in handles:u.DestroyIcon(owned)
                return # keep Tk's default icon if native load fails
            handles.append(h)
        for kind,h in enumerate(handles):u.SendMessageW(hwnd,0x0080,kind,h) # WM_SETICON
        # Only destroy handles created by this code, never Tk's own handles.
        if state['key'] and state['key'][0]==hwnd:
            for h in state['handles']:u.DestroyIcon(h)
        state.update(key=key,handles=tuple(handles))
    def schedule(event=None):
        if event is not None and event.widget is not root:return
        if state['job'] is None:state['job']=root.after_idle(refresh)
    root.bind('<Map>',schedule,add='+');root.bind('<Configure>',schedule,add='+')
    schedule()


def document_icon_path(source):
    """Persist the full document icon outside PyInstaller's temporary directory."""
    import os, tempfile
    source=Path(source)
    directory=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')/'PDFJai'/'Icons'
    directory.mkdir(parents=True,exist_ok=True)
    # A new filename also invalidates Explorer's cached icon from older releases.
    data=source.read_bytes()
    target=directory/'PDFJaiDocument-v3.ico'
    if not target.exists() or target.read_bytes()!=data:
        with tempfile.NamedTemporaryFile(dir=directory,delete=False) as f:
            f.write(data);tmp=Path(f.name)
        try:os.replace(tmp,target)
        finally:tmp.unlink(missing_ok=True)
    return target


def fit_rect(width, height, page_width, page_height, dpi_x=1, dpi_y=1):
    if min(width, height, page_width, page_height, dpi_x, dpi_y) <= 0:
        raise ValueError('Invalid printable area or page size.')
    scale = min(width/dpi_x/page_width, height/dpi_y/page_height)
    w, h = max(1, round(page_width*scale*dpi_x)), max(1, round(page_height*scale*dpi_y))
    return ((width-w)//2, (height-h)//2, (width-w)//2+w, (height-h)//2+h)


def register_open_with():
    if sys.platform != 'win32':
        raise RuntimeError('Open with registration is available on Windows.')
    import winreg as reg
    import ctypes
    exe = Path(sys.executable).resolve()
    frozen = getattr(sys, 'frozen', False)
    if frozen:
        command = f'"{exe}" "%1"'
        installed_icon = exe.with_name('PDFJai.ico')
        icon = str(installed_icon if installed_icon.is_file() else document_icon_path(Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'PDFJai.ico'))
    else:
        pythonw = exe.with_name('pythonw.exe')
        if not pythonw.exists():
            raise RuntimeError('Build the standalone EXE or install Python with pythonw.exe first.')
        app = Path(__file__).resolve().with_name('app.py')
        command = f'"{pythonw}" "{app}" "%1"'
        icon = str(document_icon_path(app.with_name('PDFJai.ico')))
    def put(path, name, value):
        with reg.CreateKey(reg.HKEY_CURRENT_USER, r'Software\Classes'+'\\'+path) as key:
            reg.SetValueEx(key, name, 0, reg.REG_SZ, value)
    prog = 'PDFJai.Document'
    put(prog, '', 'PDFJai PDF document')
    put(prog, 'FriendlyTypeName', 'PDFJai PDF document')
    put(prog+r'\DefaultIcon', '', f'"{icon}",0')
    put(prog+r'\shell\open\command', '', command)
    with reg.CreateKey(reg.HKEY_CURRENT_USER, r'Software\Classes\.pdf\OpenWithProgids') as key:
        reg.SetValueEx(key, prog, 0, reg.REG_NONE, b'')
    if frozen:
        for filename in dict.fromkeys(('PDFJai.exe', exe.name)):
            base = 'Applications\\' + filename
            put(base, 'FriendlyAppName', 'PDFJai')
            put(base+r'\DefaultIcon', '', f'"{icon}",0')
            put(base+r'\shell\open\command', '', command)
            put(base+r'\SupportedTypes', '.pdf', '')
    # Expose the document ProgID in Windows Default apps, without overriding UserChoice.
    capabilities=r'Software\PDFJai\Capabilities'
    with reg.CreateKey(reg.HKEY_CURRENT_USER, capabilities) as key:
        reg.SetValueEx(key,'ApplicationName',0,reg.REG_SZ,'PDFJai')
        reg.SetValueEx(key,'ApplicationDescription',0,reg.REG_SZ,'Local PDF reader and editor')
        reg.SetValueEx(key,'ApplicationIcon',0,reg.REG_SZ,f'"{icon}",0')
    with reg.CreateKey(reg.HKEY_CURRENT_USER, capabilities+r'\FileAssociations') as key:
        reg.SetValueEx(key,'.pdf',0,reg.REG_SZ,prog)
    with reg.CreateKey(reg.HKEY_CURRENT_USER, r'Software\RegisteredApplications') as key:
        reg.SetValueEx(key,'PDFJai',0,reg.REG_SZ,capabilities)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def print_document(parent_hwnd, pdf, title, current=0):
    """Native PrintDlg and GDI raster print, including unsaved in-memory edits."""
    if sys.platform != 'win32':
        raise RuntimeError('Native printing is available on Windows.')
    import ctypes as c
    from ctypes import wintypes as w
    from PIL import ImageWin
    class PRINTDLG(c.Structure):
        _fields_ = [('lStructSize',w.DWORD),('hwndOwner',w.HWND),('hDevMode',w.HGLOBAL),('hDevNames',w.HGLOBAL),('hDC',w.HDC),('Flags',w.DWORD),('nFromPage',w.WORD),('nToPage',w.WORD),('nMinPage',w.WORD),('nMaxPage',w.WORD),('nCopies',w.WORD),('hInstance',w.HINSTANCE),('lCustData',c.c_ssize_t),('lpfnPrintHook',c.c_void_p),('lpfnSetupHook',c.c_void_p),('lpPrintTemplateName',w.LPCWSTR),('lpSetupTemplateName',w.LPCWSTR),('hPrintTemplate',w.HGLOBAL),('hSetupTemplate',w.HGLOBAL)]
    class DOCINFO(c.Structure):
        _fields_=[('cbSize',c.c_int),('lpszDocName',w.LPCWSTR),('lpszOutput',w.LPCWSTR),('lpszDatatype',w.LPCWSTR),('fwType',w.DWORD)]
    dlg=c.WinDLL('comdlg32',use_last_error=True); gdi=c.WinDLL('gdi32',use_last_error=True); kernel=c.WinDLL('kernel32',use_last_error=True)
    dlg.PrintDlgW.argtypes=[c.POINTER(PRINTDLG)];dlg.PrintDlgW.restype=w.BOOL
    dlg.CommDlgExtendedError.restype=w.DWORD
    kernel.GlobalFree.argtypes=[w.HGLOBAL];kernel.GlobalFree.restype=w.HGLOBAL
    gdi.GetDeviceCaps.argtypes=[w.HDC,c.c_int];gdi.GetDeviceCaps.restype=c.c_int
    for name in ('StartPage','EndPage','EndDoc','AbortDoc','DeleteDC'):
        f=getattr(gdi,name);f.argtypes=[w.HDC];f.restype=c.c_int
    gdi.StartDocW.argtypes=[w.HDC,c.POINTER(DOCINFO)];gdi.StartDocW.restype=c.c_int
    count=len(pdf)
    if count>65535:raise ValueError('Native print dialog supports documents up to 65,535 pages.')
    p=PRINTDLG();p.lStructSize=c.sizeof(p);p.hwndOwner=parent_hwnd
    # Return printer DC; let printer driver handle copies/collation. No selection mode.
    p.Flags=0x100|0x40000|0x4
    p.nMinPage=1;p.nMaxPage=count;p.nFromPage=1;p.nToPage=count;p.nCopies=1
    started=False
    try:
        if not dlg.PrintDlgW(c.byref(p)):
            err=dlg.CommDlgExtendedError()
            if err:raise RuntimeError(f'Windows print dialog error 0x{err:X}.')
            return False
        if not p.hDC:raise RuntimeError('No printer selected.')
        first,last=(p.nFromPage-1,p.nToPage) if p.Flags&2 else (0,count)
        if not 0<=first<last<=count:raise ValueError('Invalid print page range.')
        width,height=(gdi.GetDeviceCaps(p.hDC,k) for k in (8,10))
        dx,dy=(gdi.GetDeviceCaps(p.hDC,k) for k in (88,90))
        if min(width,height,dx,dy)<=0:raise RuntimeError('Printer did not report valid paper dimensions.')
        info=DOCINFO(c.sizeof(DOCINFO),title,None,None,0)
        if gdi.StartDocW(p.hDC,c.byref(info))<=0:raise RuntimeError('Could not start print job.')
        started=True
        for i in range(first,last):
            page=pdf[i]
            try:
                pw,ph=page.get_size()
                # Preserve physical aspect even for printers with unequal X/Y DPI.
                rect=fit_rect(width,height,pw,ph,dx,dy)
                tw,th=rect[2]-rect[0],rect[3]-rect[1]
                factor=min(width/dx/pw,height/dy/ph)
                scale=min(max(tw/pw,th/ph),300*factor,8192/max(pw,ph),(24_000_000/(pw*ph))**.5)
                bitmap=page.render(scale=scale,draw_annots=True,fill_color=(255,255,255,255))
                try:
                    if gdi.StartPage(p.hDC)<=0:raise RuntimeError('Could not start printer page.')
                    ImageWin.Dib(bitmap.to_pil().convert('RGB')).draw(ImageWin.HDC(p.hDC),rect)
                    if gdi.EndPage(p.hDC)<=0:raise RuntimeError('Could not complete printer page.')
                finally:bitmap.close()
            finally:page.close()
        if gdi.EndDoc(p.hDC)<=0:raise RuntimeError('Could not finish print job.')
        started=False
        return True
    finally:
        if started:gdi.AbortDoc(p.hDC)
        if p.hDC:gdi.DeleteDC(p.hDC)
        if p.hDevMode:kernel.GlobalFree(p.hDevMode)
        if p.hDevNames:kernel.GlobalFree(p.hDevNames)

# Printer drivers use these Windows DMPAPER codes.
PAPERS={'A4':(210,297,9),'Letter':(215.9,279.4,1),'Legal':(215.9,355.6,5),'A3':(297,420,8),'A5':(148,210,11)}

def printer_list():
    if sys.platform!='win32':return [],None
    import ctypes as c
    from ctypes import wintypes as w
    class INFO(c.Structure):_fields_=[('pPrinterName',w.LPWSTR),('pServerName',w.LPWSTR),('Attributes',w.DWORD)]
    spool=c.WinDLL('winspool.drv',use_last_error=True)
    spool.EnumPrintersW.argtypes=[w.DWORD,w.LPWSTR,w.DWORD,c.c_void_p,w.DWORD,c.POINTER(w.DWORD),c.POINTER(w.DWORD)]
    spool.EnumPrintersW.restype=w.BOOL
    size=w.DWORD();count=w.DWORD();spool.EnumPrintersW(6,None,4,None,0,c.byref(size),c.byref(count))
    names=[]
    if size.value:
        buf=c.create_string_buffer(size.value)
        if not spool.EnumPrintersW(6,None,4,buf,size,c.byref(size),c.byref(count)):raise c.WinError(c.get_last_error())
        names=[x.pPrinterName for x in c.cast(buf,c.POINTER(INFO*count.value)).contents]
    spool.GetDefaultPrinterW.argtypes=[w.LPWSTR,c.POINTER(w.DWORD)];spool.GetDefaultPrinterW.restype=w.BOOL
    n=w.DWORD();spool.GetDefaultPrinterW(None,c.byref(n));default=None
    if n.value:
        b=c.create_unicode_buffer(n.value)
        if spool.GetDefaultPrinterW(b,c.byref(n)):default=b.value
    return sorted(set(names)),default

def layout_rect(width,height,pw,ph,dx,dy,mode='Fit'):
    if mode=='Fit':return fit_rect(width,height,pw,ph,dx,dy)
    tw,th=round(pw*dx/72),round(ph*dy/72)
    return ((width-tw)//2,(height-th)//2,(width-tw)//2+tw,(height-th)//2+th)

def sheet_slots(width,height,n=1,landscape=False):
    """Return non-overlapping printable cells in reading order."""
    cols,rows={1:(1,1),2:((2,1) if landscape else (1,2)),4:(2,2)}[int(n)]
    return [(width*c//cols,height*r//rows,width*(c+1)//cols,height*(r+1)//rows) for r in range(rows) for c in range(cols)]

def print_selected(pdf,title,printer,pages,paper,orientation,copies,mode,annotations=True,output=None,*,grayscale=False,per_sheet=1,duplex='Printer default'):
    """Print directly from PDFJai to a Windows printer, without invoking PrintDlg."""
    if sys.platform!='win32':raise RuntimeError('Direct printer output requires Windows.')
    import ctypes as c
    from ctypes import wintypes as w
    from PIL import ImageWin
    class DOCINFO(c.Structure):
        _fields_=[('cbSize',c.c_int),('lpszDocName',w.LPCWSTR),('lpszOutput',w.LPCWSTR),('lpszDatatype',w.LPCWSTR),('fwType',w.DWORD)]
    spool=c.WinDLL('winspool.drv',use_last_error=True);gdi=c.WinDLL('gdi32',use_last_error=True)
    spool.OpenPrinterW.argtypes=[w.LPWSTR,c.POINTER(w.HANDLE),c.c_void_p];spool.OpenPrinterW.restype=w.BOOL
    spool.ClosePrinter.argtypes=[w.HANDLE];spool.ClosePrinter.restype=w.BOOL
    spool.DocumentPropertiesW.argtypes=[w.HWND,w.HANDLE,w.LPWSTR,c.c_void_p,c.c_void_p,w.DWORD];spool.DocumentPropertiesW.restype=c.c_long
    gdi.CreateDCW.argtypes=[w.LPCWSTR,w.LPCWSTR,w.LPCWSTR,c.c_void_p];gdi.CreateDCW.restype=w.HDC
    gdi.GetDeviceCaps.argtypes=[w.HDC,c.c_int];gdi.GetDeviceCaps.restype=c.c_int
    gdi.StartDocW.argtypes=[w.HDC,c.POINTER(DOCINFO)];gdi.StartDocW.restype=c.c_int
    for n in ('StartPage','EndPage','EndDoc','AbortDoc','DeleteDC'):
        f=getattr(gdi,n);f.argtypes=[w.HDC];f.restype=c.c_int
    h=w.HANDLE();dc=None;started=False
    if not spool.OpenPrinterW(printer,c.byref(h),None):raise c.WinError(c.get_last_error())
    try:
        n=spool.DocumentPropertiesW(None,h,printer,None,None,0)
        if n<88:raise RuntimeError('Printer settings unavailable.')
        dm=c.create_string_buffer(n)
        if spool.DocumentPropertiesW(None,h,printer,dm,None,2)!=1:raise RuntimeError('Could not load printer settings.')
        # DEVMODEW public fixed offsets: fields, orientation, paper size, copies.
        fields=c.c_uint32.from_buffer(dm,72);fields.value=(fields.value|0x1|0x2|0x100)&~(0x4|0x8|0x8000)
        c.c_short.from_buffer(dm,76).value=2 if orientation=='Landscape' else 1
        c.c_short.from_buffer(dm,78).value=PAPERS[paper][2]
        c.c_short.from_buffer(dm,86).value=1 # copies handled by application
        if duplex!='Printer default':
            if n<96 or not fields.value&0x1000:raise RuntimeError('The selected printer does not advertise duplex settings. Use Printer default.')
            c.c_short.from_buffer(dm,94).value={'One-sided':1,'Long edge':2,'Short edge':3}[duplex]
        requested_duplex=c.c_short.from_buffer(dm,94).value if n>=96 and fields.value&0x1000 else 1
        if spool.DocumentPropertiesW(None,h,printer,dm,dm,10)!=1:raise RuntimeError('Printer rejected the requested settings.')
        if duplex!='Printer default' and c.c_short.from_buffer(dm,94).value!=requested_duplex:raise RuntimeError('The printer rejected the selected duplex setting.')
        dc=gdi.CreateDCW('WINSPOOL',printer,None,dm)
        if not dc:raise RuntimeError('Could not open printer.')
        width,height,dx,dy=[gdi.GetDeviceCaps(dc,k) for k in (8,10,88,90)]
        if min(width,height,dx,dy)<=0:raise RuntimeError('Invalid printer dimensions.')
        info=DOCINFO(c.sizeof(DOCINFO),title,output,None,0)
        if gdi.StartDocW(dc,c.byref(info))<=0:raise RuntimeError('Could not start printing.')
        started=True
        per_sheet=int(per_sheet);slots=sheet_slots(width,height,per_sheet,orientation=='Landscape');sheets=[pages[i:i+per_sheet] for i in range(0,len(pages),per_sheet)]
        for copy in range(copies):
            for sheet in sheets:
                if gdi.StartPage(dc)<=0:raise RuntimeError('Could not start page.')
                for i,(left,top,right,bottom) in zip(sheet,slots):
                    page=pdf[i]
                    try:
                        pw,ph=page.get_size();cell_w,cell_h=right-left,bottom-top;r=layout_rect(cell_w,cell_h,pw,ph,dx,dy,'Fit' if per_sheet>1 else mode);r=(r[0]+left,r[1]+top,r[2]+left,r[3]+top)
                        scale=min(max((r[2]-r[0])/pw,(r[3]-r[1])/ph),300/72,8192/max(pw,ph),(24_000_000/(pw*ph))**.5)
                        bm=page.render(scale=scale,draw_annots=annotations,fill_color=(255,255,255,255))
                        try:
                            image=bm.to_pil().convert('RGB');image=image.convert('L').convert('RGB') if grayscale else image;ImageWin.Dib(image).draw(ImageWin.HDC(dc),r)
                        finally:bm.close()
                    finally:page.close()
                if gdi.EndPage(dc)<=0:raise RuntimeError('Could not finish page.')
            # Prevent the next copy from starting on the back of an odd-length duplex job.
            if requested_duplex in (2,3) and len(sheets)%2 and copy+1<copies:
                if gdi.StartPage(dc)<=0 or gdi.EndPage(dc)<=0:raise RuntimeError('Could not separate duplex copies.')
        if gdi.EndDoc(dc)<=0:raise RuntimeError('Print job failed.')
        started=False
    finally:
        if started:gdi.AbortDoc(dc)
        if dc:gdi.DeleteDC(dc)
        spool.ClosePrinter(h)
    return True
