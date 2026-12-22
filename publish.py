"""Keep verified evidence and provisional leads separate in every snapshot."""
import copy, json, re, threading, time, random
from datetime import datetime, timezone, timedelta, date
from zoneinfo import ZoneInfo
from urllib.parse import urljoin,urlsplit
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor,as_completed
from campus import FEEDS, SITES, read_page, official_url,domain,belongs,authorized,phd,key,host,expand
from campus import refresh
from discovery import discover
from leads import candidate,hold,unique_pending
from schedules import CALLS,check_call
from sources import ROOT,txt,val,now,clean
from records import assemble
from audit import DATE,parse_date,normalize,excerpt,links,jobposting,CUTOFF,YEAR,ROLL,UNTIL_FILLED
from fetchdetails import read_detail
from lxml import html

STORE=ROOT/'data/verified.json'
ZONES={'Switzerland':'Europe/Zurich','Belgium':'Europe/Brussels','United Kingdom':'Europe/London','Netherlands':'Europe/Amsterdam','Sweden':'Europe/Stockholm','Finland':'Europe/Helsinki','Germany':'Europe/Berlin','Austria':'Europe/Vienna','Brazil':'America/Sao_Paulo','Romania':'Europe/Bucharest','Turkey':'Europe/Istanbul','Saudi Arabia':'Asia/Riyadh','Hungary':'Europe/Budapest','Japan':'Asia/Tokyo','Hong Kong':'Asia/Hong_Kong','Canada':'America/Vancouver','France':'Europe/Paris','Norway':'Europe/Oslo','China':'Asia/Shanghai','Singapore':'Asia/Singapore','Denmark':'Europe/Copenhagen','Italy':'Europe/Rome','Australia':'Australia/Sydney','New Zealand':'Pacific/Auckland'}
def classify(r,instant):
 x=r['check'];cut=r.get('deadline','');start=x.get('opens','')
 tz=ZONES.get(r['country'])
 if r['school']=='Stanford Graduate School of Business':tz='America/Los_Angeles'
 if r['school']=='Adelaide University':tz='Australia/Adelaide'
 if r['school']=='MIT Department of Economics':tz='America/New_York'
 x['timezone']=tz or ''
 local=instant.astimezone(ZoneInfo(tz)) if tz else instant
 today=local.date().isoformat()
 exact=x.get('exact')
 if not (x.get('official') and x.get('pay') and x.get('proof') and x.get('at') and x.get('confirmed') and x.get('fundingUrl')):return 'review'
 if x.get('closed') or (exact and datetime.fromisoformat(exact)<=instant):return 'expired'
 if cut and not exact:
  if cut<(today if tz else (instant-timedelta(hours=12)).date().isoformat()):return 'expired'
  # No invented closing hour on the final day.
  if cut<=today:return 'review'
 if r.get('archived') or x.get('issue') or r.get('stale'):return 'review'
 if not x.get('at') or instant-datetime.fromisoformat(x['at'])>=timedelta(hours=24):return 'review'
 if start and start>today or (r.get('published') or '')>today:return 'review'
 if cut and x['confirmed'] or r.get('annual'):return 'open'
 if x.get('cycle'):return 'cycle'
 return 'review'

def materialize(store,instant=None):
 instant=instant or datetime.now(timezone.utc)
 out=[];pending=list(store.get('pending',[]));reasons=Counter(store.get('reasons',{}))
 sources=store.get('sources',{})
 for v in sources.values():v['passed']=0
 for r in store.get('rows',[]):
  state=classify(r,instant)
  if state=='review':
   if r.get('url') and r['check'].get('confirmed'):pending.append(hold(r,instant))
   continue
  r['window']=state
  r['recurring']=bool(r['check'].get('cycle'))
  if r['source'] in sources:sources[r['source']]['passed']+=1
  out.append(r)
 return dict(pending=pending,summary=store.get('summary',{}),pairs=store.get('pairs',[]),time=store.get('time'),discovery=store.get('discovery',{}),reused=store.get('reused',0),sources=sources,results=out,reasons=reasons,checked=store.get('checked',0),duplicates=store.get('duplicates',0),serverTime=instant.isoformat(),
             version=key('|'.join(r['id']+r['window'] for r in out+pending))[:16])
def snapshot():
 f=ROOT/'public.json'
 if not STORE.exists() or f.exists() and f.stat().st_mtime>STORE.stat().st_mtime:
  if not f.exists():return {}
  seed=json.loads(f.read_text(encoding='utf-8'))
  if STORE.exists():
   local=json.loads(STORE.read_text())
   if local.get('time','')>=seed.get('time',''):return local
  seed['rows']=seed.pop('results')
  return seed
 return json.loads(STORE.read_text())
def published():return materialize(snapshot())

MONTH_DOT=r'\d{1,2}\.\w{3}\.20\d\d'
LIMIT=rf'(?:sista ansökningsdag|ansök senast|søknadsfrist|ansøgningsfrist|bewerbungsfrist|date limite de candidature|sluitingsdatum|fecha límite de solicitud|scadenza|prazo de candidatura|申请截止日期|応募締切|last application date|closing date|deadline for submissions|application deadline|application closing date|deadline|apply by|applications? (?:must be received |should be received )?by|applications? close)[ :\-]*(?:is |on |the )?({MONTH_DOT}|{DATE})'
START=rf'(?:applications? (?:open|start|will open)|opening date|apply from)[ :\-]*(?:on )?({DATE})'
CYCLE=r'(?:applications? (?:are )?(?:accepted|invited|open|processed) (?:only )?(?:once a year|each year|every year|annually)|annual call for (?:applications|the [^.]{1,48}doctoral student positions)|processes applications to its PhD program once a year)'
CLOSED=r'\b(?:this (?:vacancy|position|job|advertisement) (?:has expired|has been filled|is no longer available)|applications (?:are now closed|have closed)|we are no longer accepting applications)\b'
PAY=r'(?:månadslön|fast lön|löneform (?:enligt|individuell|doktorand)|doktorandlön|anställning som doktorand|arbeidsavtale|lønn per år|salaire mensuel|maandsalaris|arbeidsovereenkomst|bruttogehalt|gross (?:monthly |annual )?salary|monthly (?:gross )?salary|salary (?:fixed salary|scale P|monthly salary|according to|of [€£$]|€)|employment contract|doctoral (?:student )?employment|employment as a doctoral|contractual salary|employment as (?:a )?phd|\d+%, [^,]{2,35}, fixed-term|will be employed as (?:a )?(?:doctoral|phd))'
FULL=r'全额奖学金|financement intégral|vollfinanziert|\bfully[ -]funded\b|full (?:tuition fees?|fees?)[^.]{0,90}(?:stipend|living costs|maintenance)|(?:stipend|maintenance).{0,60}full (?:tuition fees?|fees?)'
def datevalue(v):return parse_date(v.replace('.',' ') if re.fullmatch(MONTH_DOT,v) else v)
def window_detail(body,r):
 x=r.get('check',{})
 candidates=[]
 for pat in (LIMIT,CUTOFF):
  for m in re.finditer(pat,body,re.I):
   v=datevalue(m[1])
   if v:candidates.append((v,m[0]))
 dates={v for v,_ in candidates}
 if len(dates)>1:raise ValueError('官网列出多个截止日，需按批次复核')
 end,proof=candidates[0] if candidates else ('','')
 if end and r.get('deadline') and end!=r['deadline']:raise ValueError('官网和来源截止日期不一致')
 cycle=excerpt(CYCLE,body,28,60)
 if cycle:proof+=' … '+cycle
 year=bool(re.search(YEAR,body,re.I))
 if year and end:raise ValueError('全年受理与固定截止日并存')
 if not end and not year and not cycle:raise ValueError('官网未明确有效申请期')
 if year and re.search(r'(?:start date|commencing|starting date)\s*:?\s*\w+ 20\d\d',body,re.I):raise ValueError('全年标签与入学批次需核对')
 if year:proof+=excerpt(YEAR,body)
 opened=re.search(START,body,re.I)
 start=datevalue(opened[1]) if opened else ''
 if start and end and start>end:raise ValueError('官网起止日期冲突')
 exact='';zone=''
 if end:
  clock=re.search(re.escape(candidates[0][1])+r'[, ]+(?:at )?(\d{1,2}):(\d\d)\s*(CET|CEST|GMT|UTC|BST|JST)?\b',body,re.I)
  if clock and (clock[3] or r['country'] in ZONES):
   offset={'CET':1,'CEST':2,'GMT':0,'UTC':0,'BST':1,'JST':9}
   tz=timezone(timedelta(hours=offset[clock[3].upper()])) if clock[3] else ZoneInfo(ZONES[r['country']])
   exact=datetime.fromisoformat(end).replace(hour=int(clock[1]),minute=int(clock[2]),tzinfo=tz).isoformat()
   zone=clock[0]
 return dict(deadline=end,opens=start,proof=proof,exact=exact,zone=zone,cycle='官网明确每年招收。下一轮时间请以新简章为准。' if cycle else '',annual=year,rolling=bool(re.search(ROLL,body,re.I)),untilFilled=bool(re.search(UNTIL_FILLED,body,re.I)),closed=bool(re.search(CLOSED,body,re.I)))
def page_record(r,u):
 school=r['school']
 d,official,at=read_page(u,school,dynamic=True) if r.get('auto') and not host(u).endswith('.varbi.com') else read_page(u,school)
 source=r['source'];primary=r.get('auto') or source in FEEDS and bool(FEEDS[source][1])
 if r.get('auto') and not authorized(official,school):raise ValueError('未确认官网归属')
 h=val(d,'//h1') if source!='FAPESP' else val(d,'//h3[contains(@class,"en")]')
 if r.get('program'):raise ValueError('资助政策未提供已核实的当期简章')
 if not h or not phd(h) and source!='FAPESP':raise ValueError('未匹配到官网博士项目标题')
 if normalize(h)!=normalize(r['title']) and not (source=='根特大学博士招聘' and normalize(r['title']).startswith(normalize(h))):
  raise ValueError('官网标题与线索不一致')
 text=txt(d)
 if host(official)=='jobs.ethz.ch':text=text.split('About ETH Zürich')[0]
 r['_matched']=True
 if r.get('stale'):raise ValueError('原始来源未更新')
 timeinfo=window_detail(text,r)
 salary=re.search(r'\bLöneform (?:månadslön|fast (?:månads)?lön|lön enligt|enligt|individuell|doktorand)[^<>]{0,115}?(?= Antal | Sysselsättningsgrad | Ort )',text,re.I)
 job=salary[0] if salary else excerpt(PAY,text,16,95)
 full=excerpt(FULL,text,20,105)
 if not job and not full:raise ValueError('官网未明确全额资助或受雇待遇')
 if re.search(r'not fully.funded|only partially funded|partially.funded position|self.funded only',text,re.I):raise ValueError('官网资助条款有限制')
 kind='job' if job else 'full'
 prior=r.get('check',{})
 details=links(d,dict(r,url=official),text)
 buttons=[urljoin(official,a.get('href')) for a in d.xpath('//a[@href]') if re.fullmatch('(?:logga in och )?sök jobbet|Ansök nu|jetzt bewerben|postuler|Apply (?:now|online now|for position|online)',txt(a),re.I)]
 form=next((v for v in buttons if v.startswith('https://') and (host(v)==host(official) or authorized(v,school) or host(v) in ('emea2.softfactors.com','job.utwentecareers.nl')) and v!=official),'')
 if not form and not details['mail'] and not re.search(r'sök jobbet|ansök nu|jetzt bewerben|postuler|how to apply|apply (?:now|online|here|for position)|applications? (?:must|should|can|are to) be|submit (?:your |an )?application|application (?:portal|procedure|process|form)|please apply|solliciteer|apply via|applications? (?:are|is) (?:invited|welcome)',text,re.I):raise ValueError('官网缺少申请说明')
 posted=re.search(rf'(?:publicerat|veröffentlicht am|publié le|date published|published|publication date|publicado em)[ :]+({MONTH_DOT}|{DATE})',text,re.I)
 post=datevalue(posted[1]) if posted else parse_date(str(jobposting(d).get('datePosted',''))[:10])
 if not post and r['source'] in ('ETH Zürich','FAPESP'):post=r.get('published','')
 end=timeinfo['deadline']
 if post and end and post>end:raise ValueError('发布日期晚于截止日期')
 if post and post>date.today().isoformat():raise ValueError('发布时间尚未到达')
 restricted=excerpt(r'only (?:open|available) (?:to|for)|fully.funded for (?:home|UK)|home (?:students|fees) only|home fee status|overseas fee difference|fee shortfall|only (?:UK|EU) (?:students|applicants)',text,8,115)
 x={**details,**timeinfo,'fundingUrl':official,'official':official,'confirmed':True,'at':at,'state':'时间已核对','form':form,'apply':official,'pay':job or full,'degree':'博士项目','fields':prior.get('fields',[]),'unit':prior.get('unit',''),'institution':SITES.get(school) or dict(url='https://'+host(official)+'/',checked=True)}
 if r.get('auto') and (host(official).endswith('.varbi.com') or 'sök jobbet' in text.lower()):
  if not form or not post or not timeinfo['deadline']:raise ValueError('招聘站缺少申请入口或公告日期')
  if re.search(r'licentiatexamen.{0,30}(?:som mål|efter två år)|målet är (?:en )?licentiatexamen',text,re.I):raise ValueError('需确认是否授予博士学位')
  x['method']='点击招聘页的“Sök jobbet”或“Logga in och sök jobbet”，登录校方招聘系统并按公告上传材料。'
  city=re.search(r' Ort (.{1,60}?) (?:Län|Land) ',text)
  if city:r['city']=city[1]
 if restricted:
  x['restriction']='本地学费资格优先，国际生需核对' if 'eligible home students' in restricted.lower() else '申请资格或学费覆盖有限制'
  x['flag']=restricted
 if prior.get('topicHints'):x['topicHints']=prior['topicHints']
 if not x.get('method'):x['method']=excerpt('apply for position|how to apply|apply now|apply online|application procedure',text,15,100)
 if prior.get('degreeProof') and normalize(prior['degreeProof'].strip(' …')) in normalize(text):
  x.update(degree=prior['degree'],degreeProof=prior['degreeProof'])
 if source=='根特大学博士招聘':h=r['title']
 if primary and not r.get('desc'):r['desc']=excerpt(r'arbetsuppgifter|projektbeskrivning|forskningsprojekt|you will|research project|project description|your research|job description|the project|project background',text,0,420)
 r.pop('_matched',None)
 return {**r,'title':h,'check':x,'kind':kind,'annual':x['annual'],'rolling':x['rolling'],'published':post,'deadline':end,'evidence':x['pay'],'world':bool(re.search(r'all nationalities|regardless of nationality|open to international (?:applicants|students)|applicants from all over the world',text,re.I))}

def resolve(r):
 u=official_url(r)
 if u:return u
 if r['source'] in FEEDS:
  d,_,_=read_page(r['url'])
  org=jobposting(d).get('hiringOrganization',{})
  heading=val(d,'//h1')
  school=org.get('name','') if isinstance(org,dict) else ''
  if school and heading:r['title']=heading
  r['school']=school or r['school'] or next((s for s in SITES if len(s)>6 and s.casefold() in heading.casefold()),'')
 else:
  try:d=html.fromstring(read_detail(r)[0],parser=html.HTMLParser(encoding='utf-8'))
  except Exception:d=None
 school=r['school']
 if not school:raise ValueError('未取得可信的招生机构信息')
 if d is not None:
  for a in d.xpath('//a[@href]'):
   url=urljoin(r['url'],a.get('href').strip())
   if url.startswith('https://') and authorized(url,school) and re.search(r'/job/|/vacanc|/position/|/what:job|/jobs/|/phd-project',url,re.I) and len(urlsplit(url).path)>17:
    return url
 # Look for a matching vacancy on the institution site. A homepage alone does not qualify.
 home=SITES.get(school,{}).get('url','')
 if home:
  d,final,_=read_page(home,school)
  for a in d.xpath('//a[@href]'):
   u=urljoin(final,a.get('href'))
   if normalize(txt(a))==normalize(r['title']) and authorized(u,school):return u
 raise ValueError('未找到可信的官网项目页')

def fingerprint(c,r):
 # Never key reuse by title alone. Keep search rank and polling timestamps out of the signature.
 r=r or {}
 facts={k:v for k,v in r.items() if k not in ('first','check','last','seen')}
 facts['check']={k:v for k,v in r.get('check',{}).items() if k not in ('at','verified','postStamp')}
 return key(json.dumps(['gate-6',c,facts,domain(r.get('school',''))],sort_keys=True,ensure_ascii=False))
def reusable(entry,signature,instant):
 if not entry or entry.get('signature')!=signature:return False
 record=entry['record']
 if record.get('stale') or record.get('archived') or record['check'].get('issue'):return False
 if record.get('auto'):
  if not authorized(record['check']['official'],record['school']):return False
  if record['check'].get('form') and not authorized(record['check']['form'],record['school']):return False
 age=instant-datetime.fromisoformat(record['check']['at'])
 if not timedelta()<=age<timedelta(hours=24):return False
 if record.get('deadline') and abs((date.fromisoformat(record['deadline'])-instant.date()).days)<=3:return False
 return classify(copy.deepcopy(record),instant)!='review'

def official_key(r):
 url=r['check']['official'].split('?utm_')[0]
 return re.sub(r'([.]varbi[.]com/)[a-z]+(/what:job/jobID:\d+).*',r'\1*\2',url)

def consolidate(rows,accepted):
 # Preserve subject tags and saved IDs across duplicate listings for exactly the same official vacancy.
 grouped=defaultdict(list)
 for r in accepted:grouped[official_key(r)].append(r)
 for r in rows:
  if r.get('archived'):continue
  group=grouped[official_key(r)]
  r['aliases']=sorted({v['id'] for v in group if v['id']!=r['id']})
  for field in ('fields','topicHints'):
   labels=list(dict.fromkeys(x for v in group for x in v['check'].get(field,[])))
   if labels:r['check'][field]=labels

def build(candidates,extras,meta,progress=None):
 dynamic,additional,report=discover(candidates['results'])
 extras=extras+dynamic
 sources={**candidates['sources'],**meta,**additional}
 previous=snapshot()
 prior={r['id']:r for r in previous.get('rows',[])}
 merged=candidates['results']+extras
 # Retry unresolved university postings even if the rotating feed is absent this round.
 present={r['id'] for r in merged}
 for lead in previous.get('pending',[]):
  if lead.get('program') or lead['id'] in present or not lead.get('auto'):continue
  if not authorized(lead['url'],lead['school']):continue
  if datetime.now(timezone.utc)-datetime.fromisoformat(lead['first'])>timedelta(days=30):continue
  merged.append(dict(lead,check={},level='',window='review'))
  sources.setdefault(lead['source'],previous['sources'].get(lead['source'],dict(url=lead['url'],count=1,pages=0)))
 tasks=[];counts=Counter();accepted=[];queue=[]
 for c in CALLS:
  existing=next((r for r in merged if r['school']==c[0] and (r.get('program') or c[0].endswith('(ISTA)') and r['id']=='1e46207a9b61eedd')),None)
  if existing:merged.remove(existing)
  if c[1] not in sources:sources[c[1]]=dict(url=c[4],count=1,pages=1,total=1,time=now(),error='')
  tasks.append((c,existing))
 # Adjacent requests to the same host are serialized and reuse the same evidence.
 random.Random(17).shuffle(merged)
 tasks.extend((None,r) for r in merged)
 if progress:progress(0,len(tasks))
 old=previous.get('memo',{});memo={};skipped=0
 instant=datetime.now(timezone.utc)
 def one(task):
  c,r=task
  src=c[1] if c else r['source']
  try:
   ident='call:'+c[4] if c else src+':'+r['id']
   signature=fingerprint(c,r)
   entry=old.get(ident)
   # Changed parsing rules require re-reading the original evidence, even when its URL stayed unchanged.
   if (not r or not r.get('auto') or (entry or {}).get('parser')==2) and reusable(entry,signature,instant):
    return copy.deepcopy(entry['record']),src,'',ident,signature,True
   refresh.force=bool(entry and not reusable(entry,signature,instant))
   if c:record=check_call(c,r)
   else:
    u=resolve(r)
    if not u:raise ValueError('未取得官方入口')
    record=page_record(r,u)
   record.pop('level',None)
   return record,src,'',ident,signature,False
  except Exception as e:
   if isinstance(e,ValueError) and str(e) and re.match(r'[\u4e00-\u9fff]',str(e)):why=str(e)
   elif hasattr(e,'response'):why='官网访问失败 · HTTP '+str(e.response.status_code)
   else:why='官网暂不可读或页面格式变化'
   return None,src,why,locals().get('u',''),None,False
  finally:refresh.force=False
 with ThreadPoolExecutor(12) as pool:
  futures={pool.submit(one,t):t for t in tasks}
  for i,f in enumerate(as_completed(futures),1):
   record,src,why,ident,signature,reused=f.result()
   if record:
    skipped+=int(reused)
    memo[ident]=dict(signature=signature,record=record,parser=2)
    accepted.append(record)
   else:
    counts[why]+=1
    c,r=futures[f]
    lead=candidate(c,r,why,ident,(r or {}).get('_matched',False))
    if lead and r and r.get('auto'):lead['auto']=True
    queue.append(lead)
    if c:sources[src]['error']=why
   if progress:progress(i,len(tasks))
 # Deduplicate original platform leads and university vacancies while retaining previous saved IDs.
 accepted.sort(key=lambda r:(r['id'] not in prior,r['source'] in FEEDS,-len(r['check'].get('fields',[])),r['id']))
 seen=set();rows=[];duplicate=0;pairs=[]
 for r in accepted:
  ident=(normalize(r['school']),normalize(r['title']))
  url=r['check']['official'].split('?utm_')[0]
  canonical=official_key(r)
  if canonical in seen or r['id'] in seen or url in seen or ident in seen:
   primary=next((v for v in rows if v['id']==r['id'] or official_key(v)==canonical or (normalize(v['school']),normalize(v['title']))==ident),None)
   if primary:pairs.append(dict(title=r['title'],source=r['source'],target=primary['id']))
   duplicate+=1;continue
  seen.update((r['id'],ident,url,canonical))
  if r['id'] in prior:r['first']=prior[r['id']]['first']
  rows.append(copy.deepcopy(r))
 consolidate(rows,accepted)
 excluded=queue.count(None)
 pending,merged_pairs=unique_pending(queue,rows,normalize,official_key)
 duplicate+=len(merged_pairs);pairs.extend(merged_pairs)
 fresh=len(rows)
 pending_ids={r['id'] for r in pending}
 # Preserve prior official evidence, without treating disappearance as proof of closure.
 for rid,r in prior.items():
  if rid in pending_ids or rid in seen or official_key(r) in seen or not r.get('deadline'):continue
  rows.append({**r,'archived':True})
 if not fresh and prior:raise RuntimeError('本次未取得可核实项目，沿用上次结果')
 summary=dict(newRows=fresh+len(pending),excluded=excluded,history=len(rows)-fresh)
 store=dict(time=now(),summary=summary,pairs=pairs,pending=pending,memo=memo,reused=skipped,discovery=report,sources=sources,rows=rows,checked=len(tasks),reasons=counts,duplicates=duplicate)
 save(store,pending)
 return materialize(store)
def save(store,pending):
 for file,obj in [(ROOT/'data/queue.json',pending),(STORE,store)]:
  tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8');tmp.replace(file)
if __name__=='__main__':
 extras,meta=expand()
 def progress(n,total):
  if n%100==0 or n==total:print(n,total,flush=True)
 p=build(assemble(),extras,meta,progress)
 print('reused',p['reused'],'leads',p['discovery']['leads'],len(p['results']),Counter(r['window'] for r in p['results']),p['reasons'])
