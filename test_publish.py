import unittest
from datetime import datetime,timezone
from unittest.mock import patch
from lxml import html
from publish import classify,materialize,window_detail,page_record,CYCLE
from campus import authorized
import re

class Gate(unittest.TestCase):
    def setUp(self):
        self.clock=datetime(2027,1,8,14,tzinfo=timezone.utc)
        self.r=dict(country='Austria',school='Test',id='r',source='unit',deadline='2027-01-08',check=dict(at=self.clock.isoformat(),confirmed=True,official='https://example.org/1',fundingUrl='https://example.org/1',proof='deadline',pay='monthly salary',exact='2027-01-08T15:00:00+01:00'))
    def test_cutover(self):
        self.assertEqual(classify(self.r,self.clock),'expired')
        self.assertEqual(classify(self.r,self.clock.replace(hour=13)),'open')
        self.r['check']['exact']=''
        self.assertEqual(classify(self.r,self.clock),'review')
        self.assertEqual(classify(self.r,self.clock.replace(day=9)),'expired')
    def test_annual_and_rolling_are_distinct(self):
        r=self.r
        r.update(deadline='',rolling=True)
        r['check'].update(exact='')
        self.assertEqual(classify(r,self.clock),'review')
        r['annual']=True
        self.assertEqual(classify(r,self.clock),'open')
        r['annual']=False
        r['check']['cycle']='每年一轮'
        self.assertEqual(classify(r,self.clock),'cycle')
        self.assertIsNone(re.search(CYCLE,'annual stipend and annual salary, applications accepted all year round'))
        r['deadline']='2027-01-01'
        entry=materialize({'rows':[r]},self.clock)['results'][0]
        self.assertEqual(entry['window'],'expired')
        self.assertTrue(entry['recurring'])
    def test_fail_closed(self):
        for name in ['official','proof','pay','at','confirmed','fundingUrl']:
            r={**self.r,'check':{**self.r['check'],name:''}}
            self.assertEqual(materialize({'rows':[r]},self.clock)['results'],[])
        self.r['deadline']='2027-02-01'
        self.r['check'].update(exact='',opens='2027-01-16')
        self.assertEqual(classify(self.r,self.clock),'review')
        self.r['check']['opens']=''
        self.assertEqual(classify(self.r,self.clock.replace(day=12)),'review')
        self.r['archived']=True
        self.assertEqual(classify(self.r,self.clock),'review')
    def test_official_date_and_identity(self):
        self.assertTrue(authorized('https://kth.varbi.com/en/what:job/jobID:100/','KTH Royal Institute of Technology'))
        self.assertFalse(authorized('https://www.kth.se.example.org/','KTH Royal Institute of Technology'))
        with self.assertRaises(ValueError):window_detail('Application deadline January 8, 2027. Closing date January 18, 2027.',self.r)
        with self.assertRaises(ValueError):window_detail('Closing date January 9, 2027.',self.r)
        with self.assertRaises(ValueError):window_detail('Annual salary for all candidates.',self.r)
        with patch('publish.read_page',return_value=(html.fromstring('<h1>PhD in Finance</h1>'),'https://example.org/',self.clock.isoformat())):
            with self.assertRaisesRegex(ValueError,'官网标题'):page_record({**self.r,'title':'PhD in Management'},'https://example.org/')
    def test_status_not_inferred_from_archive(self):
        self.r.update(archived=True)
        self.assertEqual(classify(self.r,self.clock.replace(hour=13)),'review')
        self.assertEqual(classify(self.r,self.clock),'expired')
