import unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from lxml import html
from discovery import identity,listing,TERMS,rotate
from campus import phd,SITES,DELEGATED,authorized
from publish import consolidate,fingerprint,reusable,window_detail,page_record
from rendering import shell

class Discovery(unittest.TestCase):
 def setUp(self):
  self.t=datetime(2026,12,20,10,tzinfo=timezone.utc)
  self.r=dict(id='1',country='Sweden',school='University',title='Doktorand i statistik',url='https://uni.varbi.com/se/what:job/jobID:12345/',source='School',deadline='2027-02-01',auto=True,check=dict(at=self.t.isoformat(),confirmed=True,proof='date',pay='salary',official='https://uni.varbi.com/se/what:job/jobID:12345/',fundingUrl='https://uni.varbi.com/',apply='https://uni.varbi.com/'))
 def test_duplicate_tags_and_aliases(self):
  r=self.r
  other=dict(r,id='previous',check=dict(r['check'],fields=['Quantum Computing']))
  consolidate([r],[r,other])
  self.assertEqual(r['aliases'],['previous'])
  self.assertEqual(r['check']['fields'],['Quantum Computing'])
 def test_language(self):
  self.assertGreaterEqual(len(TERMS),34)
  for t in ('博士研究生招生','Promovendus in AI','Doktorandin Chemie','Tre doktorander i matematik','博士後期課程 奨学金','PhD Position','contrat doctoral','doctorado','박사과정 장학금','دكتوراه','dottorato','väitöskirjatutkija','stipendiat'):
   self.assertTrue(phd(t),t)
  for t in ('postdoctoral research','post-doctoral student','doktorand(lic) i ekonomi','博士后','PhD Coordinator','ej sökbar Doktorand'):self.assertFalse(phd(t))
  self.assertFalse(shell(html.fromstring('<html><h1>Official</h1></html>')))
  self.assertTrue(shell(html.fromstring('<html><div id="app"></div><script src="app.js"></script></html>')))
  self.assertEqual(rotate([1,2,3,4,5],2,2),[5,1])
 def test_identity(self):
  i=dict(status='active',locations=[dict(geonames_details=dict(country_code='SE',country_name='Sweden'))],id='https://ror.org/123456789',types=['education'],links=[dict(type='website',value='https://www.uni.se/')],names=[dict(value='Universitet',types=['label']),dict(value='University',types=['ror_display'])])
  self.assertTrue(identity(i,'Universitet','http://uni.se/jobs','SE'))
  for args in [('Other','https://uni.se/','SE'),('University','https://uni.se.fake.org/','SE'),('University','https://uni.se/','NO')]:self.assertIsNone(identity(i,*args))
  self.assertIsNone(identity(dict(i,status='withdrawn')))
  self.assertIsNone(identity(dict(i,types=['company'])))
 @patch.dict(SITES,{'University':{'url':'https://uni.se/'}})
 @patch.dict(DELEGATED,{'uni.varbi.com':'University'})
 def test_delegation(self):
  self.assertFalse(authorized('https://uni.varbi.com.fake.org/','University'))
  self.assertFalse(authorized('https://uni.varbi.com/','Another campus'))
  site=dict(school='University',portal='uni.varbi.com',country='Sweden',alias='Universitet')
  doc=html.fromstring('<html><title>Universitet</title><a href="/se/what:job/jobID:12345/">Doktorand i statistik</a></html>')
  args=(site,self.r['url'],doc,self.r['url'].split('what:')[0],'today',{})
  with self.assertRaises(ValueError):listing(*args)
  doc.append(html.fromstring('<a href="https://www.uni.se/">Campus</a>'))
  self.assertEqual(len(listing(*args)),1)
  text='<h1>Doktorand i statistik</h1> Löneform Månadslön Publicerat 2026-12-17 Sista ansökningsdag 2027-02-01 <a href="/se/what:login/jobID:12345/">Logga in och sök jobbet</a>'
  with patch('publish.read_page',return_value=(html.fromstring(text),self.r['url'],self.t.isoformat())):
   result=page_record(self.r,self.r['url'])
   self.assertEqual(result['published'],'2026-12-17')
   self.assertIn('login',result['check']['form'])
   self.assertEqual(result['kind'],'job')
  with self.assertRaises(ValueError):window_detail('Sista ansökningsdag 2027-01-04',self.r)
 @patch.dict(DELEGATED,{'uni.varbi.com':'University'})
 def test_reuse(self):
  sig=fingerprint(None,self.r)
  entry=dict(record=self.r,signature=sig)
  self.assertTrue(reusable(entry,sig,self.t+timedelta(hours=3)))
  self.assertTrue(reusable(entry,sig,self.t+timedelta(hours=13)))
  self.assertFalse(reusable(entry,sig,self.t+timedelta(hours=24)))
  for k,v in [('deadline','2027-01-01'),('title','Other'),('url','https://other.se/'),('stale',True),('check',dict(self.r['check'],apply='https://uni.varbi.com/new/'))]:
   self.assertFalse(reusable(entry,fingerprint(None,{**self.r,k:v}),self.t))
  self.assertEqual(fingerprint(None,{**self.r,'first':'yesterday'}),sig)
  for r in [dict(self.r,deadline='2026-12-21'),dict(self.r,archived=True),dict(self.r,check=dict(self.r['check'],confirmed=False))]:
   self.assertFalse(reusable(dict(entry,record=r),sig,self.t))

if __name__=='__main__':unittest.main()
