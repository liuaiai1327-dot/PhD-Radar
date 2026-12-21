"""Extract evidence from each individual announcement, without extrapolating dates."""
import json,re,hashlib,html as entities
from datetime import datetime,date,timezone,timedelta
from urllib.parse import urlparse,parse_qs,urljoin
from lxml import html
from sources import ROOT,txt,val,clean,engdate,match
from fetchdetails import read_detail,fetch
from concurrent.futures import ThreadPoolExecutor

MONTH=r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
DAY=r'\d{1,2}(?:st|nd|rd|th|\.)?'
DATE=rf'(?:{DAY} {MONTH},? 20\d\d|{MONTH} {DAY},? 20\d\d|20\d\d-\d\d-\d\d|\d\d[./]\d\d[./]20\d\d)'
CUTOFF=rf'(?:application deadline|submission deadline|deadline (?:for (?:the )?(?:applications?|submissions?)|is)|apply (?:online |latest )?(?:by|until|before)|applications? (?:by|until|before)|(?:apply (?:early, but )?|submit (?:your )?application )no later than|closing date|deadline:|applications? (?:must|should) be (?:submitted|received) by)[ :,-]*(?:is |on |the |for the application package is )?({DATE})'
YEAR=r'(?:applications? (?:are )?accepted (?:all )?year[ -]round|year[ -]round applications?|apply (?:at any time|throughout the year)|applications? (?:are )?(?:open|accepted|welcome|invited) throughout the year)'
ROLL=r'(?:on a rolling basis|rolling (?:admissions?|applications?|review))'
UNTIL_FILLED=r'(?:until (?:the |both |all )?(?:positions? (?:is |are |has been |have been )?)?filled|until (?:a |the )?(?:suitable|qualified|successful) candidates? (?:is|are|has been) (?:found|selected|appointed|identified))'
EMAIL=r'[A-Za-z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
def parse_date(s):
    if not s:return ''
    s=re.sub(r'(?<=\d)(?:st|nd|rd|th|\.)(?=[ ,])','',s,flags=re.I)
    s=s.replace(',','').split('T')[0]
    for fmt in ['%Y-%m-%d','%d/%m/%Y','%d.%m.%Y','%d %b %Y','%d %B %Y','%B %d %Y','%b %d %Y']:
        try:return datetime.strptime(s,fmt).date().isoformat()
        except ValueError:pass
    return ''
def excerpt(p,s,before=45,after=100):
    m=re.search(p,s,re.I)
    if not m:return ''
    return s[max(0,m.start()-before):m.end()+after]
def normalize(s):return re.sub(r'[\W_]+','',entities.unescape(s).casefold())
def jobposting(d):
    for e in d.xpath('//script[@type="application/ld+json"]'):
        try:o=json.loads(e.text)
        except (ValueError,TypeError):continue
        if isinstance(o,dict) and o.get('@type')=='JobPosting':return o
    return {}
def links(d,r,body):
    apply='';dept='';label='';email=''
    for e in d.xpath('//a[@href]'):
        name=txt(e).strip()
        if len(name)>135:continue
        url=urljoin(r['url'],e.get('href'))
        for _ in range(2):
            parsed=urlparse(url)
            if parsed.path.lower().endswith('clickcount.aspx') or (parsed.hostname or '').endswith('.safelinks.protection.outlook.com'):
                url=parse_qs(parsed.query).get('url',[''])[0]
        if url in ('http://www.imprs-tp.mpg.de/','http://www.eui.eu/phd'):url=url.replace('http:','https:')
        p=urlparse(url)
        if p.scheme!='https' or not p.hostname or p.username or re.search(r'facebook|twitter|linkedin|instagram|/login|cdn-cgi|utm_campaign=ap-navbar',url):continue
        if not apply and (re.search('Official Application Portal',name,re.I) or url.startswith(('https://www.phd.tuebingen.mpg.de/3849/Apply-to-IMPRS','https://jobs.ethz.ch/job/view/')) and r['source']=='FindAPhD' or 'Application Instructions Please see more info here' in body and 'DC15' in name):
            apply=url
        if re.match(r'^(?:Solliciteer nu|apply (?:online|now|here|for this (?:job|position))|online application (?:form|portal|process)|application portal|submit (?:your )?application)',name,re.I) and not apply and url!=r['url']:
            apply=url
        if (not dept and re.search(r'^(?:website|visit institution website|research group|group website|lab website|ERIM)$|\b(?:lab|laboratory|department of|faculty of|school of|institute of|research group|chair of)\b',name,re.I)
          and not re.search(r'job|career|recruit|academicpositions|academictransfer|findaphd|/phds|apply|\.pdf|opportunities|vacan|benefit|privacy|admission|wikipedia',url,re.I)
          and not re.search(r'apply|employer|opportunities|employee',name,re.I)):
            dept=url;label=name
    if r['source']=='FAPESP':
        email=match(r'E-mail for proposal submission: ('+EMAIL+')',body)
    if not email and not apply:
        email=match(r'(?:email (?:your|the following)|send (?:their|your|a |the following)|submit (?:your|their)|applications? (?:should|must) be (?:sent|submitted)).{1,145}?('+EMAIL+')',body)
    if not email and not apply:
        email=match(r'(?:email the following|send an email (?:directly )?to|send a cover letter|application[s]? (?:which )?should be (?:made|sent|emailed)|should be sent to Dr|submit a detailed CV to).{0,125}?('+EMAIL+')',body)
    method=excerpt(r'how to apply|application instructions|official application portal|applications? (?:which )?should be|send a cover letter|submit a detailed CV|should be sent to Dr|we only accept applications|apply (?:through|via|online|using|by|for the position)|online application (?:portal|system|process)|to submit your application|email your materials|e-mail for proposal submission|please (?:send|submit) your|submit your application',body,15,175)
    if email:
        context=excerpt(re.escape(email),body,115,75)
        if re.search(r'for queries|for enquiries|for information|contact the .* office|for questions',context,re.I):email=''
        else:method=context
    return dict(apply=apply,dept=dept,deptLabel=label,mail=email,method=method)
def inspect(row):
    raw,at=read_detail(row)
    d=html.fromstring(raw,parser=html.HTMLParser(encoding='utf-8'))
    j=jobposting(d);src=row['source'];ap=src=='Academic Positions';fp=src=='FindAPhD'
    head=val(d,'//h1') if src!='FAPESP' else val(d,'//h3[contains(@class,"en")]')
    if normalize(row['title']) not in [normalize(head),normalize(j.get('title',''))]:return {'issue':'详情页标题与列表不一致，暂不采信','at':at}
    notes=[];body='';fields=[];visible='';posted='';unit='';zone='';exact='';year=False
    if ap:
        dl={val(e,'./dt'):val(e,'./dd') for e in d.xpath('//dl/div[dt]')}
        visible=engdate(dl.get('Application deadline',''))
        posted=engdate(dl.get('Published',''))
        zone=dl.get('Application deadline','') if visible else ''
        fields=[txt(a) for a in d.xpath('//dl//dd//a[contains(@href,"/jobs/field/")]')]
        body=val(d,'//main').split('Job details Title')[0].split('More jobs from')[0]
    elif fp:
        body=' '.join(txt(e) for e in d.xpath('//div[contains(@class,"phd-sections__description") or contains(@class,"phd-sections__funding-notes")]'))
        heading=txt(d).split('About the Project')[0].split('About the Programme')[0][-1250:]
        year=bool(re.search(YEAR,heading,re.I))
        visible=parse_date(match('('+DATE+')',heading))
        fields=[txt(a) for a in d.xpath('//a[contains(@class,"phd-data")]') if not a.get("title") and "/phds/" in a.get("href","") and not re.search(r"\?[gM]",a.get("href",""))]
        unit=val(d,'//*[contains(@class,"phd-header__department")]')
    elif src=='AcademicTransfer':
        times=d.xpath('//time/@datetime')
        if len(times)>=2:
            visible=times[0][:10];posted=times[1][:10]
        body=txt(d).split('Employer information')[0]
    elif src=='ETH Zürich':
        body=txt(d).split('About ETH Zürich')[0]
        unit=row['desc'].partition('|')[2].strip()
    elif src=='FAPESP':
        body=txt(d);visible=match(r'Deadline for submissions: (\d{4}-\d\d-\d\d)',body)
        field=match('Working area: (.*?) Quantidade',body)
        if field:fields=[field]
    jp=j.get('datePosted') or ''
    structured=parse_date(jp[:10])
    if structured and posted and posted!=structured:notes.append('发布日期字段不一致')
    posted=posted or structured or row.get('published','')
    if not parse_date(posted):posted=''
    expires=j.get('validThrough') or ''
    valid=parse_date(expires[:10])
    if visible and valid and visible!=valid:notes.append('公告显示的截止日期与网页数据不一致')
    if ap and visible==valid and re.search(r'T\d\d:\d\d.*[+-]\d\d:\d\d$',expires):exact=expires
    dates=list(dict.fromkeys(filter(None,[row['deadline'],visible]+[parse_date(m[1]) for m in re.finditer(CUTOFF,body,re.I)])))
    deadline=dates[0] if dates else ''
    if len(dates)>1:notes.append('发现多个截止日期 '+' / '.join(dates))
    if posted and (posted>date.today().isoformat() or (deadline and posted>deadline)):notes.append('发布时间异常')
    if posted and (date.today()-date.fromisoformat(posted)).days>365:notes.append('发布已超一年，请确认本轮申请')
    if re.search(r'(?:start|commence).{0,65}?(?:before|in|by) (?:[A-Z][a-z]+ )?20(?:1[0-9]|2[0-4])\b',body):notes.append('正文提及往年入学时间')
    if row.get('published') and posted and row['published']!=posted:notes.append('列表与详情发布日期不同')
    annual=year or bool(re.search(YEAR,body,re.I))
    rolling=bool(re.search(ROLL,body,re.I))
    until_filled=bool(re.search(UNTIL_FILLED,body,re.I))
    if deadline and annual:notes.append('公告同时注明全年受理和固定截止日期')
    if row.get('rolling') and not annual:notes.append('详情页未确认全年接受申请')
    if re.search(r'(?:no longer accepting applications|applications (?:have |are )?(?:now )?closed|this (?:job|position|advertisement) (?:is no longer available|has (?:expired|been filled)))',body,re.I):notes.append('可能已停止受理')
    evidence=excerpt(CUTOFF,body,28,42) or excerpt(ROLL+'|'+UNTIL_FILLED+'|'+YEAR,body,25,75)
    # validThrough may be the listing expiry (e.g. 2090) even when there is no actual deadline.
    for pattern,source in [(YEAR,heading if year else body),(ROLL,body),(UNTIL_FILLED,body)]:
        if re.search(pattern,source,re.I) and not re.search(pattern,evidence,re.I):
            evidence+=' … '+excerpt(pattern,source,32,68)
    confirmed=bool((visible or (deadline and not row['deadline'])) and deadline)
    if annual and not deadline:confirmed=True
    if (rolling or until_filled) and not deadline:confirmed=True
    if not unit:
        unit=match(r'\b((?:Department|Faculty|School|Institute|Centre|Center) (?:of|for) [A-Z][^,;.:()|]{2,72})(?:[,;.:()|])',body)
        if re.search(r'\b(?:and the|we|is|offers|seeks|invites|has|at|are|will|conducts)\b',unit,re.I):unit=''
        if re.search(r'\b(?:positions?|doctoral|PhD|student|leading|learning|nearly|internationally|since|in Sweden|which|where|one|with|focus|join|located|your|you|an|from|that|this|by|as|our)\b',unit,re.I) or unit.strip() in row['school']:unit=''
        unit=unit.strip().removesuffix(' '+row['city']).strip()
    if unit.endswith(' in') or unit.startswith('center for interdisciplinary research in'):unit=''
    extra=links(d,row,body)
    if 'EEMCS' in body and row['school']=='University of Twente':
        unit='Faculty of Electrical Engineering, Mathematics and Computer Science'
        if not extra['dept']:extra.update(dept='https://www.utwente.nl/en/eemcs/',deptLabel='EEMCS')
    if 'KAUST' in row['school'] and 'admissions.kaust.edu.sa' in entities.unescape(str(raw)):
        extra.update(apply='https://admissions.kaust.edu.sa/how-to-apply',method='从 KAUST 官方招生页查看本轮时间和材料，在招生系统选择博士专业并提交。')

    if re.search('(?:applications?|apply).{0,55}?(?:via|by) e-?mail.{0,30}not',body,re.I):extra['mail']=''
    if extra['deptLabel'] in [row['school'],'the '+row['school']]: extra.update(dept='',deptLabel='')
    flag=excerpt(r'additional fees may apply|only (?:covers?|available to) (?:EU|domestic|UK)|home fees only|international fee difference|must cover the difference|self-funded only',body,50,90)
    # Only assign a training route when the announcement names it.
    degree='博士项目'
    context=' '.join([row['title'],row.get('desc',''),body,row.get('evidence','')])
    for typ,pattern in [
        ('校企联合培养',r'\bindustrial (?:phd|doctorate|doctoral)|industry[- ]sponsored phd|\bCIFRE\b'),
        ('联合培养',r'\bjoint (?:phd|doctorate|doctoral degree)|double doctoral degree|cotutelle'),
        ('博士培养网络',r'\bdoctoral (?:training )?networks?\b|\bMSCA[- ]DN\b'),
        ('结构化博士项目',r'\bstructured (?:ph\.?d\.?|doctoral) (?:programme|program|training|studies)'),
        ('课题组招收',r'\bphd (?:research )?project\b|join (?:the |a |our )?[^.]{0,65}?(?:research group|laboratory|lab)\b|\bsupervised by\b')
    ]:
        if re.search(pattern,context,re.I):
            degree=typ
            extra['degreeProof']=excerpt(pattern,context,32,68)
            break
    pay=excerpt(r'gross (?:monthly |annual )?salary|monthly salary|salary (?:is|of|scale|starts)|salary agreement|employment contract|salaried (?:position|doctoral)|will be employed|employment as a doctoral|doctoral student employment',body,18,105)
    if 'Students Only' in row.get('evidence',''):extra['restriction']=match(r'\(([^()]*Students Only)\)',row['evidence'])
    return dict(degree=degree,pay=pay,at=at,posted=posted,postStamp=jp if structured==posted and ap else '',deadline=deadline,zone=zone,exact=exact,annual=annual,rolling=rolling,untilFilled=until_filled,visible=visible,issue=' · '.join(notes),confirmed=confirmed,fields=fields[:16],unit=unit,proof=evidence,flag=flag,**extra)
def verify(row):
    try:return inspect(row)
    except FileNotFoundError:return {'issue':'暂无可读取的公告详情'}
    except Exception:return {'issue':'详情结构异常，需人工核查'}
def audit(rows,refresh=True):
    listings=[r for r in rows if not r.get('program')]
    if refresh:fetch(listings)
    prior=ROOT/'data/checks.json'
    old=json.loads(prior.read_text()) if prior.exists() else {}
    checks={}
    for r in listings:
        rid=r['id']
        path=ROOT/'cache'/(rid+'.gz')
        stamp=path.stat().st_mtime_ns if path.exists() else None
        facts={k:v for k,v in r.items() if k not in ('first','last','seen')}
        signature=hashlib.sha256(json.dumps([facts,stamp],sort_keys=True).encode()).hexdigest()
        check=old.get(rid,{})
        if not stamp or check.get('issue') or signature!=check.get('_signature'):
            check=verify(r)
            check['_signature']=signature
        checks[rid]=check
    tmp=ROOT/'data'/'checks.tmp'
    tmp.write_text(json.dumps(checks,ensure_ascii=False))
    tmp.replace(ROOT/'data'/'checks.json')
    return checks
if __name__=='__main__':
    from sources import saved
    audit(saved()['results'],False)
