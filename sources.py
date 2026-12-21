"""Public listing adapters. Store only listing metadata and a short evidence excerpt."""
import re, time, json, hashlib, os
from urllib.parse import urljoin,urlparse
from datetime import date,datetime,timezone
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import httpx
from lxml import html

ROOT=Path(__file__).parent
FILE=ROOT/'data'/'latest.json'
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def clean(s):return ' '.join(s.replace('\u200b','').split())
def txt(e):return clean(' '.join(e.xpath('.//text()[not(parent::script or parent::style)]')))
def val(e,path):
    arr=e.xpath(path)
    return txt(arr[0]) if arr else ''
def match(p,s):
    a=re.search(p,s,re.I)
    return a[1] if a else ''
def engdate(s):
    a=match(r'(\d{1,2} [a-z]{3,9} 20\d\d)',s)
    for fmt in ['%d %B %Y','%d %b %Y']:
        try:return datetime.strptime(a,fmt).date().isoformat()
        except ValueError:pass
    return ''
def get(url):
    r=httpx.get(url,timeout=14,follow_redirects=True,headers={'User-Agent':'PhDRadar/1.0 (personal academic vacancy tracker)'})
    r.raise_for_status()
    return html.fromstring(r.content,parser=html.HTMLParser(encoding='utf-8'))
def item(title,school,country,url,desc='',deadline='',city='',kind='',evidence='',**kw):
    if not title or not school or urlparse(url).scheme!='https':return
    # A closed call still belongs in the historical view.
    if not kind:
        t=title+' '+desc
        if re.search(r'\b(?:post[- ]?doc|postdoctoral|post-doctoral)\b',title,re.I) or re.search(r'unfunded|self.funded|partially funded|not fully.funded',t,re.I):return
        if re.search(r'Master of Research|\bMRes\b',t,re.I) and not re.search('phd|doctor',title,re.I):return
        salary=re.search(r'\b(?:salar(?:y|ies|ied)|paid PhD|employment contract|gross|wage|employed as|employment as)\b',t,re.I)
        full=re.search(r'\bfully[ -]funded|\bfull[ -](?:funding|scholarship|studentship)',t,re.I)
        kind='job' if salary else 'full' if full else 'check'
    return dict(title=title,school=school,country=country,url=url,desc=desc[:620],deadline=deadline,city=city,kind=kind,evidence=evidence,**kw)

AP='https://academicpositions.com/jobs/position/phd'
AT='https://www.academictransfer.com/en/jobs/?q=phd'
ETH='https://jobs.ethz.ch/'
FP='https://www.findaphd.com/phds/?Keywords=fully+funded'
BR='https://oportunidades.fapesp.br/'
def academic(d,_):
    rows=d.xpath('//*[@data-page-slug]')
    if not rows:raise ValueError()
    for e in rows:
        title=val(e,'.//h3')
        if not re.search(r'\b(?:ph\.?d|doctoral|doctorand|doctorate|doktorand)',title,re.I):continue
        a=e.xpath('.//a[contains(@class,"job-link")]')
        if not a:continue
        loc=val(e,'.//span').split(',')
        school=val(e,'.//p')
        desc=val(e,'.//p[2]') or val(e,'(.//p)[last()]')
        t=txt(e)
        country=loc[-1].strip().removeprefix('The ')
        if not country:continue
        yield item(title,school,country,urljoin(AP,a[0].get('href')),desc,engdate(match('Closes (.{8,20})',t)),loc[0].strip() if len(loc)>1 else '',age=match('Published (.+? ago)',t),logo=next(iter(e.xpath('.//img/@src')),''))
def zurich(d,_):
    rows=d.xpath('//a[contains(@class,"job-ad__item__link")]')
    if not rows:raise ValueError()
    for e in rows:
        title=val(e,'.//h3')
        if not re.search(r'\b(phd|doctoral|doktorand)',title,re.I) or re.search('post.?doc',title,re.I):continue
        company=val(e,'.//div[contains(@class,"company")]')
        details=val(e,'.//div[contains(@class,"details")]')
        if 'heilbronn' in details.lower():country='Germany'
        else:country='Switzerland'
        yield item(title,'ETH Zürich',country,urljoin(ETH,e.get('href')),company,city=details.split(',')[1].strip() if ',' in details else '',kind='job',evidence='ETH 招聘岗位 · '+details+'。薪级和学费请查阅聘用条款。',published='-'.join(company.split(' ')[0].split('.')[::-1]))
def transfer(d,_):
    rows=d.xpath('//article[.//h3]')
    if not rows:raise ValueError()
    for e in rows:
        title=val(e,'.//h3')
        if not re.search(r'\b(phd|promovend|doctoral)',title,re.I) or re.search('post.?doc',title,re.I):continue
        times=e.xpath('.//time/@datetime')
        spans=e.xpath('.//span')
        if len(times)<2 or len(spans)<2:continue
        yield item(title,txt(spans[-1]),'Netherlands',urljoin(AT,e.xpath('.//a/@href')[0]),val(e,'.//p'),times[0][:10],txt(spans[-2]),published=times[1][:10],evidence='AcademicTransfer 博士招聘信息，合同与资助范围需查原文。')
def brazil(d,_):
    if 'FAPESP' not in txt(d):raise ValueError()
    for e in d.xpath('//a[@href]'):
        m=re.match(r'((?:Direct )?(?:Doctorate|PhD) .+?) Institu[ti]+ion: (.*?) City: (.*?) Deadline for submissions: (\d{4}-\d\d-\d\d) (.+)',txt(e))
        if m: yield item(m[1],m[2],'Brazil',urljoin(BR,e.get('href')),m[5],m[4],m[3],evidence='FAPESP 博士奖学金，资助额度与适用条件需核实。')
def find(d,country):
    if 'FindAPhD' not in txt(d) and 'PhD Projects' not in txt(d):raise ValueError()
    for a in d.xpath('//a[.//h3][contains(@href,"/phds/project/") or contains(@href,"/phds/programme/")]'):
        title=val(a,'.//h3')
        school=val(a,'.//div[contains(@class,"instLink")]')
        desc=val(a,'.//div[contains(@class,"phd-result__description")]').removesuffix('Read more')
        tags=' · '.join(txt(i) for i in a.xpath('.//span[contains(@class,"hoverTitle")]'))
        if 'funded' not in tags.lower() or 'self-funded' in tags.lower():continue
        yield item(title,school,country,urljoin(FP,a.get('href')),desc,engdate(tags),evidence=tags,world='Students Worldwide' in tags,rolling='Year round' in tags)
# University funding routes are monitored separately from live vacancies.
programmes=[
 ('日本文部科学省','MEXT','Japan','','日本政府研究留学生奖学金（博士方向）','https://www.studyinjapan.go.jp/en/planning/scholarships/mext-scholarships/','Tuition Exempted','含学费减免、每月奖学金及适用的旅费。获得研究留学生资格不等于正式录取为博士生，请核实推荐渠道。'),
 ('韩国科学技术院','KAIST','South Korea','Daejeon','KAIST 国际研究生奖学金（博士方向）','https://admission.kaist.ac.kr/intl-graduate/FinancialSupport/Scholarship/KAISTScholarship','Full tuition coverage','涵盖全额学费、医保及每月津贴。津贴和资格因院系及项目而异。'),
 ('土耳其政府奖学金','Türkiye Scholarships','Turkey','','土耳其政府全日制博士奖学金','https://www.turkiyeburslari.gov.tr/fulltimeprograms','Scope of the Scholarship','包含博士月津贴、学费、住宿、语言课程等，需核实国籍和学科限制。'),
 ('匈牙利政府奖学金','Stipendium Hungaricum','Hungary','','匈牙利政府博士奖学金','https://stipendiumhungaricum.hu/about/','Monthly stipend – doctoral level','免学费并提供月津贴和住宿支持，校方提示补助可能不足以负担全部生活开支。'),
 ('罗马尼亚政府奖学金','Romanian Government Scholarships','Romania','','罗马尼亚政府博士奖学金','https://scholarships.studyinromania.gov.ro/scholarship-about','financing the tuition expenses for the actual studies','提供学费资助和每月津贴。须确认国籍、专业、教学语言和导师同意要求。'),
 ('哈利法大学','Khalifa University','United Arab Emirates','Abu Dhabi','哈利法大学博士奖学金','https://www.ku.ac.ae/scholarships-postgraduate','Full or partial tuition fee coverage Monthly stipend','博士奖学金分多个等级，部分仅减免部分学费。请核对录取信中的学费减免比例和津贴。','check'),

 ('普林斯顿大学','Princeton University','USA','Princeton','博士生全额资助计划','https://gradschool.princeton.edu/financial-support/financial-support-model','full tuition','正常注册期内含全额学费、健康保险与基本生活津贴。'),
 ('康奈尔大学','Cornell University','USA','Ithaca','博士研究助理、助教及奖学金资助','https://gradschool.cornell.edu/financial-support/','Funding packages include tuition','校方说明约 99% 的博士生获得全额资助，具体以录取信为准。'),
 ('墨尔本大学','University of Melbourne','Australia','Melbourne','研究型博士全额学费与生活津贴奖学金','https://scholarships.unimelb.edu.au/awards/graduate-research-scholarships','Full fee offset','此处仅收录同时提供学费全免和生活津贴的奖学金类别。学费减免最长四年，生活津贴最长三年半，择优评选。'),
 ('南洋理工大学','Nanyang Technological University','Singapore','Singapore','NTU 博士研究奖学金','https://www.ntu.edu.sg/admissions/graduate/financialmatters/scholarships/rss','award also covers the annual tuition fee','涵盖学费和每月津贴。国际学生须承担教学、实验室工作等职责。'),
 ('阿卜杜拉国王科技大学','KAUST','Saudi Arabia','Thuwal','KAUST 博士全额奖学金','https://admissions.kaust.edu.sa/fees-funding','Full tuition','覆盖学费、实验室费用及生活津贴，待遇按学位阶段而异。'),
 ('泛非大学','Pan African University','Africa','','泛非大学博士全额奖学金','https://pau-au.africa/admissions/scholarships','offers full scholarships','涵盖学费和生活费，具体校区、国籍与年龄限制请查当期简章。'),
 ('奥塔哥大学','University of Otago','New Zealand','Dunedin','奥塔哥大学博士奖学金','https://www.otago.ac.nz/study/scholarships/university-of-otago-doctoral-scholarship','domestic tuition fees waiver','按本地学费标准减免，不含服务费及保险。项目正在评审，需确认开放情况。','check'),
 ('英属哥伦比亚大学','University of British Columbia','Canada','Vancouver','温哥华校区博士最低资助计划','https://www.grad.ubc.ca/awards/minimum-funding-policy-phd-students','minimum funding package','前四年的最低资助政策，学费可能从资助中扣减。','check'),
 ('香港研究资助局','Research Grants Council','Hong Kong','Hong Kong','香港博士研究生奖学金计划 HKPFS','https://cerg1.ugc.edu.hk/hkpfs/index.html','annual stipend','津贴及研究差旅支持，须另查各院校学费减免及当期申请时间。','check')]
def programme(d,p):
    cn,school,country,city,title,url,phrase,info,*kind=p
    t=txt(d)
    pos=t.lower().find(phrase.lower())
    if pos<0:raise ValueError()
    yield item(title,school,country,url,info,city=city,kind=(kind or ['full'])[0],evidence='…'+t[max(0,pos-75):pos+250]+'…',program=True,cn=cn)
SOURCES={
 'Academic Positions':(AP,academic,[(AP+('?page='+str(i) if i>1 else ''),None) for i in range(1,int(os.getenv('RADAR_AP_PAGES','120'))+1)]),
 'FindAPhD':(FP,find,[]),
 'ETH Zürich':(ETH,zurich,[(ETH,None)]),
 'AcademicTransfer':(AT,transfer,[(AT,None)]),
 'FAPESP':(BR,brazil,[(BR,None)]),
 **{p[0]:(p[5],programme,[(p[5],p)]) for p in programmes}
}
def collect(source):
    home,adapter,urls=SOURCES[source]
    errors=[];out=[];ok=0
    if adapter==academic:
        first_page=get(home)
        pages=[int(txt(a)) for a in first_page.xpath('//a[contains(@href,"?page=")]') if txt(a).isdigit()]
        urls=urls[:max(pages or [1])]
    if adapter==find:
        d=get(home)
        urls=[(urljoin(home,o.get('value')),txt(o).split(' (')[0].replace('UK / ',''))
                for o in d.xpath('//option[@data-filtertype="cid"][@value]') if '(' in txt(o) and o.get('value').startswith('/phds/')]
        if not urls:raise ValueError()
    # Follow each country's actual next link within a configurable budget.
    seen=set()
    for url,arg in urls:
        if url in seen:continue
        seen.add(url)
        try:
            doc=first_page if adapter==academic and url==home else get(url)
            if adapter==academic:
                # A paginated navigation bar can initially expose only part of the range.
                more=[int(txt(a)) for a in doc.xpath('//a[contains(@href,"?page=")]') if txt(a).isdigit()]
                urls.extend(SOURCES[source][2][len(urls):max(more or [0])])
            if adapter==find:
                from urllib.parse import parse_qs
                page=int(parse_qs(urlparse(url).query).get('PG',['1'])[0])
                for href in doc.xpath('//a[contains(@href,"PG=")]/@href'):
                    nxt=urljoin(url,href)
                    if urlparse(nxt).hostname!='www.findaphd.com' or not urlparse(nxt).path.startswith('/phds/'):continue
                    if parse_qs(urlparse(nxt).query).get('PG')==[str(page+1)] and page<int(os.getenv('RADAR_FIND_PAGES','5')):
                        if (nxt,arg) not in urls:urls.append((nxt,arg))
                        break
            rows=list(adapter(doc,arg))
            out.extend({**r,'source':source} for r in rows if r)
            ok+=1
        except Exception as exc:
            errors.append(reason(exc))
            if isinstance(exc,httpx.HTTPStatusError) and exc.response.status_code in (403,429):break
        if len(urls)>1:time.sleep(.45)
    if not ok:raise RuntimeError(errors[0] if errors else '未识别页面')
    return out,dict(pages=ok,total=len(urls),error='、'.join(sorted(set(errors))),time=now())
def reason(e):
    if isinstance(e,httpx.HTTPStatusError):return 'HTTP '+str(e.response.status_code)
    if isinstance(e,httpx.RequestError):return '连接失败或超时 · '+type(e).__name__
    if isinstance(e,RuntimeError):return str(e)
    return '页面结构或资助条款有变'
def saved():
    if FILE.exists():return json.loads(FILE.read_text())
    return dict(sources={},results=[],time=None)
def scan(progress=print):
    old=saved()
    status={};results=[]
    with ThreadPoolExecutor(7) as pool:
        jobs={pool.submit(collect,s):s for s in SOURCES}
        for f in as_completed(jobs):
            source=jobs[f]
            try:
                rows,meta=f.result()
            except Exception as e:
                rows=[]
                meta=dict(error=reason(e),pages=0,total=1,time=old['sources'].get(source,{}).get('time'))
            if meta['error']:
                links={r['url'] for r in rows}
                rows.extend({**r,'stale':True} for r in old['results'] if r['source']==source and r['url'] not in links)
            status[source]=dict(**meta,url=SOURCES[source][0],count=len(rows))
            results.extend(rows)
            progress(source,status[source])
    def identity(r):
        return re.sub(r'[\W_]+','',(r['school']+r['title']).casefold())
    seen=set();unique=[]
    prev={r['id']:r for r in old['results']}
    for r in sorted(results,key=lambda r:(bool(r.get('stale')),bool(r['deadline'] and r['deadline']<date.today().isoformat()),r['kind']=='check',not r['deadline'],r['source']!='ETH Zürich')):
        key=identity(r)
        if key in seen or r['url'] in seen:continue
        seen.update((r['url'],key))
        r['id']=hashlib.sha256(key.encode()).hexdigest()[:16]
        r['first']=prev.get(r['id'],{}).get('first',now())
        unique.append(r)
    data=dict(sources=status,results=unique,time=now())
    tmp=FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False))
    tmp.replace(FILE)
    return data
if __name__=='__main__':scan()
