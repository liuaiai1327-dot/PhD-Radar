"""Join raw candidates before the separate official verification pass."""
import json,re
from datetime import datetime,timezone,timedelta
from sources import ROOT,saved
from official import read

ADMISSIONS={
'MEXT':('#002','按公告的使领馆或大学推荐渠道递交，截止日由当地使领馆或推荐校确定。'),
'KAIST':('https://admission.kaist.ac.kr/intl-graduate/Admission/Apply','通过国际研究生招生系统报名，并按奖学金说明选择相应资助。'),
'Stipendium Hungaricum':('https://stipendiumhungaricum.hu/apply','按所属国家或地区的合作方要求报名，并在奖学金平台提交材料。'),
'Romanian Government Scholarships':('https://scholarships.studyinromania.gov.ro/scholarship-auth','登录政府奖学金系统，按博士项目要求上传文件。'),
'Princeton University':('https://gradschool.princeton.edu/admission-onboarding/apply','通过研究生院申请具体博士项目，截止时间由院系规定。'),
'Cornell University':('https://gradschool.cornell.edu/admissions/application-steps/apply-now/','通过研究生院递交项目申请，向招生院系确认助教、助研和奖学金安排。'),
'University of British Columbia':('https://www.grad.ubc.ca/prospective-students/application-admission','按研究生院指南向具体专业申请，录取时核对资助组成。'),
'KAUST':('https://admissions.kaust.edu.sa/how-to-apply','按官方指南在招生系统选择专业和入学季并递交博士申请。'),
'Pan African University':('https://pau-au.africa/admissions/how-to-apply','查看当期招生通知，按指定校区和项目提交申请。'),
'Khalifa University':('https://www.ku.ac.ae/apply','通过大学招生系统申请，向学院确认奖学金等级与资助范围。'),
'Nanyang Technological University':('https://gradadmissions.ntu.edu.sg/apply','随研究生入学申请勾选奖学金意向，按所选学院截止日提交。'),
'University of Melbourne':('https://study.unimelb.edu.au/how-to-apply/graduate-research','对照奖学金页面的申请要求，按所选博士项目截止时间提交研究生入学申请。'),
'Research Grants Council':('https://cerg1.ugc.edu.hk/hkpfs/apply.html','先在研资局系统提交初步申请，再按院校要求使用申请编号完成博士申请。'),
'Türkiye Scholarships':('https://tbbs.turkiyeburslari.gov.tr/','按政府奖学金网站公布的本轮申请流程注册并提交。')}
def read_file(name):
    p=ROOT/'data'/(name+'.json')
    return json.loads(p.read_text()) if p.exists() else {}
def assemble():
    data=saved();guides=read_file('guides');checks=read_file('checks');sites=read_file('institutions');official=read()
    now=datetime.now(timezone.utc)
    results=[]
    for r in data['results']:
        x=checks.get(r['id'],{}).copy()
        x.pop('_signature',None)
        if r.get('program'):
            url,method=ADMISSIONS.get(r['school'],('','查看当期资助简章，在所选院系或校方系统完成申请。'))
            x.update(at=data['sources'][r['source']]['time'],apply=(r['url']+url if url.startswith('#') else url),method=method,degree='资助计划')
        guide=guides.get(r['id'],{})
        if guide.get('sourceUrl')==r['url'] and x.get('at') and not r.get('stale'):
            x.update(guide)
        link=official.get(r['id'],{})
        if link and link.get('via')==x.get('apply') and now.timestamp()-link['timestamp']<172800:
            x.update(form=link['form'],verified=link['at'])
        if x.get('at') and now-datetime.fromisoformat(x['at'])>timedelta(hours=36):
            x['issue']='详情核查已超 36 小时，请复核'
        if r.get('stale'):x['issue']='来源本轮未更新，请复核'
        if x.get('issue') and x.get('issue','').startswith('发现多个'):
            r['deadline']=''
        else:r['deadline']=x.get('deadline') or r['deadline']
        if x.get('posted'):r['published']=x['posted']
        r['annual']=bool(x.get('annual') and not r['deadline'] and not x.get('issue'))
        r['rolling']=bool(x.get('rolling') and not x.get('issue'))
        x['state']='资助政策' if r.get('program') else '需复核' if x.get('issue') else '时间已核对' if x.get('confirmed') and r.get('published') else '信息不全'
        if x.get('flag') or '往年入学' in x.get('issue','') or '可能已停止受理' in x.get('issue',''):r['kind']='check'
        if not x.get('flag') and not x.get('issue') and x.get('pay') and r['kind']=='check' and not re.search('scholarship|net salary of an AAP|similar to|equivalent to the',r['title']+' '+x['pay'],re.I) and re.search(r'employment contract|will be employed|employment as|gross (?:monthly |annual )?salary|starting salary|employee benefits and monthly salary|doctoral student employment',x['pay'],re.I):
            r['kind']='job'
        x['institution']=sites.get(r['school'])
        r['check']=x
        results.append(r)
    data['results']=results
    return data
