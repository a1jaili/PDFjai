import os, tempfile, tkinter as tk, unittest
from unittest.mock import patch
from pathlib import Path
from app import App
from tabstrip import shorten_filename
from test_workspace import document
from PIL import Image

class TabTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'PDFJAI_STATE_FILE':str(Path(self.temp.name)/'state.json')});self.env.start()
        self.root=tk.Tk();self.a=App(self.root);self.root.update()
    def tearDown(self):
        a=self.a;a.cancel_resize();a.cancel_thumbs();a.clear_pages();a.release_render()
        if a.pdf:a.pdf.close()
        self.root.destroy();self.env.stop();self.temp.cleanup()
    def add(self,name):
        p=Path(self.temp.name)/name;p.write_bytes(document(1));self.a.open_path(p);self.root.update();return self.a.doc
    def test_unicode_truncation_and_full_path(self):
        a=self.a;d=self.add('محضر استلام بريد الكتروني محمد حسن وثيقة طويلة جدا جدا.pdf')
        label=a.tabs.labels[0].cget('text');self.assertTrue(label.endswith('.pdf'));self.assertIn('…',label);self.assertEqual(d.name,Path(d.path).name)
        self.assertLessEqual(a.tabs.font.measure(label),a.tabs.tab_width-65)
        self.assertEqual(shorten_filename('Short.pdf',len,20),'Short.pdf')
    def test_close_inactive_tab_and_switch(self):
        a=self.a;first=self.add('first.pdf');second=self.add('second.pdf');third=self.add('third.pdf')
        a.tabs.closes[0].invoke();self.root.update();self.assertIs(a.doc,third);self.assertEqual(len(a.docs),2)
        a.tabs.labels[0].invoke();self.assertIs(a.doc,second)
        a.tabs.home.invoke();self.assertTrue(a.home_mode);a.tabs.labels[1].invoke();self.assertIs(a.doc,third);self.assertFalse(a.home_mode)
    def test_dirty_close_cancel(self):
        a=self.a;d=self.add('test.pdf');a.doc.saved=None;a.rebuild_tabs()
        with patch('app.mb.askyesnocancel',return_value=None):a.tabs.closes[0].invoke()
        self.assertIs(a.doc,d);self.assertEqual(len(a.docs),1)
        with patch('app.mb.askyesnocancel',return_value=False):a.tabs.closes[0].invoke()
        self.assertTrue(a.home_mode);self.assertIsNone(a.pdf)
    def test_overflow_and_icon(self):
        a=self.a
        for i in range(8):self.add(f'Document {i}.pdf')
        self.root.update();self.assertGreater(a.tabs.canvas.xview()[0],0);a.tabs.scroll(-1);self.root.update();self.assertLess(a.tabs.canvas.xview()[0],0.9)
        with Image.open(Path(__file__).with_name('PDFJai.ico')) as im:self.assertIn((16,16),im.ico.sizes());self.assertIn((256,256),im.ico.sizes())
        a.theme();self.root.update();self.assertEqual(a.tabs.accent,'#ff858e');self.assertEqual(len(a.tabs.labels),8)
