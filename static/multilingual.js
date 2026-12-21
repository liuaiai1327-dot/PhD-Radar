// Cross-language subject aliases are search hints only. Never use these to infer eligibility.
const subjectAliases=[
 ['人工智能','人工智能','artificial intelligence','artificiell intelligens','künstliche intelligenz','intelligence artificielle','inteligencia artificial','inteligência artificial','人工知能','인공지능','kunstmatige intelligentie'],
 ['人工智能','机器学习','machine learning','maskininlärning','maschinelles lernen','apprentissage automatique','aprendizaje automático','機械学習','머신러닝'],
 ['人工智能','机器人学','robotics','robotik','robotica','robotique','robótica','ロボット','机器人'],
 ['计算机科学','计算机科学','computer science','informatik','informatique','datavetenskap','informatica','informática','計算機科学','컴퓨터과학'],
 ['计算机科学','数据科学','data science','datavetenskap och analys','datenwissenschaft','science des données','ciencia de datos','データサイエンス'],
 ['数学与统计','数学','mathematics','matematik','matemática','mathematik','mathématiques','数学','수학'],
 ['数学与统计','统计学','statistics','statistik','statistiques','estadística','統計学'],
 ['物理学','理论物理','theoretical physics','teoretisk fysik','theoretische physik','physique théorique','理論物理'],
 ['物理学','物理学','physics','fysik','physik','physique','física','物理学'],
 ['物理学','量子物理','quantum physics','kvantfysik','quantenphysik','physique quantique','量子物理学'],
 ['物理学','天文学','astronomy','astronomi','astronomie'],
 ['工程与技术','电气工程','electrical engineering','elektroteknik','elektrotechnik','génie électrique'],
 ['工程与技术','机械工程','mechanical engineering','maskinteknik','maschinenbau','génie mécanique'],
 ['工程与技术','电池技术','batteries','batterier','batterietechnik'],
 ['工程与技术','传感器','sensors','sensorer'],
 ['化学与材料','化学','chemistry','kemi','chemie','chimie','química','化学'],
 ['化学与材料','材料科学','materials science','materialvetenskap','materialwissenschaft','science des matériaux'],
 ['生命科学','生物学','biology','biologi','biologie','biología'],
 ['生命科学','生物技术','biotechnology','bioteknik','biotechnologie'],
 ['生命科学','生物物理学','biophysics','biofysik','biophysik'],
 ['医学与健康','免疫学','immunology','immunologi','immunologie'],
 ['生命科学','生理学','physiology','fysiologi','physiologie'],
 ['环境与地球科学','生态学','ecology','ekologi','ökologie','écologie'],
 ['生命科学','神经科学','neuroscience','neurovetenskap','neurowissenschaften'],
 ['医学与健康','医学','medicine','medicin','medizin','médecine','medicina','医学'],
 ['医学与健康','公共卫生','public health','folkhälsovetenskap','santé publique'],
 ['医学与健康','儿科学','pediatrics','pediatrik','pédiatrie'],
 ['环境与地球科学','环境科学','environmental science','miljövetenskap','umweltwissenschaften','sciences environnementales'],
 ['环境与地球科学','气候变化','climate change','klimatförändring','klimawandel','changement climatique','cambio climático','気候変動'],
 ['经济与管理','经济学','economics','nationalekonomi','volkswirtschaftslehre','économie','economía'],
 ['经济与管理','工商管理','business administration','företagsekonomi','betriebswirtschaftslehre'],
 ['人文社科','历史学','history','historia','geschichte','histoire'],
 ['人文社科','政治学','political science','statsvetenskap','politikwissenschaft','science politique'],
 ['人文社科','社会学','sociology','sociologi','soziologie','sociologie'],
 ['人文社科','教育学','education sciences','utbildningsvetenskap','pedagogik','pädagogik'],
 ['人文社科','心理学','psychology','psykologi','psychologie','psicología'],
 ['人文社科','考古学','archaeology','arkeologi','archäologie','archéologie'],
 ['人文社科','民族学','ethnology','etnologi','ethnologie'],
 ['人文社科','语言学','linguistics','lingvistik','sprachwissenschaft','linguistique'],
 ['人文社科','法学','law','juridik','rechtswissenschaft','droit']
]
function localSubjects(title){
 const phrase=title.toLowerCase()
 return subjectAliases.filter(([,cn,...words])=>[cn,...words].some(w=>phrase.includes(w)&&(!/^[a-z ]+$/.test(w)||new RegExp('\\b'+w+'\\b').test(phrase))))
}
function searchable(r){
 const terms=[r.title,r.univ,r.school,r.country,r.place,r.cityName,r.city,r.desc,r.evidence,...r.areas,r.timing,r.channel,...(r.topics||[]),...(r.check?.fields||[]),r.check?.unit,r.degree,r.source,kinds[r.kind],
 '博士 博士生 phd ph.d doctoral doktorand doktoranden doktorander doctorat doctorant doctorado doutorado promovendus dottorato stipendiat väitöskirjatutkija 博士課程 박사과정 doktorant doktora دكتوراه аспирантура',
 r.kind==='full'?'全额资助 全额奖学金 fully funded scholarship stipendium bourse beca bolsa 奨学金 장학금':'doctoral position doctoral researcher salaried emploi vacature 求人']
 for(const row of subjectAliases)if(r.topics?.includes(row[1])||r.areas.includes(row[1]))terms.push(...row.slice(1))
 for(const row of localSubjects(r.title))terms.push(...row.slice(1))
 return terms.join(' ').toLowerCase()
}
function discoveryPanel(){
 const d=data.discovery
 if(!d?.queries)return ''
 const queries=d.queries,ok=queries.filter(q=>!q.error),gov=d.employment
 const feeds=Object.entries(data.sources).filter(([,v])=>v.auto&&v.ror)
 return `<section class="report discovery"><h2>${icon('Globe2',21)} 多语言检索与官网发现</h2>
 <div class="metrics">${[[ok.length+'/'+queries.length,'检索语言成功'],[d.visited,'本轮探查入口'],[d.feeds,'持续跟踪来源'],[d.added,'本轮新增来源']].map(([n,t])=>`<div><strong>${n}</strong><span>${t}</span></div>`).join('')}</div>
 <p>本轮从动态来源获得 ${d.leads} 条线索。已通过 ROR 研究机构名录匹配 ${d.schools} 所高校，分批查找官网招聘页。核实归属并发现博士线索后，系统会保存入口并在后续扫描中复查。</p>
 <details><summary>查看各语言关键词与检索结果</summary><p>通过 Bing 检索公开网页，网页命中数包含无关结果。高校匹配数仅统计标题涉及博士且能关联已核实域名的结果。检索页缓存最长 6 小时。</p>
 ${queries.map(q=>`<div><span><b>${esc(q.language)}</b>　<a target="_blank" rel="noopener noreferrer" href="${esc(q.url)}">${esc(q.query)}</a></span><small>${q.error?esc(q.error):q.results+' 条网页 · '+q.matched+' 条高校匹配'}</small></div>`).join('')}
 <div><span><a href="${esc(gov.url)}" target="_blank" rel="noopener noreferrer">瑞典公共就业服务局 · ${esc(gov.query)}</a></span><small>${gov.pages} 页 · ${gov.employers} 个候选招聘站 ${esc(gov.error)}</small></div></details>
 <details><summary>查看自动补充的招聘入口与机构依据</summary>
 ${feeds.map(([name,m])=>`<div><span><a href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${esc(name)}</a> ${m.added?' · 本轮新增':''}<br><small>${esc(m.origin)} · ${m.count} 条线索 · ${m.passed||0} 条入选</small></span><small><a href="${esc(m.home)}" target="_blank" rel="noopener noreferrer">学校官网</a>　<a href="${esc(m.ror)}" target="_blank" rel="noopener noreferrer">ROR 记录</a></small></div>`).join('')}</details>
 ${d.issues.length?'<p>'+esc(d.issues.join(' · '))+'</p>':''}</section>`
}

// Swedish recruitment notices often have no separate subject metadata.
const swedishFields={
 '人文社科':'诉讼法|procedural law|processrätt;法社会学|sociology of law|rättssociologi;法学|law|rättsvetenskap;传播学|communication studies|kommunikationsvetenskap;政治学|political science|statskunskap;音乐教育|music education|musikpedagogik;语言学|linguistics|språkbeskrivning|semitiska språk|nordiska språk;性别研究|gender studies|genusvetenskap;计算语言学|computational linguistics|datorlingvistik;英语研究|english studies|doktorand i engelska;犹太研究|jewish studies|judiskt tänkande;社会工作|social work|socialt arbete;印度学|indology|indologi;城市与区域规划|urban and regional planning|samhällsplanering',
 '经济与管理':'风险管理|risk management|riskhantering;循环经济|circular economy|circulär ekonomi|cirkulär ekonomi',
 '环境与地球科学':'可持续发展研究|sustainability science|hållbarhetsvetenskap;气候适应|climate adaptation|klimatanpassning',
 '工程与技术':'食品工程|food engineering|livsmedels- och formuleringsteknik;光伏技术|photovoltaic|solcellsteknik;核工程|nuclear engineering|kärnämneskontroll;固态电池|solid-state batteries|fastfasbatterier',
 '计算机科学':'计算科学|computational sciences|beräkningsvetenskap',
 '化学与材料':'光化学|photochemistry|fotoswitchar',
 '物理学':'纳米光子学|nanophotonics|nanofotonik;流体动力学|fluid dynamics|vätskedynamik',
 '生命科学':'生物化学|biochemistry|biokemi;生物组织研究|biological tissue|biologisk vävnad;分子生物学|molecular biology|molekylärbiologi;微生物学|microbiology|mikrobiologi;蛋白质组学|proteomics|proteomik;干细胞生物学|stem cell biology|stamcellsbiologi;脂肪组织生物学|adipose tissue biology|fettvävsbiologi;细胞外囊泡|extracellular vesicles|extracellulära vesiklar;神经科学|neuroscience|neurala kretsar',
 '数学与统计':'贝叶斯建模|bayesian modelling|bayesiansk modellering',
 '医学与健康':'运动心理学|sport psychology|idrottspsykologi;护理学|nursing|omvårdnad;儿童口腔医学|pediatric dentistry|pedodonti;医学影像|medical imaging|medicinsk bildbehandling;医学物理学|medical physics|medicinsk strålningsfysik;医学研究|medical science|medicinsk vetenskap;免疫学|immunology|t-cellsminne|t-cellssvar'
}
for(const [area,fields] of Object.entries(swedishFields))for(const entry of fields.split(';')){
 const [cn,en,...aliases]=entry.split('|')
 const topic=mapping[en]||Object.values(mapping).find(t=>t.cn===cn)||{area,cn,en}
 mapping[en]=topic
 subjectAliases.push([topic.area,topic.cn,en,...aliases])
}
