"""Run on a desktop with Tk available (e.g. xvfb-run on Linux)."""
import tkinter as tk
import unittest
from pypdf import PdfWriter
import pdfcore as core
from app import App

class DisplayTests(unittest.TestCase):
    def test_a4_and_zoom(self):
        try: root=tk.Tk()
        except tk.TclError: self.skipTest('Desktop display unavailable')
        app=App(root)
        try:
            root.update();w=PdfWriter();w.add_blank_page(595.28,841.89);app.new(core.serialize(w));root.update();app.draw()
            width=app.bitmap.width
            self.assertAlmostEqual(width,app.canvas.winfo_width()-40,delta=2)
            self.assertEqual(app.offset[1],16)
            self.assertEqual(app.photo.width(),width)
            app.zoom(1);self.assertGreater(app.bitmap.width,width);self.assertEqual(app.photo.width(),app.bitmap.width)
            app.zoom(-1);self.assertAlmostEqual(app.bitmap.width,width,delta=2)
            app.fit_page();self.assertLessEqual(app.bitmap.height,app.canvas.winfo_height()-30)
            app.actual_size();self.assertAlmostEqual(app.scale,app.dpi_scale(),places=2)
        finally:
            app.cancel_thumbs();app.release_render()
            if app.pdf:app.pdf.close()
            root.destroy()
