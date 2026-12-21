import json,unittest
from lxml import html
from build_portable import ROOT,portable

class PortableBuild(unittest.TestCase):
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
