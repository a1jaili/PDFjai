import unittest
from unittest.mock import patch
import tkinter as tk
from pypdf import PdfWriter
import pdfcore as core
from app import App
from windows_integration import fit_rect

class IntegrationTests(unittest.TestCase):
    def test_print_layout(self):
        self.assertEqual(fit_rect(2400,3200,600,800),(0,0,2400,3200))
        self.assertEqual(fit_rect(2400,3200,800,600),(0,700,2400,2500))
        self.assertEqual(fit_rect(2400,3200,600,800,300,600),(600,0,1800,3200))
    def test_toolbar_and_print_dispatch(self):
        try:root=tk.Tk()
        except tk.TclError:self.skipTest('Desktop unavailable')
        app=App(root)
        try:
            root.update();w=PdfWriter();w.add_blank_page(595,842);app.new(core.serialize(w));root.update()
            app.zoomvar.set('150%');app.apply_zoom();self.assertEqual(app.doc.zoom,1.5)
            app.set_tool('highlight');self.assertEqual(app.toolbuttons['highlight'].cget('style'),'Primary.TButton')
            app.cancel_tool();self.assertIsNone(app.tool)
            app.set_tool('pan');self.assertEqual(app.tool,'pan')
            with patch('app.PrintPanel') as printing:
                app.print_pdf();printing.assert_called_once();self.assertEqual(printing.call_args.args[1],app.doc.data)
            app.theme();root.update();app.set_tool('note');self.assertEqual(app.tool,'note')
        finally:
            app.cancel_thumbs();app.release_render()
            if app.pdf:app.pdf.close()
            root.destroy()
