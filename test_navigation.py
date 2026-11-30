import time
from types import SimpleNamespace
from test_workspace import document
import unittest

class NavigationTests(unittest.TestCase):
    def setUp(self):
        import tempfile, os, tkinter as tk
        from unittest.mock import patch
        from app import App
        from pathlib import Path
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        env=patch.dict(os.environ,{'PDFJAI_STATE_FILE':str(Path(self.temp.name)/'state.json')});env.start();self.addCleanup(env.stop)
        try:self.root=tk.Tk()
        except tk.TclError:self.skipTest('Desktop display unavailable')
        self.app=App(self.root);self.root.update();self.addCleanup(self.close)
        self.app.new(document(8));self.root.update();self.app.draw();self.root.update()
    def close(self):
        a=self.app;a.cancel_resize();a.cancel_thumbs();a.clear_pages();a.release_render()
        if a.pdf:a.pdf.close()
        self.root.destroy()
    def flush(self):
        self.root.update();time.sleep(.025);self.root.update()
    def test_page_arrows_reuse_layout(self):
        a=self.app;self.assertTrue(a.prev_button.instate(['disabled']));layout=a.layout
        a.next_button.invoke();self.flush();self.assertEqual(a.doc.page,1);self.assertIs(a.layout,layout);self.assertEqual(a.pagevar.get(),'2')
        a.goto(7);self.flush();self.assertEqual(a.doc.page,7);self.assertTrue(a.next_button.instate(['disabled']));a.prev_button.invoke();self.flush();self.assertEqual(a.doc.page,6)
    def test_wheel_pixel_movement_and_keyboard(self):
        a=self.app;y=a.canvas.canvasy(0);a.wheel(SimpleNamespace(delta=-60,state=0,num=0));self.flush();self.assertAlmostEqual(a.canvas.canvasy(0)-y,60,delta=2)
        a.navigation_key(SimpleNamespace(widget=a.canvas),'down');self.flush();self.assertAlmostEqual(a.canvas.canvasy(0)-y,108,delta=2)
        a.navigation_key(SimpleNamespace(widget=a.page_entry),'down');self.flush();self.assertAlmostEqual(a.canvas.canvasy(0)-y,108,delta=2)
        a.vertical_scroll('scroll','-1','units');self.flush();self.assertAlmostEqual(a.canvas.canvasy(0)-y,60,delta=2)
        a.navigation_key(SimpleNamespace(widget=a.canvas),'end');self.flush();self.assertEqual(a.doc.page,7)
    def test_single_page_navigation(self):
        a=self.app;a.fit_page();self.assertEqual(a.scroll_mode_button.cget('text'),'Single page');a.scroll_pixels(120);self.flush();self.assertEqual(a.doc.page,1)
        a.scroll_pixels(-120);self.flush();self.assertEqual(a.doc.page,0);a.toggle_continuous();self.assertTrue(a.continuous);self.assertEqual(a.doc.view_mode,'width')
    def test_scroll_refresh_not_starved(self):
        a=self.app;a.canvas.yview_moveto(.5);self.root.update_idletasks();a.on_scroll(*a.canvas.yview());job=a.scroll_job
        for _ in range(15):a.on_scroll(*a.canvas.yview())
        self.assertEqual(a.scroll_job,job);self.flush();self.assertGreater(a.doc.page,0)
