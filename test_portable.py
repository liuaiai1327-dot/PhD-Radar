import json,unittest
from lxml import html
from build_portable import ROOT,portable
from build_scanner import preview

class PortableBuild(unittest.TestCase):
    def test_scanner_index(self):
        page=preview()
        doc=html.fromstring(page)
        self.assertFalse(doc.xpath('//script[@src]|//link[@rel="stylesheet"]'))
        self.assertIn('Start-Windows.cmd',doc.get_element_by_id('local-guide').text_content())
        self.assertIn('sh Start-Mac-Linux.command',doc.get_element_by_id('local-guide').text_content())
        self.assertEqual(json.loads(doc.get_element_by_id('package-data').text),json.loads((ROOT/'public.json').read_text(encoding='utf-8')))
        self.assertNotIn("await api('./static/country.json')",page)
        self.assertNotIn("await api('./public.json')",page)
        self.assertNotIn('/download/PhD-Radar.zip',page)
    def test_reader(self):
        data=json.loads((ROOT/'public.json').read_text(encoding='utf-8'))
        data['results'][0]['title']='literal </script> text'
        content=portable(data,'123456')
        doc=html.fromstring(content)
        self.assertFalse(doc.xpath('//script[@src]|//link[@rel="stylesheet"]|//img[not(starts-with(@src,"data:"))]'))
        self.assertEqual(json.loads(doc.get_element_by_id('package-data').text),data)
        self.assertIn('api.github.com/repositories/123456/contents/public.json',content)
        self.assertNotIn("await api('./public.json')",content)
        with self.assertRaises(ValueError):portable(data,'invalid')

if __name__=='__main__':unittest.main()
