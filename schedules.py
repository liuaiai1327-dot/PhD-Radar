"""Per-programme checks. Never roll a prior deadline forward by a year."""
from sources import programmes
from campus import read_page,key,now,txt,host,EXTRA_HOSTS
import re
P={s:u for _,s,_,_,_,u,*rest in programmes}
# Dates are accepted only while their supporting passages still match the live official page.
CALLS=[
 ('Türkiye Scholarships','土耳其政府奖学金','Turkey','土耳其政府全日制博士奖学金',P['Türkiye Scholarships'],P['Türkiye Scholarships'],
  r'Graduate Scholarship Programme applications are received.{0,160}10 January and 20 February, which is the application period every year',r'Monthly Stipend.{1,120}PhD.{1,40}Tuition Fee',
  '','','','每年 1 月 10 日至 2 月 20 日。请核对下一年度简章及专业限制。','https://tbbs.turkiyeburslari.gov.tr/'),
 ('Romanian Government Scholarships','罗马尼亚政府奖学金','Romania','罗马尼亚政府博士奖学金',P['Romanian Government Scholarships'],P['Romanian Government Scholarships'],
  r'enrolment period begins on 16 February 2026 .{0,90}31 March 2026',r'financing the tuition expenses for the actual studies.{0,160}monthly scholarship',
  '2026-02-16','2026-03-31','','每年招生。上一轮为 2026 年 2 月 16 日至 3 月 31 日，下一轮日期待公布。','https://scholarships.studyinromania.gov.ro/'),
 ('KAUST','阿卜杜拉国王科技大学','Saudi Arabia','KAUST 博士全额奖学金 · 2027 年秋季第二轮','https://admissions.kaust.edu.sa/how-to-apply/admission-timelines',P['KAUST'],
  r'Fall 2027 admission is open.{0,150}Round 2 application open 28 September 2026 Round 2 application deadline 3 January 2027',r'Full tuition and bench fee coverage.{0,90}monthly stipend',
  '2026-09-28','2027-01-03','','','https://admissions.kaust.edu.sa/how-to-apply'),
 ('Stipendium Hungaricum','匈牙利政府奖学金','Hungary','匈牙利政府博士奖学金 · 2027/28','https://stipendiumhungaricum.hu/apply/',P['Stipendium Hungaricum'],
  r'Application timeline 2027-01-15 Submitting application.{0,40}Sending partner',r'Tuition-free education.{0,100}Monthly stipend.{0,10}doctoral level',
  '','2027-01-15','','','https://apply.stipendiumhungaricum.hu/'),
 ('Stanford Graduate School of Business','斯坦福大学商学院','USA','斯坦福大学商学院全奖博士 · 2027 年秋季','https://www.gsb.stanford.edu/programs/phd/admission','https://www.gsb.stanford.edu/programs/phd/financial-aid',
  r'PhD Program application for Fall 2027 closed on December 1, 2026',r'financial fellowship to qualified doctoral students that includes tuition, a living stipend',
  '','2026-12-01','','每年招收博士生。2027 年秋季入学申请已结束，下一轮日期待公布。',''),
 ('MIT Department of Economics','麻省理工学院经济系','USA','经济学与商业经济学博士 · 2027 年秋季','https://economics.mit.edu/academic-programs/phd-program/admissions','https://economics.mit.edu/academic-programs/phd-program/financial-support',
  r'application for a September 2027 start.{0,100}through December 15, 2026',r'full tuition for the academic year.{0,100}stipend',
  '2026-09-15','2026-12-15','','',''),
 ('Okinawa Institute of Science and Technology','冲绳科学技术大学院大学','Japan','OIST 五年制全奖博士 · 2027 年招生面试轮次','https://www.oist.jp/admissions/phd-program/apply-phd','https://www.oist.jp/admissions',
  r'Admissions Workshop 2027.{0,24}NOV 15, 2026 23:59 \(JST UTC\+9\)',r'PhD Program A fully-funded 5-year program',
  '','2026-11-15','2026-11-15T23:59:00+09:00','',''),
 ('Institute of Science and Technology Austria (ISTA)','奥地利科学技术研究院','Austria','ISTA 全奖博士项目 · 2027 年入学','https://phd.pages.ista.ac.at/phd-application-admission/','https://phd.pages.ista.ac.at/phd-program-overview/',
  r'deadline to submit applications is January 8, 2027, 3:00 PM CET',r'All our PhD students are fully funded.{0,95}salary',
  '','2027-01-08','2027-01-08T15:00:00+01:00','每年一轮。2027 年入学申请于 1 月 8 日中欧时间 15 时截止。',''),
 ('Gates Cambridge','盖茨剑桥奖学金','United Kingdom','盖茨剑桥博士全额奖学金','https://www.gatescambridge.org/apply/timeline/','https://www.gatescambridge.org/programme/the-scholarship/',
  r'Gates Cambridge manages two selection rounds each year',r'Gates Cambridge Scholarship covers the full cost of studying at Cambridge',
  '','','','每年两轮，按申请人类别和课程分别截止。请查课程目录和当年日程。',''),
 ('University of British Columbia · 4YF','英属哥伦比亚大学博士奖学金','Canada','UBC 四年制博士奖学金（4YF）','https://www.grad.ubc.ca/awards/four-year-doctoral-fellowship-4yf','https://www.grad.ubc.ca/awards/four-year-doctoral-fellowship-4yf',
  r'number of Four Year Fellowships each year',r'stipend plus full tuition coverage',
  '','','','每年分配名额，由各研究生项目确定截止日并遴选。',''),
 ('Victoria University of Wellington','惠灵顿维多利亚大学','New Zealand','惠灵顿博士奖学金','https://www.wgtn.ac.nz/scholarships/current/wellington-doctoral-scholarships','https://www.wgtn.ac.nz/scholarships/current/wellington-doctoral-scholarships',
  r'Three rounds each year closing 1 March, 1 July and 1 November',r'\$32,000 per annum stipend plus domestic tuition fees',
  '','','','每年三轮，通常于 3 月 1 日、7 月 1 日、11 月 1 日截止。学费按本地标准资助。',''),
 ('University of Waikato','怀卡托大学','New Zealand','怀卡托大学博士奖学金','https://www.waikato.ac.nz/study/scholarships/find-a-scholarship/university-of-waikato-doctoral-scholarship/','https://www.waikato.ac.nz/study/scholarships/find-a-scholarship/university-of-waikato-doctoral-scholarship/',
  r'Applications will be considered in four rounds each year.{0,50}Offer of Place',r'Up to .33,000 per year.{0,80}domestic tuition fees and Student Services Fee',
  '','','','每年四轮，须有录取通知方可参与评选。学费按本地标准资助。',''),
 ('Adelaide University','阿德莱德大学','Australia','CSC 与阿德莱德大学联合博士奖学金 · 校方提名申请','https://adelaide.edu.au/research/research-degrees/research-scholarships/','https://adelaide.edu.au/research/research-degrees/research-scholarships/',
  r'Adelaide University applications will be open from 01 October 2026 to 01 February 2027',r'China Scholarship Council - Adelaide University Partnership Scholarship Program provides.{0,140}fully funded research scholarship.{0,50}PhD',
  '2026-10-01','2027-02-01','','',''),
 ('Pan African University','泛非大学','Africa','泛非大学 2026 年全奖博士招生','https://www.au-pau.org/submission/','https://www.au-pau.org/submission/',
  r'Applications closed on 15/12/2025 Pan African University Special Call for Applications For 2026 scholarships',r'African Union Commission will offer full scholarships to the successful African candidates',
  '','2025-12-15','','',''),
 ('Nanyang Technological University','南洋理工大学','Singapore','南洋理工大学博士研究奖学金（NTU Research Scholarship）','https://www.ntu.edu.sg/admissions/graduate/radmissionguide',P['Nanyang Technological University'],
  r'There are two intakes each year.{0,660}1 June 31 July',r'monthly stipend, the award also covers the annual tuition fee',
  '','','','每年 1 月和 8 月入学。常规申请期为 6 月至 7 月、10 月至次年 1 月，部分学院提前截止。','https://gradadmissions.ntu.edu.sg/apply'),
 ('University of Hong Kong','香港大学','Hong Kong','香港博士研究生奖学金计划 · 香港大学 2027/28','https://gradsch.hku.hk/prospective_students/fees_scholarships_and_financial_support/hong_kong_phd_fellowship_scheme','https://gradsch.hku.hk/prospective_students/fees_scholarships_and_financial_support/hong_kong_phd_fellowship_scheme',
  r'Application period for HKPFS normally starts on September 1 and ends in early December every year.{0,215}December 1, 2026 at 12:00 noon .{0,20}Hong Kong Time',r'Postgraduate Scholarship of HK\$28,700 per month.{0,620}Waiver of composition fees for the whole normative study period',
  '','2026-12-01','2026-12-01T12:00:00+08:00','通常每年 9 月 1 日至 12 月初。研资局初步申请已截止，校方另有递交要求。',''),
]
EXTRA_HOSTS.update(host(u) for c in CALLS for u in c[4:6])
def check_call(c,prior):
 s,cn,country,title,url,funding,dates,pay,start,end,exact,cycle,apply=c
 d,official,at=read_page(url,s);t=txt(d)
 fd,fu,fat=read_page(funding,s) if funding!=url else (d,official,at)
 dt=re.search(dates,t,re.I);ft=re.search(pay,txt(fd),re.I)
 if not dt or not ft:raise ValueError('当期日期或资助条款有变')
 proof=dt[0]
 if s=='Pan African University' and 'Admission Requirements for Phd Programmes' not in t:raise ValueError('未确认博士招生')
 if s=='Stipendium Hungaricum':
  current=txt(read_page('https://stipendiumhungaricum.hu/',s)[0])
  if 'Applications are now open for the 2027/28' not in current or 'DOCTORAL' not in t:raise ValueError('当期开放状态待查')
 if s=='KAUST' and not re.search(r'Fall 2027 entry are now open',t,re.I):raise ValueError('本轮未确认开放')
 if s=='MIT Department of Economics' and 'September 15-December 15' not in t:raise ValueError('起始日期有变')
 if cycle:
  annual={'Romanian Government Scholarships':r'Each year, the Romanian Government.{0,80}scholarships','Stanford Graduate School of Business':r'Each year, we welcome.{0,100}PhD program','Institute of Science and Technology Austria (ISTA)':r'ISTA processes applications to its PhD program once a year'}.get(s)
  if annual:
   match=re.search(annual,t,re.I)
   if not match:cycle=''
   else: proof=match[0]+' … '+proof
 if not end and not cycle:raise ValueError('没有明确申请期')
 old=prior or {}
 x=dict(at=min(at,fat),official=official,fundingUrl=fu,proof=proof,pay=ft[0],cycle=cycle,apply=apply or url,method=old.get('check',{}).get('method') or '按招生单位官网的申请要求提交，另查院系截止时间。',degree='资助计划' if old.get('program') or not end else '博士项目',state='时间已核对' if end else '年度安排已核对',confirmed=True,exact=exact,opens=start,zone=exact,fields=old.get('check',{}).get('fields',[]),institution=old.get('check',{}).get('institution') or {'url':funding,'checked':True})
 if s=='Adelaide University':
  x.update(restriction='面向中国申请人，须另获 CSC 资助',method='先申请学校录取和提名，获提名后再按国家留学基金委要求申请。校方日期不代表 CSC 截止日期。')
 if s=='Pan African University':x['restriction']='须符合非洲国家或非洲侨民申请条件'
 if s in ('Victoria University of Wellington','University of Waikato'):x['restriction']='按本地学费标准资助'
 if s=='Institute of Science and Technology Austria (ISTA)':x['degree']='博士项目'
 return dict(id=old.get('id') or key(url)[:16],first=old.get('first') or at,source=cn,school=s,cn=cn,title=title,desc=old.get('desc') or title,city=old.get('city',''),country=country,url=official,program=s!='Institute of Science and Technology Austria (ISTA)',kind='full',check=x,annual=False,rolling=False,deadline=end,evidence=ft[0])
