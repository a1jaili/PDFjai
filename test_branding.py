import os, tempfile, tkinter as tk, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from app import App, CREATOR, COPYRIGHT, VERSION
from test_workspace import document

class BrandingTests(unittest.TestCase):
    def test_icon_frames_and_metadata(self):
        base=Path(__file__).parent
        with Image.open(base/'PDFJai.ico') as im:
            self.assertEqual(im.ico.sizes(),{(n,n) for n in (256,128,96,80,72,64,56,48,44,40,36,32,28,24,20,16)})
            for n in (16,24,32,48,256):
                image=im.ico.getimage((n,n)).convert('RGBA')
                self.assertEqual(image.size,(n,n));self.assertLessEqual(image.getpixel((0,0))[3],5)
                self.assertTrue(any(r>150 and g<100 and a>200 for r,g,b,a in image.getdata()))
        self.assertIn(CREATOR,(base/'version_info.txt').read_text(encoding='utf-8'))
        self.assertIn(VERSION,(base/'version_info.txt').read_text(encoding='utf-8'))
        self.assertIn(CREATOR,(base/'COPYRIGHT.txt').read_text(encoding='utf-8'))
    def test_branded_app_icon(self):
        import struct
        base=Path(__file__).parent
        data=(base/'PDFJaiApp.ico').read_bytes()
        sizes=(256,128,96,80,72,64,56,48,44,40,36,32,28,24,20,16)
        self.assertEqual(struct.unpack_from('<HHH',data),(0,1,len(sizes)))
        with Image.open(base/'PDFJaiApp.ico') as im:
            self.assertEqual(im.ico.sizes(),{(n,n) for n in sizes})
            for n in sizes:
                image=im.ico.getimage((n,n)).convert('RGBA')
                self.assertEqual(image.size,(n,n));self.assertLessEqual(image.getpixel((0,0))[3],5)
                self.assertTrue(any(r>150 and g<100 and a>200 for r,g,b,a in image.getdata()))
                self.assertTrue(any(min(r,g,b)>240 and a>240 for r,g,b,a in image.getdata()))
        for i,n in enumerate(sizes):
            width,height,_,_,planes,bits,length,offset=struct.unpack_from('<BBBBHHII',data,6+16*i)
            self.assertEqual((width or 256,height or 256,planes,bits),(n,n,1,32))
            self.assertEqual(struct.unpack_from('<IiiHH',data,offset),(40,n,2*n,1,32))
            self.assertEqual(length,40+4*n*n+((n+31)//32)*4*n)
        self.assertEqual(data,(base/'PDFJai.ico').read_bytes())
        self.assertIn('--icon PDFJaiApp.ico',(base/'build_windows.bat').read_text())
    def test_document_icon_persistence(self):
        from windows_integration import document_icon_path
        source=Path(__file__).with_name('PDFJai.ico')
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{'LOCALAPPDATA':folder}):
            target=document_icon_path(source)
            self.assertEqual(target.read_bytes(),source.read_bytes())
            self.assertEqual(document_icon_path(source),target)
            target.write_bytes(b'outdated')
            self.assertEqual(document_icon_path(source).read_bytes(),source.read_bytes())
    def test_credits_and_about(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{'PDFJAI_STATE_FILE':str(Path(folder)/'state.json')}):
            root=tk.Tk();a=App(root)
            try:
                root.update();self.assertTrue(a.copyright_box.winfo_ismapped());self.assertTrue(a.creator_credit.winfo_ismapped())
                self.assertIn(CREATOR,a.creator_credit.cget('text'));a.copyright_box.invoke();root.update()
                w=a.about_window;self.assertEqual(w.title(),'About PDFJai');self.assertTrue(w.winfo_ismapped())
                self.assertIs(a.about_pdfjai(),w);w.destroy();a.creator_credit.invoke();root.update();self.assertTrue(a.about_window.winfo_ismapped());a.about_window.destroy()
                a.new(document());root.update();self.assertTrue(a.creator_credit.winfo_ismapped());a.theme();root.update();self.assertTrue(a.creator_credit.winfo_ismapped())
            finally:
                a.cancel_resize();a.cancel_thumbs();a.clear_pages();a.release_render()
                if a.pdf:a.pdf.close()
                root.destroy()

    def test_legal_information_navigation(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{'PDFJAI_STATE_FILE':str(Path(folder)/'state.json')}):
            root=tk.Tk();a=App(root)
            try:
                w=a.about_pdfjai();root.update()
                self.assertIn('All rights reserved',a.about_text.cget('text'))
                a.legal_link.invoke();root.update();legal=a.legal_window
                self.assertTrue(legal.winfo_ismapped())
                self.assertIs(a.show_legal(w),legal)
                a.licenses_button.invoke();root.update()
                licenses=next(x for x in legal.winfo_children() if isinstance(x,tk.Toplevel))
                self.assertEqual(licenses.title(),'PDFJai — Open-source licenses')
                frame=licenses.winfo_children()[0];text=next(x for x in frame.winfo_children() if isinstance(x,tk.Text))
                self.assertEqual(text.get('1.0','end-1c'),Path(__file__).with_name('THIRD_PARTY_NOTICES.txt').read_text(encoding='utf-8',errors='replace'))
                self.assertEqual(text.cget('state'),'disabled')
                w.destroy();root.update()
                self.assertFalse(legal.winfo_exists())
            finally:
                a.cancel_resize();a.cancel_thumbs();a.clear_pages();a.release_render();root.destroy()

    def test_both_file_associations_use_document_icon(self):
        import sys, ctypes, types
        from contextlib import nullcontext
        from unittest.mock import Mock
        import windows_integration as win
        entries={}
        reg=types.SimpleNamespace(HKEY_CURRENT_USER=1,REG_SZ=1,REG_NONE=0,
            CreateKey=lambda root,path:nullcontext(path),
            SetValueEx=lambda key,name,reserved,kind,value:entries.__setitem__((key,name),value))
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{'LOCALAPPDATA':folder}), patch.dict(sys.modules,{'winreg':reg}), patch.object(sys,'platform','win32'), patch.object(sys,'frozen',True,create=True), patch.object(sys,'_MEIPASS',str(Path(__file__).parent),create=True), patch.object(ctypes,'windll',Mock(),create=True) as shell:
            win.register_open_with()
            expected='"'+str(Path(folder)/'PDFJai'/'Icons'/'PDFJaiDocument-v3.ico')+'",0'
            self.assertEqual(entries[(r'Software\Classes\PDFJai.Document\DefaultIcon','')],expected)
            self.assertEqual(entries[(r'Software\Classes\Applications\PDFJai.exe\DefaultIcon','')],expected)
            self.assertEqual(entries[(r'Software\PDFJai\Capabilities\FileAssociations','.pdf')],'PDFJai.Document')
            self.assertFalse(any('UserChoice' in key for key,name in entries))
            self.assertEqual((Path(folder)/'PDFJai'/'Icons'/'PDFJaiDocument-v3.ico').read_bytes(),Path(__file__).with_name('PDFJai.ico').read_bytes())
            shell.shell32.SHChangeNotify.assert_called_once_with(0x08000000,0,None,None)
