"""Additional public listings and scholarship pages. A directory is not verification."""
import re
from sources import programme
# Keep every host scoped to its exact operator. Cross-site links require separate verification.
PORTALS={
 'jobs.ac.uk':('https://www.jobs.ac.uk/search/phds',r'/job/'),
 'Science Careers':('https://jobs.sciencecareers.org/jobs/phd-studentship/',r'/job/'),
 'ScholarshipDB':('https://scholarshipdb.net/PhD-scholarships',r'/(?:scholarships|jobs|[^/]+-scholarships)/'),
 'ResearchGate Jobs':('https://www.researchgate.net/jobs/PhD',r'/job/'),
 'HigherEdJobs':('https://www.higheredjobs.com/search/advanced_action.cfm?Keyword=doctoral',r'/(?:faculty|admin|search)/details'),
 'University Positions':('https://universitypositions.eu/jobs',r'/job[s]?/'),
 'Jobbnorge':('https://www.jobbnorge.no/en/available-jobs',r'/en/available-jobs/job/'),
 'Job Bank Canada':('https://www.jobbank.gc.ca/jobsearch/jobsearch?searchstring=doctoral',r'/jobsearch/jobposting/'),
 'JREC-IN Portal':('https://jrecin.jst.go.jp/seek/SeekTop?ln=1',r'/seek/SeekJorDetail'),
 'DAAD PhDGermany':('https://www.daad.de/en/studying-in-germany/phd-studies-research/phd-germany/',r'.*/phd-germany/detail/'),
 'Doctoral Positions':('https://doctoralpositions.com/',r'/(?:job|position|phd|20\d\d)'),
 'Times Higher Education':('https://www.timeshighereducation.com/unijobs/listings/phds/',r'/unijobs/listing/'),
 'Academic Jobs Online':('https://academicjobsonline.org/ajo/jobs',r'/ajo/jobs/\d+'),
 'Australian University Jobs':('https://www.seek.com.au/phd-scholarship-jobs',r'/job/\d+'),
}
RESEARCH=[
 ('Helmholtz Association','Germany','https://www.helmholtz.de/en/career/jobs/'),
 ('Fraunhofer Society','Germany','https://jobs.fraunhofer.de/search/?q=Doktorand'),
 ('Leibniz Association','Germany','https://www.leibniz-gemeinschaft.de/en/careers/jobs'),
 ('CNRS','France','https://emploi.cnrs.fr/Offres/Doctorant/Default.aspx'),
 ('EMBL','Germany','https://www.embl.org/jobs/'),
 ('CERN','Switzerland','https://careers.cern/jobs/'),
 ('ISTA','Austria','https://ista.ac.at/en/jobs/'),
 ('RIKEN','Japan','https://www.riken.jp/en/careers/'),
 ('A*STAR','Singapore','https://careers.a-star.edu.sg/'),
 ('CSIRO','Australia','https://jobs.csiro.au/search/?q=PhD'),
 ('Institute for Basic Science','South Korea','https://www.ibs.re.kr/eng/'),
 ('Chinese Academy of Sciences','China','https://www.cas.cn/rc/'),
 ('University of Copenhagen','Denmark','https://employment.ku.dk/phd/'),
 ('Aarhus University','Denmark','https://phd.nat.au.dk/for-applicants/open-calls/'),
 ('University of Helsinki','Finland','https://jobs.helsinki.fi/search/?q=doctoral'),
 ('University of Oslo','Norway','https://www.uio.no/english/about/vacancies/'),
 ('University of Bergen','Norway','https://www.uib.no/en/about/vacancies'),
 ('Delft University of Technology','Netherlands','https://careers.tudelft.nl/search/?q=phd'),
 ('University of Amsterdam','Netherlands','https://vacatures.uva.nl/search/?q=phd'),
 ('EPFL','Switzerland','https://careers.epfl.ch/search/?q=phd'),
 ('Imperial College London','United Kingdom','https://www.imperial.ac.uk/study/fees-and-funding/postgraduate-doctoral/grants-scholarships/'),
 ('Technical University of Munich','Germany','https://portal.mytum.de/jobs/promotion'),
 ('University of Vienna','Austria','https://jobs.univie.ac.at/search/?q=doctoral'),
 ('University of Luxembourg','Luxembourg','https://www.uni.lu/en/jobs/'),
 ('The University of Sydney','Australia','https://www.sydney.edu.au/scholarships/research.html'),
 ('University of Auckland','New Zealand','https://www.auckland.ac.nz/en/study/scholarships-and-awards/find-a-scholarship.html'),
]
# A funding scheme is shown only as a lead until a current call is proven.
SCHEMES=[
 ('MSCA Doctoral Networks','European Commission','Europe','https://marie-sklodowska-curie-actions.ec.europa.eu/actions/doctoral-networks','doctoral networks'),
 ('UKRI 博士培养资助','UKRI','United Kingdom','https://www.ukri.org/what-we-do/developing-people-and-skills/find-studentships-and-doctoral-training/','studentship'),
 ('澳大利亚 RTP','Australian Department of Education','Australia','https://www.education.gov.au/research-block-grants/research-training-program','Research Training Program'),
 ('加拿大 CGRS D','NSERC','Canada','https://www.nserc-crsng.gc.ca/Students-Etudiants/PG-CS/CGSD-BESCD_eng.asp','doctoral'),
 ('韩国 GKS','National Institute for International Education','South Korea','https://www.studyinkorea.go.kr/en/plan/scholarship.do','Global Korea Scholarship'),
 ('新加坡 SINGA','A*STAR','Singapore','https://www.a-star.edu.sg/Scholarships/for-graduate-studies/singapore-international-graduate-award-singa','Singapore International Graduate Award'),
 ('瑞士政府卓越奖学金','Swiss Confederation','Switzerland','https://www.sbfi.admin.ch/sbfi/en/home/education/scholarships-and-grants/swiss-government-excellence-scholarships.html','excellence scholarships'),
 ('爱尔兰政府研究生奖学金','Research Ireland','Ireland','https://www.researchireland.ie/funding/government-of-ireland-postgraduate-scholarship/','Government of Ireland Postgraduate'),
 ('国家建设高水平大学公派研究生项目','China Scholarship Council','China','https://www.csc.edu.cn/chuguo','国家建设高水平大学公派研究生项目'),
 ('新西兰博士奖学金','University of Auckland','New Zealand','https://www.auckland.ac.nz/en/study/scholarships-and-awards/find-a-scholarship/university-of-auckland-doctoral-scholarships-43-all.html','Doctoral Scholarship'),
]
def extend(feeds,sources):
 for name,(url,pattern) in PORTALS.items():feeds[name]=(url,'','','',pattern)
 for school,country,url in RESEARCH:
  feeds[school+' · 招聘入口']=(url,school,country,'',r'/(?!$).+')
 for name,org,country,url,phrase in SCHEMES:
  args=(name,org,country,'',name+' · 博士资助政策',url,phrase,'资助范围与当期申请资格请查阅主管机构公告。','check')
  sources[name]=(url,programme,[(url,args)])

LANGUAGES={
 '捷克语':'doktorand stipendium univerzita','匈牙利语':'doktori ösztöndíj egyetem pályázat','罗马尼亚语':'burse doctorat universitate admitere',
 '希腊语':'υποψήφιοι διδάκτορες υποτροφία πανεπιστήμιο','印尼语':'beasiswa doktor universitas S3','马来语':'biasiswa PhD universiti',
 '泰语':'ทุนปริญญาเอก มหาวิทยาลัย','越南语':'học bổng tiến sĩ đại học','印地语':'पीएचडी छात्रवृत्ति विश्वविद्यालय',
 '希伯来语':'מלגות דוקטורט אוניברסיטה','波斯语':'بورسیه دکتری دانشگاه','乌克兰语':'аспірантура стипендія університет',
 '斯洛伐克语':'doktorandské štúdium štipendium univerzita','加泰罗尼亚语':'contracte predoctoral universitat beca',
 '爱沙尼亚语':'doktorant nooremteadur ülikool','冰岛语':'doktorsnemi háskóli styrkur'}

# Confirmed institutional homepages and common platform aliases. Not proof of a vacancy.
HOMES={
 "www.tudelft.nl": [
  "Delft University of Technology (TU Delft)",
  "Delft University of Technology"
 ],
 "www.helmholtz.de": [
  "Helmholtz Association of German Research Centres",
  "Helmholtz Association"
 ],
 "www.maastrichtuniversity.nl": [
  "Maastricht University"
 ],
 "www.umcg.nl": [
  "University Medical Center Groningen (UMCG)"
 ],
 "www.uu.nl": [
  "Universiteit Utrecht",
  "Utrecht University"
 ],
 "vu.nl": [
  "Vrije Universiteit Amsterdam"
 ],
 "www.univie.ac.at": [
  "University of Vienna"
 ],
 "www.uni-jena.de": [
  "Friedrich Schiller University Jena"
 ],
 "www.au.dk": [
  "Aarhus University",
  "Aarhus University (AU)"
 ],
 "www.dtu.dk": [
  "Technical University of Denmark (DTU)"
 ],
 "www.sdu.dk": [
  "University of Southern Denmark (SDU)"
 ],
 "www.list.lu": [
  "Luxembourg Institute of Science and Technology (LIST)"
 ],
 "www.manchester.ac.uk": [
  "The University of Manchester"
 ],
 "www.auckland.ac.nz": [
  "University of Auckland"
 ],
 "www.epfl.ch": [
  "EPFL"
 ],
 "www.fraunhofer.de": [
  "Fraunhofer Society"
 ],
 "www.leibniz-gemeinschaft.de": [
  "Leibniz Association"
 ],
 "www.amsterdamumc.org": [
  "Amsterdam UMC"
 ],
 "www.uva.nl": [
  "University of Amsterdam"
 ],
 "www.helsinki.fi": [
  "University of Helsinki"
 ],
 "www.ku.dk": [
  "University of Copenhagen"
 ]
}
