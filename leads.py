"""Public candidates. Never treat discovery, a domain match or a calendar guess as evidence."""
import re
from urllib.parse import urlsplit
from datetime import datetime,timezone,timedelta
from campus import FEEDS,SITES,authorized,host,key
from sources import SOURCES,now

def web(u):
 try:
  v=urlsplit(u or '')
  return u if v.scheme=='https' and v.hostname and '.' in v.hostname and v.username is None and v.port in (None,443) and not re.search(r'[\\\x00-\x20]',u) else ''
 except (ValueError,TypeError):return ''

def stage(reason,matched):
 if re.search('不一致|晚于|多个|冲突|有变',reason):return 'conflict'
 if re.search('受限|限制访问|暂不可|跳转|访问失败|不可读|格式|未更新|HTTP',reason):return 'blocked'
 return 'matched' if matched else 'pending'

def candidate(c,r,why,project='',matched=False):
 r=r or {}
 if c:
  school,source,country,title,url=c[:5]
 else:
  school,source,country,title,url=[r.get(k,'') or '' for k in ('school','source','country','title','url')]
 url=web(url)
 if not url or not title or re.search(r'\bpost[ -]?doc(?:toral|s)?\b|博士后|博士後研究|self.funded only|unfunded position',title,re.I):return
 if why=='官网资助条款有限制':return
 if re.fullmatch(r'ph\.?d\.?(?:[ -]positions?)?|doctoral programs?|view programme information|after your phd|for (?:industrial )?phd (?:students|supervisors)|onboarding the phd programme',title.strip(),re.I):return
 prior=r.get('check') or {}
 home=SITES.get(school,{})
 inst=web(home.get('url')) if home.get('checked') else ''
 def belongs(u):
  try:return bool(web(u) and school and authorized(u,school))
  except ValueError:return False
 board=next((v[0] for v in FEEDS.values() if school and v[1]==school),'')

 if not inst and school:
  inst=next((web(site['url']) for name,site in SITES.items() if name.casefold()==school.casefold() and site.get('checked')),'')
 if c or (r.get('program') and source in SOURCES and SOURCES[source][0]==url):project=url
 elif not belongs(project):project=url if belongs(url) else ''
 dept=prior.get('dept','')
 if not belongs(dept):dept=''
 ident=r.get('id') or key(url)[:16]
 level=stage(why,bool(project and matched))
 return dict(id=ident,school=school or '机构身份待核实',title=title[:400],country=country or '地区待核实',
  source=source,city=r.get('city') or '',desc=(r.get('desc') or '')[:500],url=url,program=bool(c or r.get('program')),
  kind='check',first=r.get('first') or now(),published=r.get('published') or '',deadline=r.get('deadline') or '',
  level=level,window='review',check=dict(confirmed=False,at=now(),state='待核查',issue=why,project=project,
   board=web(board),unit=prior.get('unit',''),dept=dept,institution=dict(url=inst,checked=bool(inst)),fields=prior.get('fields',[])))

def hold(r,instant):
 x=r['check']
 end=r.get('deadline','')
 from zoneinfo import ZoneInfo
 day=instant.astimezone(ZoneInfo(x.get('timezone') or 'UTC')).date().isoformat()
 state='review'
 if r.get('archived'): reason='本轮未重新发现，历史信息待复核'
 elif end==day and not x.get('exact'): reason='今日截止，具体时刻待核实'
 elif x.get('opens','')>day or (r.get('published') or '')>day: reason='尚未开放';state='future'
 else:reason=x.get('issue') or '超过 24 小时未复核'
 return dict(r,level='matched',window=state,kind='check',check=dict(x,confirmed=False,project=x.get('official',''),state='待核查',issue=reason))

def unique_pending(entries,verified,normalize,canonical):
 seen={};extra=[];pairs=[]
 def keys(r):
  result=[r['id'],r['url']]
  if (r.get('check') or {}).get('official'):result.append(canonical(r))
  if r.get('school') and r['school']!='机构身份待核实':result.append((normalize(r['school']),normalize(r['title'])))
  return result
 for r in verified:
  for k in keys(r):seen[k]=r
 for r in entries:
  if not r:continue
  ids=keys(r)
  main=next((seen[k] for k in ids if k in seen),None)
  if main:
   if r['id']!=main['id']:main['aliases']=sorted(set(main.get('aliases',[])+[r['id']]))
   pairs.append(dict(title=r['title'],source=r['source'],target=main['id']))
  else:
   for k in ids:seen[k]=r
   extra.append(r)
 return extra,pairs
