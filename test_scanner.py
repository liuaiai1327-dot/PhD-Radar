import unittest
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
from fastapi.testclient import TestClient
import app, publish, leads

class ScannerTest(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.item=dict(id='1234567812345678',school='Example University',source='listing',title='PhD position in French',url='https://example.edu/jobs/1',country='France',kind='job',
                       deadline=(self.now.date()+timedelta(days=10)).isoformat(),first=self.now.isoformat(),
                       check=dict(official='https://example.edu/jobs/1',confirmed=True,proof='time',pay='salary',fundingUrl='https://example.edu/jobs/1',at=self.now.isoformat()))

    def test_expired_evidence_becomes_visible_review(self):
        store=dict(rows=[self.item],sources={'listing':{}})
        self.assertEqual(len(publish.materialize(store,self.now)['results']),1)
        later=publish.materialize(store,self.now+timedelta(days=1))
        self.assertEqual(later['results'],[])
        self.assertEqual(later['pending'][0]['level'],'matched')
        self.assertFalse(later['pending'][0]['check']['confirmed'])
        self.assertTrue(self.item['check']['confirmed'])

    def test_candidate_boundary(self):
        row=leads.candidate(None,self.item,'官网和来源截止日期不一致','https://other.org/')
        self.assertEqual(row['level'],'conflict')
        self.assertFalse(row['check']['project'])
        self.assertFalse(row['check']['confirmed'])
        self.assertEqual(leads.stage('官网访问失败 · HTTP 403',False),'blocked')
        self.assertIsNone(leads.candidate(None,dict(self.item,url='javascript:test'),'untrusted'))

    def test_duplicate_and_counts(self):
        second=dict(self.item,id='2345678123456781',title='PhD position in History',url='https://example.edu/jobs/2')
        def resolve(row):
            if row['id']==second['id']:raise ValueError('未找到可信的官网项目页')
            return row['url']
        inputs=dict(results=[self.item,second,dict(second)],sources={'listing':{}})
        with patch.object(publish,'discover',return_value=([],{},{})),patch.object(publish,'CALLS',[]),patch.object(publish,'snapshot',return_value={}),patch.object(publish,'resolve',side_effect=resolve),patch.object(publish,'page_record',return_value=self.item),patch.object(publish,'save'):
            data=publish.build(inputs,[],{})
        self.assertEqual((data['checked'],len(data['results']),len(data['pending']),data['duplicates']),(3,1,1,1))
        self.assertEqual(data['summary']['newRows'],2)

    def test_offline_preserves_snapshot(self):
        with patch.object(publish,'discover',return_value=([],{},{})),patch.object(publish,'CALLS',[]),patch.object(publish,'snapshot',return_value=dict(rows=[self.item])),patch.object(publish,'save') as save:
            with self.assertRaises(RuntimeError):publish.build(dict(results=[],sources={}),[],{})
            save.assert_not_called()

    def test_manual_scan_is_local_and_explicit(self):
        c=TestClient(app.app,base_url='http://127.0.0.1:8765')
        with patch.object(app,'start') as start,patch.object(app,'published',return_value=dict(time='',version='v',sources={})):
            self.assertEqual(c.post('/api/scan').status_code,403)
            self.assertEqual(c.post('/api/scan',headers={'X-Radar':'scan','Origin':'https://other.org'}).status_code,403)
            self.assertEqual(c.get('/api/status',headers={'host':'remote.example'}).status_code,403)
            start.assert_not_called()
            self.assertEqual(c.post('/api/scan',headers={'X-Radar':'scan','Origin':'http://127.0.0.1:8765'}).status_code,200)
            start.assert_called_once()
