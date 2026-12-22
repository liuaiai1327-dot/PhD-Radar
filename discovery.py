"""Public search produces leads only. Institution identity and vacancy evidence are separate gates."""
import json,re,time,threading
from urllib.parse import urlsplit,urljoin,urldefrag,urlencode,quote
from concurrent.futures import ThreadPoolExecutor
from lxml import etree
import httpx
from campus import SITES,FEEDS,DELEGATED,domain,belongs,host,authorized,read_page,key,phd
from sources import ROOT,now,txt,val
from audit import normalize

TERMS={
 '英语':'"PhD position" university vacancies',
 '中文':'博士生 招生 全额奖学金 大学',
 '德语':'"Doktorand" Universität Stellenangebote',
 '法语':'contrat doctoral financement université',
 '西班牙语':'contrato predoctoral doctorado universidad convocatoria',
 '葡萄牙语':'bolsa de doutorado universidade edital',
 '意大利语':'dottorato di ricerca borsa università bando',
 '荷兰语':'promovendus vacatures universiteit',
 '瑞典语':'doktorand lediga jobb universitet',
 '挪威语':'stipendiat ledige stillinger universitet',
 '丹麦语':'ph.d. stipendiat ledige stillinger universitet',
 '芬兰语':'väitöskirjatutkija avoimet työpaikat yliopisto',
 '日语':'博士後期課程 奨学金 大学',
 '韩语':'박사과정 장학금 대학 모집',
 '波兰语':'doktorant stypendium rekrutacja uniwersytet',
 '土耳其语':'doktora bursu üniversite başvuru',
 '阿拉伯语':'منحة دكتوراه ممولة بالكامل جامعة',
 '俄语':'аспирантура стипендия университет конкурс'}
from coverage_sources import LANGUAGES
TERMS.update(LANGUAGES)
import os,random
DIRECTORY=json.loads((ROOT/'registry.json').read_text(encoding='utf-8'))
random.Random(239).shuffle(DIRECTORY)
FILE=ROOT/'data/discovered.json'
CACHE=ROOT/'cache/discovery'
CACHE.mkdir(exist_ok=True,parents=True)
ROR='https://api.ror.org/v2/organizations?'
SE='https://jobsearch.api.jobtechdev.se/search?q=doktorand&limit=100'
JOBS=re.compile(r'phd (?:vacanc|position|scholarship)|doctoral (?:opening|position|vacanc|funding)|graduate funding|studentship|PhD opportunities|vacanc|working at|work (?:with|at|for) us|careers|\bjobs\b|staff recruitment|studentships|open positions|vacature|karriere|stellenangebot|offene stellen|offres d.emploi|recrutement|lediga jobb|ledige stillinger|招[聘生]|採用情報|ofertas de empleo|lavora con noi|求人|채용|trabalhe conosco|avoimet työpaikat',re.I)
BLOCK=re.compile(r'login|logout|register|subscribe|/apply/|/submit|\.pdf\b|\.docx?\b|\.zip\b',re.I)
locks={};last={}
def get(url,hours=6):
 path=CACHE/key(url)
 h=host(url)
 with locks.setdefault(h,threading.Lock()):
  if path.exists() and time.time()-path.stat().st_mtime<hours*3600:return path.read_bytes()
  time.sleep(max(0,last.get(h,0)+.42-time.monotonic()))
  last[h]=time.monotonic()
  r=httpx.get(url,timeout=8,headers={'User-Agent':'PhDRadar/1.2 (academic vacancies)'})
  r.raise_for_status()
  if len(r.content)>5000000:raise ValueError('响应过大')
  tmp=path.with_suffix('.part');tmp.write_bytes(r.content);tmp.replace(path)
  return r.content

def lookup(term):
 label,q=term
 url='https://www.bing.com/search?'+urlencode({'q':q,'format':'rss'})
 info=dict(language=label,query=q,url=url,results=0,matched=0,error='')
 try:
  d=etree.fromstring(get(url),etree.XMLParser(resolve_entities=False,no_network=True))
  if d.tag!='rss':raise ValueError()
  items=d.findall('./channel/item')
  info['results']=len(items)
  hits=[(i.findtext('link') or '',i.findtext('title') or '') for i in items]
  return info,[(u,t) for u,t in hits if u.startswith('https://') and phd(t)]
 except Exception:
  info['error']='检索受限或格式变化'
  return info,[]

def match_domains(searches):
 # A directory entry can only suggest a name. ROR must independently match the name, country and domain.
 directory=json.loads(get('https://raw.githubusercontent.com/Hipo/university-domains-list/master/world_universities_and_domains.json',168))
 index={d.lower():e for e in directory for d in e.get('domains',[]) if '.' in d}
 matches={}
 for _,hits in searches:
  for u,t in hits:
   try:h=host(u)
   except ValueError:continue
   while '.' in h:
    if h in index:
     entry=index[h];matches[h]=(entry['name'],u,entry['alpha_two_code']);break
    h=h.split('.',1)[1]
 return list(matches.values())[:12]

def identity(item,name='',homepage='',country=''):
 if item.get('status')!='active' or 'education' not in item.get('types',[]):return
 geo=item['locations'][0]['geonames_details']
 if country and geo['country_code']!=country:return
 aliases=[n['value'] for n in item['names'] if 'acronym' not in n['types']]
 if name and normalize(name) not in map(normalize,aliases):return
 school=next((n['value'] for n in item['names'] if 'ror_display' in n['types']),None)
 if not school or not item['id'].startswith('https://ror.org/'):return
 for link in item['links']:
  if link['type']!='website':continue
  home=re.sub('^http:','https:',link['value'])
  root=host(home).removeprefix('www.')
  if not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,}',root) or root.endswith(('.local','.internal','.localhost','.test')) or root in ('ac.uk','edu.au','ac.jp','edu.cn','github.io','wordpress.com','google.com'):continue
  if homepage and not belongs(host(homepage),root):continue
  if domain(school) and domain(school)!=root:continue
  return dict(school=school,home=home,ror=item['id'],country=geo['country_name'],code=geo['country_code'],alias=name,origin='ROR 高校名录')
def resolve_name(args):
 name,homepage,code=args
 try:
  items=json.loads(get(ROR+'query='+quote(name,safe=''),168))['items']
  matches=[r for i in items if (r:=identity(i,name,homepage,code))]
  if len(matches)==1:return matches[0]
 except Exception:pass
def install(site):
 record=dict(url=site['home'],checked=True,date=now()[:10],ror=site['ror'])
 for n in set([site['school'],site.get('alias')]):
  if n and n not in SITES:SITES[n]=record

def jobtech():
 groups={};pages=0;total=0;error=''
 try:
  while pages<8:
   payload=json.loads(get(SE+('&offset='+str(pages*100) if pages else '')))
   total=payload['total']['value'];pages+=1
   for x in payload['hits']:
    employer=x.get('employer') or {}
    url=(x.get('application_details') or {}).get('url') or ''
    if not phd(x.get('headline','')) or not employer.get('url') or not employer.get('name'):continue
    if not re.fullmatch('https://[a-z0-9-]+[.]varbi[.]com/se/what:job/jobID:[0-9]+/.*',url):continue
    h=host(url)
    if any(host(v[0])==h for v in FEEDS.values()):continue
    group=groups.setdefault(h,dict(name=employer['name'],home=employer['url'],jobs={}))
    if employer['name']==group['name'] and host(group['home'])==host(employer['url']):
     group['jobs'][url.split('jobID:')[1].split('/')[0]]=str(x.get('application_deadline') or '')[:10]
   if total<=pages*100 or not payload['hits']:break
 except Exception:error='部分检索页不可用'
 return groups,dict(pages=pages,total=total,error=error,url=SE,query='doktorand',employers=len(groups))

def links(doc,final,school):
 for a in doc.xpath('//a[@href]'):
  try:
   u=urldefrag(urljoin(final,a.get('href').strip()))[0]
   if u==final or len(u)>650 or BLOCK.search(u) or not authorized(u,school):continue
   title=txt(a)
   if 3<=len(title)<=340:yield u,title
  except (ValueError,UnicodeError):continue

def listing(site,url,doc,final,at,deadlines):
 school=site['school'];out={}
 if site.get('portal'):
  if host(final)!=site['portal'] or normalize(site['alias']) not in normalize(val(doc,'//title')):raise ValueError('未确认招聘站归属')
  if not any(belongs(host(h),domain(school)) for h in doc.xpath('//a/@href')):raise ValueError('招聘站缺少校方回链')
 for u,title in links(doc,final,school):
  if not phd(title):continue
  deadline=''
  if site.get('portal'):
   m=re.fullmatch('/se/what:job/jobID:([0-9]+)/?',urlsplit(u).path)
   if host(u)!=site['portal'] or not m:continue
   deadline=deadlines.get(m[1],'')
  elif host(u).endswith('.varbi.com') or not re.search(r'position|profess|stipend|doctor|ph[.]?d|research|scholarship|\bjob|student|\bvacanc|[0-9]{3,}',u,re.I):continue
  if not site.get('portal') and (len(title)<14 or not re.search(r'position|vacanc|fully funded|doctoral (?:researcher|candidate|student|fellow)|scholarship|studentship|stipend|doktorand|promovend|doctorant|contrat |\d{3,}|/jobs?/|/arbeit|/stellen|奖学金|招聘',title+' '+u,re.I)):continue
  out[u]=lead(site,u,title,at,deadline)
 return out

def lead(site,u,title,at,deadline=''):
 return dict(auto=True,title=title,school=site['school'],country=site['country'],city='',url=u,source=site['school']+' · '+('校方招聘站' if site.get('portal') else '大学官网'),desc='',deadline=deadline,evidence='',id=key(u)[:16],first=at)

def scan_site(args):
 site,deadlines=args
 school=site['school'];start=site.get('url',site['home'])
 queue=[start];seen=set();out={};errors=0;pages=0
 while queue and len(seen)<4:
  u=queue.pop(0)
  if u in seen:continue
  seen.add(u)
  try:
   doc,final,at=read_page(u,school,dynamic=not site.get('portal'))
   if not authorized(final,school):raise ValueError()
   batch=listing(site,u,doc,final,at,deadlines)
   pages+=1
   if batch:
    out.update(batch)
    if not site.get('url'):site['url']=final
   if not site.get('portal'):
    queue.extend(v for v,t in links(doc,final,school) if belongs(host(v),domain(school)) and JOBS.search(t) and len(t)<85 and v not in seen)
  except Exception:errors+=1
 return site,out,dict(url=site.get('url',start),pages=pages,total=pages+errors,count=len(out),time=now(),error='部分页面无法核实' if errors else '',auto=True,origin=site['origin'],home=site['home'],ror=site['ror'])

# Rotate the institution discovery budget independently of the permanent source list.
def rotate(seq,round,size):
 if not seq:return []
 start=round*size%len(seq)
 return (seq[start:]+seq[:start])[:size]
def discover(candidates):
 db=json.loads(FILE.read_text()) if FILE.exists() else {}
 turn=db.get('round',0);feeds=db.get('feeds',{});schools=db.get('schools',{})
 before=set(feeds);issues=[];rows={};meta={}
 for s in DIRECTORY:
  if s['school'] not in SITES or domain(s['school'])==host(s['home']).removeprefix('www.'):
   schools.setdefault(s['ror'],s)
 for s in schools.values():install(s)
 with ThreadPoolExecutor(8) as pool:
  jobs=pool.submit(jobtech)
  queries=[pool.submit(lookup,item) for item in TERMS.items()]
  # Follow new institutions from the current aggregators as well as national registries.
  unknown=sorted({r['school'] for r in candidates if r.get('school') and r['school'] not in SITES and not r.get('program')})
  lookups=[(n,'','') for n in rotate(unknown,turn,30)]
  groups,info=jobs.result()
  lookups.extend((g['name'],g['home'],'SE') for g in groups.values())
  for s in pool.map(resolve_name,lookups):
   if s:schools[s['ror']]=s;install(s)
  countries='NL DE GB AU FI CA NO IT FR JP CH US ES AT BE DK NZ PT BR KR PL IE ZA SG HK MX CN IN TR CZ SE AR IL CL ID MY GR HU TW AE SA TH CO EG NG KE PK VN PH'.split()
  fresh=[]
  for code in rotate(countries,turn,5):
   try:
    items=json.loads(get(ROR+'filter=country.country_code:'+code+',types:education',168))['items']
    for s in rotate([r for i in items if (r:=identity(i,country=code))],turn//16,3):
     schools.setdefault(s['ror'],s);install(s);fresh.append(s)
   except Exception:issues.append(code+' 高校名录暂不可用')
  todo={k:dict(s) for k,s in feeds.items()}
  for h,g in groups.items():
   s=next((s for s in schools.values() if s.get('alias')==g['name'] and s['code']=='SE' and belongs(host(g['home']),domain(s['school']))),None)
   if s:todo[h]=dict(s,portal=h,url='https://'+h+'/se/',origin='瑞典公共就业服务局 · ROR')
  DELEGATED.clear()
  for s in list(todo.values()):
   install(s)
   if s.get('portal'):DELEGATED[s['portal']]=s['school']
  qstats=[]
  searches=[f.result() for f in queries]
  try:
   for s in pool.map(resolve_name,match_domains(searches)):
    if s:schools.setdefault(s['ror'],s);install(s)
  except Exception:issues.append('高校域名索引暂不可用')
  for q,hits in searches:
   qstats.append(q)
   for u,t in hits:
    try:
     s=next((s for s in schools.values() if belongs(host(u),domain(s['school']))),None)
     if not s or not authorized(u,s['school']) or BLOCK.search(u):continue
     q['matched']+=1
     if re.search(r'/jobs?/|/vacanc|/position|/phd|/doctor',u,re.I):
      rows[u]=lead(s,u,t,now())
     fresh.append(s)
    except ValueError:continue
  batch_size=max(1,min(300,int(os.getenv('RADAR_CAMPUS_BATCH','65'))))
  for s in fresh+rotate(list(schools.values()),turn,batch_size):
   if s['ror'] not in todo and not any(host(s['home'])==host(v[0]) for v in FEEDS.values()):todo[s['ror']]=dict(s)
  for k,(site,batch,m) in zip(todo,pool.map(scan_site,[(s,groups.get(k,{}).get('jobs',{})) for k,s in todo.items()])):
   if site.get('portal') and not m['pages']:DELEGATED.pop(k,None)
   if not batch and k not in before:
    if not site.get('portal'):
     meta[site['school']+' · 入口探查']=dict(m,probe=True)
    feeds.pop(k,None)
    if site.get('portal'):DELEGATED.pop(k,None)
    continue
   feeds[k]=site
   name=site['school']+' · '+('校方招聘站' if site.get('portal') else '大学官网')
   meta[name]=dict(m,added=k not in before)
   rows.update(batch)
  for r in rows.values():
   if r['source'] not in meta:
    meta[r['source']]=dict(url=SITES[r['school']]['url'],pages=0,total=0,count=0,time=now(),error='',auto=True,origin='多语言网页检索')
  for name,m in meta.items():m['count']=sum(r['source']==name for r in rows.values())
 tmp=FILE.with_suffix('.tmp')
 tmp.write_text(json.dumps(dict(round=turn+1,schools=schools,feeds=feeds),ensure_ascii=False))
 tmp.replace(FILE)
 return list(rows.values()),meta,dict(queries=qstats,employment=info,schools=len(schools),countries=len({s.get('code') for s in schools.values()}),batch=batch_size,visited=len(todo),feeds=len(feeds),added=len(set(feeds)-before),leads=len(rows),issues=issues)
