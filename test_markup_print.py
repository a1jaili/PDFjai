import unittest, tkinter as tk
from unittest.mock import patch
from types import SimpleNamespace
from pypdf import PdfWriter
import pypdfium2 as pdfium
import pdfcore as core
from app import App
from print_panel import PrintPanel
from windows_integration import layout_rect

class MarkupPrintTests(unittest.TestCase):
    def sample(self):
        w=PdfWriter();w.add_blank_page(595,842);w.add_blank_page(595,842);return core.serialize(w)
    def test_ink_visible_and_erase(self):
        data=self.sample();out=core.edit(data,'markup',0,{'tool':'pen','points':[(40,40),(100,100),(160,70)],'color':'#1668d9','width':5})
        a=core.read(out).pages[0]['/Annots'][0].get_object();self.assertEqual(a['/Subtype'],'/Ink');self.assertIn('/AP',a)
        pdf=pdfium.PdfDocument(out);p=pdf[0];bm=p.render(scale=1,draw_annots=True);im=bm.to_pil().convert('RGB');self.assertLess(im.getpixel((100,742))[0],100);bm.close();p.close();pdf.close()
        self.assertEqual(core.edit(out,'erase',0,(40,100)),out)
        erased=core.edit(out,'erase',0,(100,100));self.assertEqual(len(core.read(erased).pages[0]['/Annots']),0)
    def test_shapes_and_colors(self):
        data=self.sample()
        for t in ('rectangle','ellipse','line','underline','strike','highlight','text','note'):
            data=core.edit(data,'markup',0,{'tool':t,'rect':(20,20,120,80),'points':[(20,20),(120,80)],'text':'Test','color':'#15803d','width':3})
        self.assertEqual(len(core.read(data).pages[0]['/Annots']),8)
    def test_pen_mouse_and_undo(self):
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('Desktop unavailable')
        a=App(root)
        try:
            root.update();a.new(self.sample());root.update();a.fit_page();a.set_tool('pen');x,y=a.offset
            # Convert page canvas points to screen event coordinates.
            def ev(dx,dy):return SimpleNamespace(x=int(x+dx-a.canvas.canvasx(0)),y=int(y+dy-a.canvas.canvasy(0)))
            a.start_selection(ev(30,30));a.drag_selection(ev(70,50));a.end_selection(ev(100,70));self.assertEqual(a.tool,'pen');self.assertEqual(len(core.read(a.doc.data).pages[0]['/Annots']),1)
            a.undo();self.assertNotIn('/Annots',core.read(a.doc.data).pages[0])
        finally:
            a.cancel_thumbs();a.release_render();a.pdf.close();root.destroy()
    def test_print_panel(self):
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('Desktop unavailable')
        panel=None
        try:
            with patch('print_panel.win.printer_list',return_value=(['Test printer'],'Test printer')):panel=PrintPanel(root,self.sample(),'test.pdf',1)
            root.update();panel.range_mode.set('Custom range');panel.range_text.set('2,1');panel.orientation.set('Landscape');panel.copies.set('2');panel.preview();self.assertEqual(panel.pages(),[1,0]);self.assertIsNotNone(panel.photo)
            with patch('print_panel.win.print_selected',return_value=True) as pr:panel.submit();self.assertEqual(pr.call_args.args[2:8],('Test printer',[1,0],'A4','Landscape',2,'Fit'))
            panel=None
        finally:
            if panel:panel.close()
            root.destroy()
    def test_actual_size(self):
        self.assertEqual(layout_rect(2400,3200,72,72,300,300,'Actual size'),(1050,1450,1350,1750))
