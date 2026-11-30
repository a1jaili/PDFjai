import os, tempfile, unittest, tkinter as tk, time
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject, DictionaryObject
import pdfcore as core
from app import App
from workspace import LocalState
from print_panel import PrintPanel
from windows_integration import sheet_slots

def document(count=5):
    w=PdfWriter()
    for i in range(count):
        p=w.add_blank_page(595,842)
        f=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(f)})})
        st=DecodedStreamObject();st.set_data(f'BT /F1 18 Tf 50 780 Td (Page {i+1} sample text) Tj ET'.encode());p[NameObject('/Contents')]=w._add_object(st)
    return core.serialize(w)

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.state=Path(self.temp.name)/'local.json';self.env=patch.dict(os.environ,{'PDFJAI_STATE_FILE':str(self.state)});self.env.start()
    def tearDown(self):self.env.stop();self.temp.cleanup()
    def app(self):
        try:r=tk.Tk()
        except tk.TclError:self.skipTest('Desktop display unavailable')
        a=App(r);r.update();self.addCleanup(self.cleanup,r,a);return r,a
    def cleanup(self,r,a):
        a.cancel_resize();a.cancel_thumbs();a.clear_pages();a.release_render()
        if a.pdf:a.pdf.close()
        r.destroy()
    def test_home_navigation_and_resume(self):
        r,a=self.app();self.assertTrue(a.home_mode);p=Path(self.temp.name)/'Book.pdf';p.write_bytes(document());a.open_path(p);r.update();a.goto(3);a.open_home();r.update();self.assertTrue(a.home_mode);self.assertEqual(a.local.position(str(p)),3);self.assertEqual(len(a.recent_table.get_children()),1)
        a.recent_table.selection_set(a.recent_table.get_children()[0]);a.favorite_selected();self.assertIn(str(p),LocalState(self.state).data['favorites']);a.open_selected();self.assertFalse(a.home_mode);self.assertEqual(a.doc.page,3);a.close_tab();self.assertTrue(a.home_mode);a.open_path(p);self.assertEqual(a.doc.page,3)
    def test_scroll_and_annotation_on_later_page(self):
        r,a=self.app();a.new(document(30));r.update();a.draw();self.assertEqual(len(a.layout),30);a.canvas.yview_moveto((a.layout[12][1]-16)/a.region[1]);a.render_visible();self.assertEqual(a.doc.page,12);self.assertLessEqual(len(a.page_images),3)
        a.set_tool('pen');r.update();a.draw();x,y=a.offset
        def ev(dx,dy):return SimpleNamespace(x=round(x+dx-a.canvas.canvasx(0)),y=round(y+dy-a.canvas.canvasy(0)))
        a.start_selection(ev(30,30));a.drag_selection(ev(80,50));a.end_selection(ev(100,70));rr=core.read(a.doc.data);self.assertEqual(len(rr.pages[12]['/Annots']),1);self.assertNotIn('/Annots',rr.pages[0]);a.undo();self.assertNotIn('/Annots',core.read(a.doc.data).pages[12])
    def test_select_text_and_copy(self):
        r,a=self.app();a.new(document());r.update();a.fit();a.set_tool('select');r.update();a.draw();conv=a.bitmap.get_posconv(a.render_page);x,y=a.offset;start=conv.to_bitmap(45,804);end=conv.to_bitmap(300,765);a.select_text((x+start[0],y+start[1]),(x+end[0],y+end[1]));self.assertIn('Page 1 sample text',a.selected_text);a.copy_selection();self.assertIn('Page 1 sample text',r.clipboard_get())
    def test_create_blank_and_tools(self):
        r,a=self.app();a.open_home('All tools');a.create_blank();r.update();self.assertEqual(len(a.pdf),1);self.assertAlmostEqual(a.pdf.get_page_size(0)[0],595.28,places=1)
    def test_print_nup_and_grayscale(self):
        self.assertEqual(sheet_slots(100,200,2),[(0,0,100,100),(0,100,100,200)]);self.assertEqual(sheet_slots(200,100,2,True),[(0,0,100,100),(100,0,200,100)])
        r,a=self.app();panel=None
        try:
            with patch('print_panel.win.printer_list',return_value=(['Mock printer'],'Mock printer')):panel=PrintPanel(r,document(),'test.pdf',0)
            r.update();panel.per_sheet.set('2');panel.color.set('Grayscale');panel.duplex.set('Long edge');panel.preview();self.assertIn('Pages 1, 2',panel.counter.cget('text'))
            with patch('print_panel.win.print_selected',return_value=True) as mock:panel.submit();self.assertEqual(mock.call_args.kwargs,{'grayscale':True,'per_sheet':2,'duplex':'Long edge'})
            panel=None
        finally:
            if panel:panel.close()
