import unittest, tempfile, io
from pathlib import Path
from pypdf import PdfWriter
from PIL import Image
import pypdfium2 as pdfium
import pdfcore as c

class Tests(unittest.TestCase):
    def setUp(self):
        w=PdfWriter();w.add_blank_page(300,400);w.add_blank_page(400,500);self.data=c.serialize(w)
    def test_pages(self):
        self.assertEqual(c.page_indices('2,1-2',2),[1,0,1]); self.assertEqual(len(c.read(c.select(self.data,[1,0,1])).pages),3)
        self.assertEqual(len(c.read(c.edit(self.data,'delete')).pages),1)
        self.assertEqual(len(c.read(c.edit(self.data,'blank')).pages),3)
        self.assertEqual(c.read(c.edit(self.data,'rotate',value=90)).pages[0].rotation,90)
        self.assertEqual(len(c.read(c.merge([self.data,self.data])).pages),4)
        with self.assertRaises(ValueError):c.page_indices('3',2)
    def test_annotations(self):
        for action,value in [('highlight',(10,20,100,40)),('note',((10,20,100,40),'Hello')),('text',((10,20,100,40),'Hello'))]:
            out=c.edit(self.data,action,value=value);self.assertEqual(len(c.read(out).pages[0]['/Annots']),1)
            d=pdfium.PdfDocument(out);p=d[0];b=p.render();self.assertGreater(b.width,0);b.close();p.close();d.close()
    def test_protect(self):
        encrypted=c.serialize(PdfWriter(clone_from=c.read(self.data)), 'test123456')
        with self.assertRaises(PermissionError):c.opened(encrypted,'wrong')
        plain,protected=c.opened(encrypted,'test123456');self.assertTrue(protected);self.assertEqual(len(c.read(plain).pages),2)
    def test_compress(self):self.assertLessEqual(len(c.edit(self.data,'compress')),len(self.data))
    def test_images_save(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.png';Image.new('RGBA',(120,160),(20,40,80,120)).save(p);out=c.images_to_pdf([p]);dest=Path(t)/'x.pdf';c.atomic_write(dest,out);self.assertEqual(len(c.read(dest.read_bytes()).pages),1)
if __name__=='__main__':unittest.main()
