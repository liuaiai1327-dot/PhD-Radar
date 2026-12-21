import unittest
from datetime import date, timedelta
from unittest.mock import patch
from sources import item
from records import assemble
from audit import parse_date,verify

class ScanTests(unittest.TestCase):
    def test_date_formats(self):
        for v in ['2027-01-05','05/01/2027','5 January 2027','January 5th, 2027','05.01.2027','5 Jan 2027']:
            self.assertEqual(parse_date(v),'2027-01-05')
        self.assertEqual(parse_date('31 February 2026'),'')
    def test_funding(self):
        def make(t):return item(t,'Test','USA','https://example.org')
        self.assertEqual(make('PhD with stipend €1000')['kind'],'check')
        self.assertEqual(make('Fully funded PhD')['kind'],'full')
        self.assertEqual(make('PhD with gross salary')['kind'],'job')
        self.assertIsNone(make('Self-funded PhD'))
    def test_unknown_does_not_imply_rolling(self):
        html=b'<html><h1>PhD</h1><script type="application/ld+json">{"@type":"JobPosting","validThrough":"25/12/2090 00:00:00"}</script></html>'
        row=dict(source='FindAPhD',id='example',title='PhD',url='https://www.findaphd.com/',school='Example',city='',deadline='')
        with patch('audit.read_detail',return_value=(html,'2026-01-01')):
            record=verify(row)
        self.assertFalse(record['rolling'] or record['annual'] or record['deadline'] or record['confirmed'])
    def test_admission_terms(self):
        row=dict(source='ETH Zürich',id='example',title='PhD',url='https://example.org',school='Example',city='',desc='',deadline='')
        for text,expected in [('Open until the position is filled',(False,False,True)),('Reviewed on a rolling basis',(False,True,False)),('Applications accepted year round',(True,False,False)),('Reviewed on a rolling basis until filled',(False,True,True))]:
            with patch('audit.read_detail',return_value=(('<html><body><h1>PhD</h1> '+text+'</body></html>').encode(),'2026-01-01')):
                record=verify(row)
            self.assertEqual((record['annual'],record['rolling'],record['untilFilled']),expected)
    def test_live_results(self):
        rows=assemble()['results']
        self.assertEqual(len(rows),len({r['id'] for r in rows}))
        for r in rows:
            c=r['check']
            if r['annual']:self.assertFalse(r['deadline'] or c.get('issue'))
            if c['state']=='时间已核对':
                self.assertTrue(r.get('published'))
                self.assertTrue(r['annual'] or r['rolling'] or c.get('untilFilled') or r['deadline'])
                self.assertFalse(c.get('issue'))
            for key in ('apply','dept','form','guide'):
                if c.get(key):self.assertTrue(c[key].startswith('https://'))
if __name__=='__main__':unittest.main()
