"""Public, read-only discovery. Platform results never constitute a verification."""
from pathlib import Path
from urllib.parse import urlsplit,urljoin,urldefrag
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib,re,time,json,gzip,threading,os
import httpx
from lxml import html
from sources import ROOT,txt,val,now,clean,programmes

# Site, list, operator, country, city, item path. Platform lists are resolved separately.
FEEDS={
 'KTH 招聘网':('https://kth.varbi.com/en/','KTH Royal Institute of Technology','Sweden','Stockholm',r'/en/what:job/jobID:'),
 '卡罗琳斯卡医学院招聘网':('https://kidoktorand.varbi.com/en/','Karolinska Institutet','Sweden','Stockholm',r'/en/what:job/jobID:'),
 '埃因霍温理工大学招聘网':('https://tue.varbi.com/en/','Eindhoven University of Technology','Netherlands','Eindhoven',r'/en/what:job/jobID:'),
 '特温特大学招聘网':('https://utwentecareers.nl/en/vacancies/','University of Twente','Netherlands','Enschede',r'/en/vacancies/\d+/'),
 '乌得勒支大学招聘网':('https://www.uu.nl/en/organisation/working-at-utrecht-university/jobs','Utrecht University','Netherlands','Utrecht',r'/en/organisation/working-at-utrecht-university/jobs/'),
 '剑桥大学博士资助':('https://www.cam.ac.uk/jobs/term/Studentships','University of Cambridge','United Kingdom','Cambridge',r'/jobs/(?!term/)'),
 '根特大学博士招聘':('https://www.ugent.be/en/work/scientific','Ghent University','Belgium','Ghent',r'/en/work/scientific/doctoral-'),
 '马克斯·普朗克学会':('https://www.mpg.de/jobboard','Max Planck Society','Germany','',r'/\d+/'),
 '斯德哥尔摩大学招聘网':('https://su.varbi.com/en/','Stockholm University','Sweden','Stockholm',r'/en/what:job/jobID:'),
 '奥卢大学招聘网':('https://oulunyliopisto.varbi.com/en/','University of Oulu','Finland','Oulu',r'/en/what:job/jobID:'),
 '东芬兰大学招聘网':('https://uef.varbi.com/en/','University of Eastern Finland','Finland','',r'/en/what:job/jobID:'),
 '卡尔斯塔德大学招聘网':('https://kau.varbi.com/en/','Karlstad University','Sweden','Karlstad',r'/en/what:job/jobID:'),
 'EURAXESS':('https://euraxess.ec.europa.eu/jobs/search','','','',r'/jobs/\d+$'),
 'Nature Careers':('https://www.nature.com/naturecareers/jobs/phd-position/','','','',r'/naturecareers/job/\d+/'),
 'PhDportal':('https://www.phdportal.com/search/phd/fully-funded','','','',r'/studies/\d+/')
}
from coverage_sources import extend,HOMES
from sources import SOURCES
extend(FEEDS,SOURCES)
def host(url):return urlsplit(url).hostname or ''
EXTRA_HOSTS=set()
DELEGATED={}
refresh=threading.local()
def roots():
 return {host(v[0]) for v in FEEDS.values()}|{host(p[5]) for p in programmes}|{'jobs.ethz.ch','www.jobs.ethz.ch','oportunidades.fapesp.br','www.tudelft.nl','www.jobbnorge.no','www.cam.ac.uk','utwentecareers.nl','www.findaphd.com'}
def institutions():
 return json.loads((ROOT/'data/institutions.json').read_text())
SITES=institutions()
for hostname,aliases in HOMES.items():
 for name in aliases:
  SITES.setdefault(name,dict(url='https://'+hostname+'/',checked=True,date='2026-12-22'))
def domain(school):return host(SITES.get(school,{}).get('url','')).removeprefix('www.')
def belongs(h,root):return bool(root and '.' in root and (h==root or h.endswith('.'+root)))
def authorized(url,school):
 h=host(url)
 if not h or urlsplit(url).scheme!='https' or urlsplit(url).username is not None or urlsplit(url).port not in (443,None):return False
 return (belongs(h,domain(school)) or DELEGATED.get(h)==school and bool(school) or any(h==host(u) and school==s for u,s,*_ in FEEDS.values() if s)
  or h=='www.jobbnorge.no' and school=='NHH Norwegian School of Economics'
  or h=='www.jobs.ethz.ch' and school=='ETH Zürich')
def key(url):return hashlib.sha256(url.encode()).hexdigest()
CACHE=ROOT/'cache'/'proof'
CACHE.mkdir(parents=True,exist_ok=True)
locks={};block={};last={}
def read_page(url,school='',dynamic=False):
 # No credentials, user-controlled redirects, login flows or form submissions.
 orig=url
 path=CACHE/(key(url)+('.dynamic.gz' if dynamic else '.gz'))
 current=host(url)
 if current not in roots() and current not in EXTRA_HOSTS and not authorized(url,school):raise ValueError('没有可信的官方域名')
 with locks.setdefault(current,threading.Lock()):
  if not getattr(refresh,'force',False) and path.exists() and time.time()-path.stat().st_mtime<12*3600:
   final,raw=gzip.decompress(path.read_bytes()).split(b'\n',1)
   return html.fromstring(raw,parser=html.HTMLParser(encoding='utf-8')),final.decode(),datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(timespec='seconds')
  if block.get(current,0)>time.time():raise ValueError('来源暂时限制访问')
  for _ in range(5):
   u=urlsplit(url)
   if u.scheme!='https' or u.username or u.port not in (443,None) or not (u.hostname==current or authorized(url,school) or u.hostname.removeprefix('www.')==current.removeprefix('www.')):raise ValueError('跳转地址未获确认')
   time.sleep(max(0,last.get(current,0)+.48-time.monotonic()))
   last[current]=time.monotonic()
   r=httpx.get(url,timeout=9,follow_redirects=False,headers={'User-Agent':'PhDRadar/1.1 (public doctoral opportunities)'})
   if r.is_redirect:
    url=urljoin(url,r.headers['location']);continue
   if r.status_code==429:block[current]=time.time()+3600
   if r.status_code==503:block[current]=time.time()+120
   if r.status_code==403:block[current]=time.time()+120
   r.raise_for_status()
   if 'html' not in r.headers.get('content-type','') or len(r.content)>7000000:raise ValueError('官网页面格式暂不支持')
   doc=html.fromstring(r.content,parser=html.HTMLParser(encoding='utf-8'))
   raw=r.content
   if dynamic and authorized(url,school) and not current.endswith('.varbi.com'):
    from rendering import shell,render
    if shell(doc):
     doc=render(doc,url)
     if shell(doc):raise ValueError('官网动态内容暂不可读')
     raw=html.tostring(doc,encoding='utf-8')
   tmp=path.with_suffix('.part')
   tmp.write_bytes(gzip.compress(url.encode()+b'\n'+raw,3));tmp.replace(path)
   return doc,url,now()
  raise ValueError('官网跳转次数过多')
def phd(t):
 return bool(re.search(r'\b(?:ph\.?d\.?|doctoral|doktorand(?:en|er|in|tjänst|plats|position|anställning)?|doktorgradsstipendiat|stipendiat|promovendus|promovendi|doctorat|doctorant[e]?|doctorado|doutorado|dottorato|väitöskirjatutkija|promotionsstelle|doktoratsstelle)\b|doktorand(?:ské|ské štúdium)|doktori ösztöndíj|διδάκτορ|beasiswa doktor|ปริญญาเอก|tiến sĩ|पीएचडी|דוקטורט|دکتری|аспірант|doktorsnemi|doktorant|博士(?:生|研究生|課程|後期課程)|박사과정|докторант|аспирант|دكتوراه|\b(?:doktorant|doktora|predoctoral|ph\.d\.-stipendiat)\b',t,re.I)
  and not re.search(r'post[ _-]?doc|postdok|post.doctor|博士后|博士後研究|phd coordinator|post[ -]?graduate assistant|self.funded|post[ -]?phd|licentiat(?:tjänst|plats)|doktorand\s*\(lic\)|doktorandombud|ej sökbar|universitetslektor',t,re.I))
def gather(name):
 url,school,country,city,pattern=FEEDS[name]
 out={};error='';pages=0;seen=set()
 limit=int(os.getenv('RADAR_PLATFORM_PAGES','24'))
 while url and url not in seen and pages<limit:
  seen.add(url)
  try:
   d,final,at=read_page(url,school);pages+=1
   nxt=''
   for a in d.xpath('//a[@href]'):
    link=urldefrag(urljoin(final,a.get('href').strip()))[0]
    if host(link)!=host(final) or urlsplit(link).scheme!='https' or urlsplit(link).username is not None:continue
    title=val(a,'.//b[contains(@class,"vacancy__title")]') or txt(a)
    if re.match(r'^(next|volgende)( page)?$',title,re.I) or a.get('rel')=='next':nxt=link
    if not re.match(pattern,urlsplit(link).path) or link in out or len(title)>350:continue
    institution=school
    if name=='PhDportal':
     cards=a.xpath('ancestor::article[contains(@class,"ProgrammeCard")]')
     if not cards or not re.search(r'fully[ -]funded|studentship|stipend|salary',txt(cards[0]),re.I):continue
     title=val(cards[0],'.//*[@class="Title"]')
     institution=val(cards[0],'.//*[@class="OrganisationName"]')
    elif not phd(title):continue
    if name=='Nature Careers':link=link.split('?')[0]
    if name.endswith(' · 招聘入口') and (len(title)<13 or not re.search(r'position|vacan|student|scholar|fellow|funded|research|doktorand|doctorant|stipend|招聘|招生|\d{3,}',title+' '+link,re.I)):continue
    if not title or title.startswith(('Job details','Apply now')):continue
    if name=='根特大学博士招聘':title+=' · '+txt(a.getparent().getparent())[:130]
    out[link]=dict(title=title,school=institution,country=country,city=city,url=link,source=name,desc='',deadline='',evidence='',id=key(link)[:16],first=at)
   if school:break
   url=nxt
  except Exception as exc:
   error='HTTP '+str(exc.response.status_code) if isinstance(exc,httpx.HTTPStatusError) else '列表访问受限或格式变化'
   break
 return list(out.values()),dict(url=FEEDS[name][0],pages=pages,total=pages+bool(error),count=len(out),time=now(),error=error,limited=bool(url and pages>=limit))
def expand():
 out=[];meta={}
 with ThreadPoolExecutor(8) as pool:
  for name,(rows,info) in zip(FEEDS,pool.map(gather,FEEDS)):
   out+=rows;meta[name]=info
 return out,meta
def official_url(r):
 if r.get('auto') and authorized(r['url'],r['school']):return r['url']
 if r.get('program') or r['source'] in ('ETH Zürich','FAPESP') or r['source'] in FEEDS and FEEDS[r['source']][1] and authorized(r['url'],r['school']):return r['url']
 x=r.get('check',{})
 for u in (x.get('apply'),x.get('guide')):
  if not u or not authorized(u,r['school']):continue
  if '.varbi.com/' in u:u=re.sub(r'(/jobID:\d+/).*',r'\1',u)
  if 'chalmers.se/' in u:u=u.replace('rmpage=apply','rmpage=job')
  if 'kuleuven.be/' in u:u=u.split('?')[0]
  if host(u)=='www.jobs.ethz.ch':u=u.replace('www.jobs.ethz.ch/job/en/','jobs.ethz.ch/job/view/').split('?')[0]
  if re.search(r'/login|/register|/submit|/apply/\d+',u,re.I):continue
  return u
 return ''
