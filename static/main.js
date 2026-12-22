const $=s=>document.querySelector(s)
const esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const icon=(name,size=18)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`
const btn=(a,label,svg,cls='',text='',extra='')=>`<button type="button" data-a="${a}" class="${cls}" title="${esc(label)}" aria-label="${esc(label)}" ${extra}>${svg?icon(svg):''}${text}</button>`
const read=(key,def)=>JSON.parse(localStorage.getItem('radar-'+key)||'null')??def
const save=(key,value)=>localStorage.setItem('radar-'+key,JSON.stringify(value))
const kinds={full:'全奖博士',job:'岗位制博士',check:'资助待核实'}
// Keep stored stage keys stable for existing applications.
const stageLabel=value=>value==='已提交'?'已申请':value
const stages=['准备申请','已提交','面试中','已录取','已结束']
const stageOptions=stages.map(value=>[value,stageLabel(value)])
const nav={home:['Compass','机会探索'],saved:['Heart','项目收藏'],track:['FolderKanban','申请追踪'],sources:['Database','数据源']}
const names=new Intl.DisplayNames(['zh-CN'],{type:'region'})
const codes={Turkey:'tr',USA:'us','United States':'us','United Kingdom':'gb','Hong Kong':'hk','South Korea':'kr','Czech Republic':'cz','Taiwan':'tw','Türkiye':'tr','The Netherlands':'nl'}
const loc=x=>x.country==='Africa'?'非洲多国':codes[x.country]?names.of(codes[x.country].toUpperCase()).replace('中国香港特别行政区','中国香港'):x.country
const fields={
 '人工智能':/\bai\b|machine learning|deep learning|neural network|artificial intelligence|computer vision|reinforcement learning|language model|natural language|robotic/i,
 '计算机科学':/comput(er|ing)|software|cyber|digital|data (science|management|stream)|algorithm|informatics|security|programming|blockchain|distributed system/i,
 '物理学':/quantum|photon|physics|laser|\bastro|optics|particle|magnet|cosmolog|hydrodynamics|optical|fluid mechanics/i,
 '生命科学':/biolog|biotech|genomi|neuro|microbi|biodiversity|life science|ecolog|plant|protein|genetic|immun|bacter|bioinform|evolution|cellular/i,
 '医学与健康':/medic|cancer|health|patient|clinic|therap|disease|cardia|biomed|vaccine|tumou?r|oncolog|diagnos|pharma|surgery|brain|metabol|dementia/i,
 '环境与地球科学':/climate|earth|geolog|geophys|environment|hydrolo|sustainab|ocean|atmospher|seism|carbon|agricult|forest|water|pollution/i,
 '化学与材料':/chemi|material|nano|polymer|cataly|molecul|synthe|electroch|organic|alloy/i,
 '数学与统计':/statistic|math|algebra|probability|bayes|geometry|stochastic|equation|optimization/i,
 '经济与管理':/econom|financ|audit|accounting|business|management|entrepreneur|marketing|organisational|innovation|strateg(y|ic)/i,
 '人文社科':/social|politic|societ|law|educat|communication|anthropolog|history|historic|\bart\b|literature|\bcultur|philosoph|policy|music|psycholog|linguist|language|migration|architect|humanities|heritage/i,
 '工程与技术':/engineer|techno|mechanic|sensor|power|electric|batter|design|energ|manufactur|circuit|network|control|autonomous|transport|construction|turbine|systems|fluid|infrastructure|semiconductor/i}
const priority='e14bc 30686 bf3f6 7cbb4 0eeee 3ba61 50379 77242 31005 8e84d 7d45b 580c1 1e462 401ea 4ca7a 5cdec 767fa 44185 90b62 e1e7b 34ed1 c9398 da5ed'.split(' ')
const schools={'Lund University':'隆德大学','Uppsala University':'乌普萨拉大学','Umeå University':'于默奥大学','Mid Sweden University':'瑞典中部大学','University of Gävle':'耶夫勒大学','ETH Zürich':'苏黎世联邦理工学院','University of Twente':'特温特大学','KTH Royal Institute of Technology':'瑞典皇家理工学院','Max Planck Institute for Plant Breeding Research':'马克斯·普朗克植物育种研究所','HEC Paris':'巴黎高等商学院','NHH Norwegian School of Economics':'挪威经济学院','KU Leuven':'鲁汶大学（KU Leuven）','Université Grenoble Alpes':'格勒诺布尔阿尔卑斯大学','Bocconi University':'博科尼大学','University of Antwerp':'安特卫普大学','Chalmers University of Technology':'查尔姆斯理工大学','Leiden University':'莱顿大学','University of Luxembourg':'卢森堡大学','Eindhoven University of Technology':'埃因霍温理工大学','Karolinska Institutet':'卡罗琳斯卡医学院','University College London':'伦敦大学学院','Ghent University':'根特大学','Nanyang Technological University':'南洋理工大学','King Abdullah University of Science and Technology (KAUST)':'阿卜杜拉国王科技大学','University of Basel':'巴塞尔大学','Australian National University':'澳大利亚国立大学','Hong Kong Baptist University':'香港浸会大学','Peking University':'北京大学','Tampere University':'坦佩雷大学','Radboud University':'拉德堡大学','Institute of Science and Technology Austria (ISTA)':'奥地利科学技术研究院','Erasmus University Rotterdam (EUR)':'鹿特丹伊拉斯姆斯大学'}
const cities={Lund:'隆德',Uppsala:'乌普萨拉','Umeå':'于默奥','Gävle':'耶夫勒',Zurich:'苏黎世','Zürich':'苏黎世',Enschede:'恩斯赫德',Stockholm:'斯德哥尔摩',Cologne:'科隆',Versailles:'凡尔赛',Bergen:'卑尔根',Leuven:'鲁汶',Grenoble:'格勒诺布尔',Milan:'米兰',Antwerp:'安特卫普',Gothenburg:'哥德堡',Leiden:'莱顿',Rotterdam:'鹿特丹',Berlin:'柏林',Singapore:'新加坡',Munich:'慕尼黑',Eindhoven:'埃因霍温',Amsterdam:'阿姆斯特丹',Vancouver:'温哥华',Melbourne:'墨尔本',Princeton:'普林斯顿',Luxembourg:'卢森堡',Lyon:'里昂',Ghent:'根特',Tampere:'坦佩雷',Basel:'巴塞尔'}
const drawer=$('#drawer')
let automatic=false, data,all=[],filtered=[],page='home',n=1,mode=read('view','grid'),saved=read('saved',{}),track=read('track',{}),filters={},sort='综合排序',countries,scanning=false,pollTimer,toastTimer
function toast(t){$('#toast').textContent=t;$('#toast').className='visible';clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').className='',3300)}
const stamp=s=>s?new Date(s).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}):'暂无'
const days=r=>r.deadline?Math.round((Date.parse(r.deadline)-Date.parse(new Date().toISOString().slice(0,10)))/86400000):Infinity
const due=r=>r.window==='open'&&days(r)>=0&&days(r)<=7
function prepare(r){
 let areas=Object.entries(fields).filter(([,re])=>re.test(r.title)).map(([k])=>k)
 if(!areas.length&&!r.program)areas=Object.entries(fields).filter(([,re])=>re.test(r.desc)).map(([k])=>k)
 r.areas=areas.length?areas:[r.program?'以具体项目为准':'学科待确认']
 if(r.check?.unit){
  const unit=r.check.unit.replace(/ Aan de School of .*| and access to clinical cohorts$/,'').replace('andEngineering','and Engineering')
  r.check.unit=/^(?:centre of Europe|centre of Finland|Institute of Technology(?: Doktorand.*)?$|Institute of Leiden University|Department of Electromechanical$)/i.test(unit)?'':unit
 }
 r.univ=schools[r.school]||r.cn||r.school
 r.place=loc(r)
 r.cityName=/^Several locations/.test(r.city)?'多个地点':r.city==='Hong Kong'?'':cities[r.city]||r.city
 const years=(r.desc+' '+r.title).match(/\b([3-6](?:\.5|[–-][45])?)[ -]yrs?\b|\b([3-6](?:\.5|[–-][45])?)[ -]years?\b/i)
 r.length=years?(years[1]||years[2])+' 年':''
 r.rank=priority.indexOf(r.id.slice(0,5))
 return categorize(r)
}
function options(list,value){
 return list.map(item=>{let [v,t]=Array.isArray(item)?item:[item,item];return `<option value="${esc(v)}" ${value===v?'selected':''}>${esc(t)}</option>`}).join('')
}
function select(key,label,symbol,choices,value=filters[key],className=''){
 let list=[['',label],...choices]
 return `<label class="select ${className} ${value?'chosen':''}">${icon(symbol,17)}<span>${esc(list.find(x=>Array.isArray(x)&&x[0]===value)?.[1]||value||label)}</span>${icon('ChevronDown',15)}<select aria-label="${label}" id="${key}" data-filter="${key}">${options(list,value)}</select></label>`
}
function header(){
 $('nav').innerHTML=Object.entries(nav).map(([k,[ic,name]])=>`<a class="${page===k?'active':''}" href="#${k}">${icon(ic,18)}${name}</a>`).join('')
 $('.actions').innerHTML=btn('alerts','截止提醒','Bell','bell '+(all.some(due)?'dot':''))+'<i></i>'+btn('profile','工作台设置','','profile','<img src="./static/avatar.svg" alt="">'+icon('ChevronDown',15))
}
function scanButton(){
 if(staticSite)return btn('scan','重新读取最新发布的清单','RefreshCw','primary scan','刷新清单')
 return btn('scan','从本机访问公开数据源并逐条核查',scanning?'RefreshCw':'Radar','primary scan',scanning?'扫描中…':'本机扫描',scanning?'disabled':'')
}
function overview(){
 if(staticSite){
  const outdated=Date.now()-Date.parse(data.time)>=86400000
  $('#freshness').textContent=(outdated?'清单已超过 24 小时，未复核的开放项目已转为待核查。':'')+(data.hidden?'有 '+data.hidden+' 条项目待复核。':'')
 }
 if(page==='saved'){$('#overview').innerHTML=collectionHeading();return}
 const failed=Object.values(data.sources).filter(s=>s.error).length
 const stats=[['List','全部机会',all.length],['BadgeCheck','官网已核实',all.filter(r=>r.level==='verified').length],['Info','待核查',all.filter(r=>r.level!=='verified').length],['BriefcaseBusiness','岗位制博士',all.filter(x=>x.kind==='job').length],['Award','全奖博士',all.filter(x=>x.kind==='full').length]]
 $('#overview').innerHTML=page==='home'?`<section class="hero"><div class="world"></div><div class="htext"><div class="title"><h1>全球博士机会雷达</h1>${scanButton()}</div><div class="status ${failed?'warn':''}"><b></b><span id="progress">${scanning?'正在扫描公开来源…':(staticSite?'清单版 · ':'本机版 · ')+stamp(data.time)}</span><i></i><a href="#sources">${failed?Object.keys(data.sources).length+' 个来源 · '+failed+' 个受限':'已接入 '+Object.keys(data.sources).length+' 个数据源'} ${icon('ChevronRight',14)}</a></div>
 <div class="stats">${stats.map(([ic,t,v])=>`<div><span>${icon(ic,17)}${t}</span><strong>${v.toLocaleString()}</strong></div>`).join('')}</div></div></section>`:
 `<section class="heading"><div><h1>${nav[page][1]}</h1><p>${{track:'记录申请阶段和准备事项，查看各项目的截止时间。',sources:staticSite?'公开版由维护者统一更新。刷新清单可读取最新发布的数据。':'<span id="progress">从本机读取公开网站。扫描时保持启动窗口运行，完成后自动载入本轮结果。</span>'}[page]}</p></div>${page==='sources'?scanButton():''}</section>`
}
function pool(){
 if(page==='home')return all
 if(page==='sources')return []
 return Object.values(page==='saved'?saved:track).reverse().map(x=>all.find(r=>r.id===x.r.id)||prepare({...x.r,window:'review',archived:true,recurring:false}))
}
function filterBar(){
 const records=pool(),unique=a=>Array.from(new Set(a)).sort((a,b)=>a.localeCompare(b,'zh-CN'))
 $('#filters').innerHTML=page==='sources'||!records.length?'':`
 <section class="filters"><label class="search">${icon('Search',20)}<input type="search" id="q" value="${esc(filters.q)}" placeholder="多语言搜索方向或院校…" aria-label="搜索机会"><kbd>/</kbd></label>
 <div class="hierarchy"></div>
 ${select('place','国家/地区','Globe2',unique(records.map(loc)))}
 ${select('kind','资助类型','BriefcaseBusiness',[['funded','全奖或岗位制'],...Object.entries(kinds)])}
 ${btn('more','更多筛选','SlidersHorizontal','more '+(filters.source||filters.type||filters.scope||filters.strict?'on':''),'<span>更多筛选</span>')}</section>
 <div class="directions"></div>
 <div class="fine">
 ${select('time','申请时间','CalendarDays',['7 天内截止','30 天内截止','90 天内截止','固定截止日','全年可申请','滚动审核','滚动审核，有截止日','招满即止','按项目批次','时间待核实'])}
 ${select('degree','项目类型','GraduationCap',unique(records.map(r=>r.degree).filter(Boolean)))}
 ${select('published','发布时间','Clock3',['近 7 天','近 30 天','近 90 天','未注明'])}
 ${select('verified','时间核查','BadgeCheck',['时间已核对','年度安排已核对'])}
 ${select('channel','申请方式','Send',['在线申请表','在线申请入口','邮件申请','申请指南或入口','申请指南或预联系','申请方式待核实'])}
 </div>`
}
let expandedArea=''
function disciplineControl(key,step,label,choices,disabled=false){
 const value=filters[key]||''
 const opts=choices.map(([name,count])=>[name,name+'（'+count+'）'])
 return `<label class="select step ${value?'chosen':''}" title="${esc(value||label)}">
 <b>${step}</b><span>${esc(value||label)}</span>${icon('ChevronDown',15)}
 <select aria-label="${key==='area'?'大学科':'研究方向'}" id="${key}" data-filter="${key}" ${disabled?'disabled':''}>
 ${options([['',key==='area'?'全部学科':'全部研究方向'],...opts],value)}</select></label>`
}
function disciplineBar(records,matches){
 const host=$('.hierarchy')
 if(!host)return
 const areaCounts=new Map(),topicCounts=new Map(),area=filters.area,topic=filters.topic
 for(const r of records)for(const a of r.areas)areaCounts.set(a,0)
 for(const r of matches){
  for(const a of r.areas)areaCounts.set(a,areaCounts.get(a)+1)
  for(const t of r.byArea.get(area)||[])topicCounts.set(t,(topicCounts.get(t)||0)+1)
 }
 if(area&&!areaCounts.has(area))areaCounts.set(area,0)
 if(topic&&!topicCounts.has(topic))topicCounts.set(topic,0)
 const topics=[...topicCounts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0],'zh-CN'))
 const areas=[...Object.keys(taxonomy),...areaCounts.keys()]
 const groups=[...new Set(areas)].filter(a=>areaCounts.has(a)).map(a=>[a,areaCounts.get(a)])
 const placeholder=!area?'研究方向':!topics.length?'暂无细分方向':'全部方向'
 host.innerHTML=disciplineControl('area',1,'大学科',groups)+icon('ChevronRight',15)+disciplineControl('topic',2,placeholder,topics,!area||!topics.length)
 const strip=$('.directions')
 if(!area||!topics.length){strip.innerHTML='';return}
 const expanded=expandedArea===area
 const visible=topics.filter(([t],i)=>expanded||i<5||topic===t)
 strip.innerHTML=`<span>${icon('FlaskConical',15)}细分方向</span>`+
 [['',areaCounts.get(area)],...visible].map(([t,count])=>`<button data-a="subject" data-area="${esc(area)}" data-topic="${esc(t)}" aria-pressed="${(topic||'')===t}">${esc(t||'全部')}<small>${count}</small></button>`).join('')+
 (topics.length>5?`<button class="expand" data-a="expandTopics" aria-expanded="${expanded}">${expanded?'收起':'展开全部 '+topics.length+' 个方向'}${icon(expanded?'ChevronUp':'ChevronDown',14)}</button>`:'')
}
let section='all',level='any'
const levels={any:'全部状态',verified:'官网已核实',unverified:'全部待核查',matched:'官网已匹配',pending:'官网待匹配',conflict:'信息冲突',blocked:'访问受限'}
const bins={
 all:['List','全部机会','包括已核实项目、待核查线索和历史记录。年度轮招与滚动受理可同时属于其他时间分组。'],
 open:['CalendarDays','申请期内','官网已确认申请期。提交前请再次确认时间和名额。'],
 cycle:['RefreshCw','每年轮招','仅标注官方明确的年度安排，本轮截止不代表下一轮已经开放。'],
 rolling:['RefreshCw','全年与滚动','全年接收与滚动审核分别标注。滚动审核也可能有截止日期。'],
 future:['CalendarDays','尚未开放','以官网开放时间为准。'],
 review:['Info','时间待核实','包括截止日当天未确认截止时刻、时间冲突和需要复核的线索。'],
 expired:['History','已过期','原定申请期已过，保留官方入口供后续查阅。']
}
const inPeriod=(r,k)=>k==='all'||(k==='cycle'?r.recurring:k==='rolling'?(r.annual||r.rolling||r.untilFilled):r.window===k)
const inLevel=(r,k)=>k==='any'||(k==='unverified'?r.level!=='verified':r.level===k)
const inSection=r=>inPeriod(r,section)&&inLevel(r,level)
const statusText=r=>r.window==='cycle'?'按轮次公布':r.check?.issue?.startsWith('今日截止')?'今日截止 · 时刻待核实':bins[r.window]?.[1]||'时间待核实'
function badges(r){
 const timing=r.window==='open'?'live':r.window==='expired'?'closed':'waiting'
 return '<span class="'+timing+'">'+statusText(r)+'</span>'+(r.recurring?'<span class="yearly">每年轮招</span>':'')
}
function windowBar(rows){
 if(page!=='home'){$('#windows').innerHTML='';return}
 const times=rows.filter(r=>inLevel(r,level)),checks=rows.filter(r=>inPeriod(r,section))
 const tab=(attr,k,title,active,num)=>'<button type="button" data-a="'+attr+'" data-section="'+k+'" aria-pressed="'+(active===k)+'">'+title+'<b>'+num+'</b></button>'
 $('#windows').innerHTML='<div class="dual"><div class="periods" role="group" aria-label="申请时间">'+Object.entries(bins).map(([k,b])=>tab('window',k,b[1],section,times.filter(r=>inPeriod(r,k)).length)).join('')+'</div><div class="periods checks" role="group" aria-label="核查状态">'+Object.entries(levels).map(([k,t])=>tab('level',k,t,level,checks.filter(r=>inLevel(r,k)).length)).join('')+'</div></div>'+
 '<div class="period-note">'+icon('Info',14)+'<span>'+bins[section][2]+'</span><a href="#sources">'+icon('BadgeCheck',15)+'核查报告</a></div>'
}
function report(){
 const counts=new Map()
 for(const r of all)if(r.level!=='verified'){
  const why=r.check.issue||'待核查'
  counts.set(why,(counts.get(why)||0)+1)
 }
 const rows=[...counts].sort((a,b)=>b[1]-a[1])
 const s=data.summary||{},d=data.discovery||{}
 const items=rows.map(([why,n])=>'<button data-a="reason" data-why="'+esc(why)+'"><span>'+esc(why)+'</span><b>'+n+' ›</b></button>').join('')
 const pairs=(data.pairs||[]).map(r=>'<button data-a="detail" data-id="'+esc(r.target)+'"><span>'+esc(r.source)+' · '+esc(r.title)+'</span><b>查看主记录 ›</b></button>').join('')
 const total=all.length,verified=all.filter(r=>r.level==='verified').length
 return `<section class="report discovery"><h2>${icon('BadgeCheck',21)} 官网核查报告</h2>
 ${staticSite?'<p>清单版只读取已发布的数据。自行扫描需要本机扫描包。</p>':'<label class="auto-check"><input type="checkbox" id="automatic" '+(automatic?'checked':'')+'> 在本机运行期间，每 12 小时自动扫描</label>'}
 <p>本轮处理 ${data.checked||0} 条 · 重新核查 ${(data.checked||0)-(data.reused||0)} 条 · 复用 ${data.reused||0} 条。合并重复 ${data.duplicates||0} 条。${s.newRows!=null?'排除 '+s.excluded+' 条，本轮保留 '+s.newRows+' 条，另保留历史记录 '+s.history+' 条。':''}</p>
 <div class="metrics">${[[total,'当前清单'],[verified,'官网已核实'],[total-verified,'待核查'],[d.schools||0,'机构名录']].map(([n,t])=>'<div><strong>'+n+'</strong><span>'+t+'</span></div>').join('')}</div>
 <p>机构名录覆盖 ${d.countries||'多'} 个国家和地区，分批探查入口。已核实记录最多复用 24 小时，临近截止、信息变化和待核查线索优先复核。待核查线索不计入全奖和岗位制统计。</p>
 <details open><summary>按原因查看待核查线索</summary><div class="audit-list">${items||'暂无待核查线索'}</div></details>
 ${pairs?'<details><summary>查看本轮合并的重复记录</summary><div class="audit-list">'+pairs+'</div></details>':''}</section>`
}
function results(){
 const items=pool(),f=filters
 const matches=items.filter(r=>{
  if(f.reason&&r.check?.issue!==f.reason)return false
  if(page==='home'&&hideSaved&&saved[r.id])return false
  if(page==='saved'&&f.folder&&groupFor(r.id).id!==f.folder)return false
  const hay=r.searchText||searchable(r)
  const age=r.published?Math.floor((Date.now()-Date.parse(r.published))/86400000):Infinity
  if(f.q&&!f.q.trim().toLowerCase().split(/\s+/).every(w=>hay.includes(w)))return false
  if(f.place&&r.place!==f.place)return false
  if(f.kind&&(f.kind==='funded'?r.kind==='check':r.kind!==f.kind))return false
  if(f.time&&(parseInt(f.time)?r.window!=='open'||days(r)<0||days(r)>parseInt(f.time):f.time==='全年可申请'?!r.annual:f.time==='滚动审核'?!r.rolling:f.time==='滚动审核，有截止日'?!(r.rolling&&r.deadline):f.time==='招满即止'?!r.untilFilled:r.timing!==f.time))return false
  if(f.published&&(f.published==='未注明'?!!r.published:age<0||age>=parseInt(f.published.split(' ')[1])))return false
  if(f.verified&&r.check?.state!==f.verified||f.degree&&r.degree!==f.degree||f.channel&&r.channel!==f.channel)return false
  return (!f.strict||(!r.archived&&r.window==='open'&&r.published&&r.check?.state==='时间已核对'&&(r.check?.apply||r.check?.mail||r.check?.form)))&&(!f.source||r.source===f.source)&&(!f.type||(f.type==='资助政策'?r.program:!r.program))&&(!f.scope||r.world)&&(!f.stage||track[r.id]?.stage===f.stage)
 })
 disciplineBar(items,page==='home'?matches.filter(inSection):matches)
 filtered=matches.filter(r=>!f.area||r.byArea.has(f.area)&&(!f.topic||r.byArea.get(f.area).has(f.topic)))
 windowBar(filtered)
 if(page==='home')filtered=filtered.filter(inSection)
 let rank=r=>(r.window==='expired'?3000:r.window==='cycle'?1200:0)+(r.check?.issue?100:0)+(r.stale?500:0)+(r.kind==='check'?300:0)+(r.rank>=0?r.rank:r.program?40:60+(r.deadline?0:20))
 if(sort==='截止日期优先')filtered.sort((a,b)=>days(a)-days(b))
 else if(sort==='最新发布')filtered.sort((a,b)=>(b.published||'').localeCompare(a.published||''))
 else if(sort==='最新收录')filtered.sort((a,b)=>b.first.localeCompare(a.first))
 else if(page==='home'&&section==='expired')filtered.sort((a,b)=>(b.deadline||'').localeCompare(a.deadline||''))
 else if(page==='home')filtered.sort((a,b)=>rank(a)-rank(b))
 if(page==='sources')return sourcePage()
 let has=Object.values(filters).some(Boolean)||page==='home'&&(section!=='all'||level!=='any')
 $('#bar').innerHTML=page==='saved'?collectionToolbar():`<div class="bar"><h2>${page==='track'?'申请项目':'机会列表'} <small>${filtered.length}</small></h2>${has?btn('reset','清空筛选','RotateCcw','clear','<span>重置</span>'):''}<div class="tools">
 ${page==='home'?`<label class="hide-saved"><input type="checkbox" id="hideSaved" ${hideSaved?'checked':''}><span>隐藏已收藏</span></label>`:''}
 ${page==='track'?select('stage','全部阶段','ListFilter',stageOptions):''}
 ${select('sort','综合排序','ArrowDownWideNarrow',['最新发布','最新收录','截止日期优先'],sort==='综合排序'?'':sort,'sort')}
 ${btn('export','导出筛选结果 CSV','Download','export','<span>导出</span>')}
 <div class="switch">${btn('grid','卡片视图','LayoutGrid',mode==='grid'?'selected':'')}${btn('rows','列表视图','List',mode==='rows'?'selected':'')}</div></div></div>`
 if(page==='saved'&&collectionView==='board')return collectionBoard()
 $('#list').className=page==='saved'?'rows':mode
 let total=Math.ceil(filtered.length/12);n=Math.min(n,total||1)
 if(page==='home'&&!filtered.length&&!hideSaved)$('#list').innerHTML=`<div class="empty">${icon('CalendarDays',34)}<h3>当前筛选下没有「${bins[section][1]}」项目</h3><p>可切换清单，或重置筛选条件。</p>${btn('reset','重置筛选','','primary','重置筛选')}</div>`
 else if(page==='home'&&hideSaved&&!filtered.length)$('#list').innerHTML=`<div class="empty">${icon('EyeOff',36)}<h3>没有未收藏的匹配项目</h3>${btn('showSaved','显示已收藏项目','','primary','显示已收藏项目')}</div>`
 else if(!filtered.length)$('#list').innerHTML=`<div class="empty">${icon(has?'Search':nav[page][0],36)}<h3>${has?'没有符合条件的机会':page==='saved'?'还没有收藏的机会':page==='track'?'还没有追踪中的项目':'暂无数据'}</h3><p>${has?'请放宽筛选条件或尝试其他关键词。':page==='saved'?'点击首页项目卡片上的爱心即可收藏。':'在机会详情中将项目加入申请追踪。'}</p>${has?btn('reset','重置筛选','','primary','重置筛选'):'<a class="primary" href="#home">探索机会</a>'}</div>`
 else $('#list').innerHTML=filtered.slice(12*(n-1),12*n).map(card).join('')
 $('#pages').innerHTML=total<2?'':btn('prev','上一页','ChevronLeft','','',n===1?'disabled':'')+Array.from({length:total},(_,i)=>i+1).map(j=>j===1||j===total||Math.abs(j-n)<=1?btn('p'+j,'第 '+j+' 页','',n===j?'selected':'',j):Math.abs(j-n)===2?'…':'').join('')+btn('next','下一页','ChevronRight','','',n===total?'disabled':'')
}
function school(r){
 const code=codes[r.country]
 return `<div class="school"><div class="logo">${r.logo?`<img src="./static/${r.logo}" alt="">`:icon('Landmark',25)}</div><div><strong title="${esc(r.school)}">${esc(r.univ)}</strong><div class="loc">${code?`<img src="./static/flags/${code}.svg" alt="">`:icon('Globe2',15)}${esc(r.place)}${r.cityName&&r.cityName!==r.place?' · '+esc(r.cityName):''}</div></div></div>`
}
function tags(r){
 return `<div class="tags">${badges(r)}<span class="${r.kind}">${icon({full:'GraduationCap',job:'BriefcaseBusiness',check:'CircleHelp'}[r.kind],14)}${kinds[r.kind]}</span><span>${esc(r.topics?.find(x=>x.length<=8)||r.topics?.[0]||r.areas[0])}</span>${r.program?'<span>资助政策</span>':r.length?`<span>${r.length}</span>`:''}${r.archived||r.stale||r.check?.issue?'<span class="check">需复核</span>':r.check?.restriction?'<span class="check">资格限制</span>':''}</div>`
}
function cutoff(r){
 if(r.kind==='check')return r.deadline?'待核实 · '+r.deadline:'截止时间待核实'
 if(r.window==='expired')return r.deadline?r.deadline.replaceAll('-','.')+' 已截止':'官网已停止受理'
 if(r.window==='cycle')return '本轮时间见简章'
 if(r.window==='review')return r.deadline?'原截止日 '+r.deadline:'时间待复核'
 if(r.check?.issue?.startsWith('发现多个'))return '截止日有冲突'
 if(r.deadline)return r.deadline.replaceAll('-','.')+(days(r)<0?' 已截止':r.untilFilled?' 截止（招满即止）':r.rolling?' 截止（滚动审核）':' 截止')
 return r.annual?(r.untilFilled?'全年可申请 · 招满即止':'全年可申请'):r.untilFilled?'招满即止':r.rolling?'滚动审核 · 尽早申请':r.program?'按项目批次':'截止日待核实'
}
function dateLabel(r){
 return `<span class="deadline ${r.window==='expired'||days(r)<8||r.check?.issue?'urgent':r.annual||r.rolling||r.untilFilled?'green':''}">${icon('CalendarDays',15)}${esc(cutoff(r))}</span>`
}
function posting(r){
 return r.published?r.published.replaceAll('-','.')+' 发布':r.program?'资助计划':'发布日期未核实'
}
function subjectButton(area,topic=''){
 const name=topic||area
 const selected=filters.area===area&&(!topic||filters.topic===topic)
 return `<button type="button" class="${topic?'topic-link':'area-link'}${selected?' active':''}" data-a="subject" data-area="${esc(area)}" data-topic="${esc(topic)}" title="筛选${esc(area+(topic?' · '+topic:''))}">${esc(name)}</button>`
}
function homeTags(r){
 const c=r.check||{}
 const tags=[badges(r),`<span class="${r.kind}">${icon({full:'GraduationCap',job:'BriefcaseBusiness',check:'CircleHelp'}[r.kind],14)}${kinds[r.kind]}</span>`,
  `<span>${esc(r.degree)}</span>`,r.length&&`<span>${esc(r.length)}</span>`,
  r.kind!=='check'&&r.world&&!c.restriction&&'<span class="global">全球招生</span>',
  c.restriction&&`<span class="check">${esc(c.restriction==='European/UK Students Only'?'仅限欧洲或英国学生':c.restriction)}</span>`,
  c.flag&&'<span class="check">费用限制</span>',
  r.rolling&&'<span>滚动审核</span>',r.untilFilled&&'<span>招满即止</span>',
  track[r.id]&&`<span class="progress-tag">${esc(stageLabel(track[r.id].stage))}</span>`]
 const areas=[...r.areas].sort((a,b)=>Number(b===filters.area)-Number(a===filters.area))
 const lines=areas.map(a=>{
  const ts=[...r.byArea.get(a)]
  return `<div class="subject-line">${subjectButton(a)}${ts.length?icon('ChevronRight',13)+`<div>${ts.map(t=>subjectButton(a,t)).join('')}</div>`:''}</div>`
 }).join('')
 const state=r.kind==='check'?(levels[r.level]||'待核查'):c.official?'官网已核实':c.state==='信息不全'?'时间信息不全':c.state==='需复核'?'时间需复核':c.state||'时间未核查'
 return `<div class="facts">${c.unit?`<div class="unit" title="公告提及的院系或机构">${icon('Landmark',14)}${esc(c.unit)}</div>`:''}<div class="tags">${tags.filter(Boolean).join('')}</div>
 ${c.cycle?`<p class="cycle-note">${esc(c.cycle)}</p>`:''}<div class="subject-lines" aria-label="大学科与研究方向">${lines}</div></div>
 ${r.kind==='check'?'<div class="lead-note"><b>'+esc(state)+'</b> · '+esc(c.issue)+'<div>'+shortLinks(r)+'</div></div>':''}
 <div class="channels"><span>${icon(r.channel==='邮件申请'?'Mail':'Send',13)}${esc(r.channel)}</span>
 <span class="${c.issue?'urgent':c.official?'green':''}" title="${esc(c.issue||state)}">${icon(c.official?'BadgeCheck':c.issue?'CircleAlert':'Info',14)}${esc(state)}</span>
 <span class="origin">${esc(r.source)}</span></div>`
}
function card(r){
 return `<article class="${page==='home'?'opportunity':''}" ${page==='saved'&&collectionView==='board'?'draggable="true"':''} tabindex="0" data-id="${r.id}" aria-label="${esc(r.title)}"><div class="cardtop">${school(r)}${mark(r)}</div>
 <h3 title="${esc(r.title)}">${esc(r.title)}</h3>${page==='home'?homeTags(r):tags(r)}
 ${page==='track'?`<div class="trackline">${selectStage(r)}<span>${esc(track[r.id].note||'添加备注')}</span></div>`:''}
 <div class="bottom"><span class="posted">${icon('Clock3',14)}${esc(posting(r))}</span>${dateLabel(r)}</div></article>`
}
function selectStage(r){return `<select aria-label="申请阶段" data-stage="${r.id}">${options(stageOptions,track[r.id].stage)}</select>`}
function sourcePage(){
 $('#bar').innerHTML=report()+discoveryPanel()+`<div class="web"><h2>${icon('Globe2',21)} 手动拓展检索</h2><p>选择检索词语言和目标地区，可附加研究方向。只在点击时将检索词发送至 Google，结果在新标签页打开。</p>
 <div><select id="queryLang" aria-label="检索词语言">${options((data.discovery?.queries||[]).map(q=>[q.query,q.language]))}</select><select id="world"  aria-label="网页检索国家"><option value="">全球</option>${options(Object.keys(countries).map(k=>[k,names.of(k.toUpperCase())]).sort((a,b)=>a[1].localeCompare(b[1],'zh-CN')))}</select><input id="kw" placeholder="输入方向，例如 Robotics" aria-label="检索方向">${btn('web','检索公开网页','Search','primary','检索网页')}</div></div>
 <div class="bar"><h2>自动扫描来源 <small>${Object.keys(data.sources).length}</small></h2><span>${scanning?'正在扫描…':(staticSite?'清单版 · ':'本机版 · ')+stamp(data.time)}</span></div>`
 $('#list').className='sources'
 $('#list').innerHTML=Object.entries(data.sources).sort((a,b)=>b[1].count-a[1].count).map(([s,m])=>`<section><div><a href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${esc(s)} ${icon('ArrowUpRight',15)}</a><p>${m.pages} 页 · ${m.passed||0} 条已核实 · ${m.waiting||0} 条待核查 · ${m.limited?'达到本轮页数上限 · ':''}${m.error?esc(m.error):'已读取'} · ${stamp(m.time)}</p></div>${btn('src','查看此来源的机会','ChevronRight','src',m.count+' 条线索',`data-src="${esc(s)}"`)}</section>`).join('')
 $('#pages').innerHTML=''
}
function modal(title,html){
 drawer.innerHTML=`<div class="dhead"><h2>${title}</h2>${btn('close','关闭','X')}</div><section class="inside">${html}</section>`
 if(!drawer.open)drawer.showModal()
 drawer.scrollTop=0
}
function evidence(r){
 if(r.kind==='check')return '资助待遇待核实，请以本轮官方简章为准。'
 if(r.check?.pay)return r.check.pay
 if(r.program)return r.evidence
 
 const terms=(r.title+' '+r.desc).match(/\b(?:fully[ -]funded|full[ -](?:funding|scholarship|studentship)|salary|employment contract|employed as|salaried|gross|paid phd|wage)\b/ig)
 return [terms?.length?'原文关键词 · '+[...new Set(terms.map(t=>t.toLowerCase()))].join(' / '):'',r.evidence].filter(Boolean).join('。')||'摘要未说明完整待遇。'
}
function reference(url,text){
 if(!url)return ''
 try{const href=new URL(url);if(href.protocol!=='https:')return ''
 return `<a class="ref" href="${esc(href.href)}" target="_blank" rel="noopener noreferrer" title="${esc(href.href)}"><strong>${esc(text)}</strong><small>${esc(href.hostname)}</small>${icon('ArrowUpRight',16)}</a>`
 }catch{return ''}
}
function shortLinks(r){
 const x=r.check||{},links=[[x.institution?.url,'机构官网'],[x.dept,'院系官网'],[x.project,'官方入口'],[x.board,'招聘网站'],[r.url,'原始线索']]
 const seen=new Set()
 return links.map(([u,t])=>{
  if(!u||!u.startsWith('https://')||seen.has(u))return ''
  seen.add(u);return '<a href="'+esc(u)+'" target="_blank" rel="noopener noreferrer">'+t+' ↗</a>'
 }).join('')
}
function auditBlock(r){
 if(r.kind==='check'){
  const c=r.check||{}
  return '<section class="audit"><b>'+esc(levels[r.level]||'待核查')+'</b><p>'+esc(c.issue)+'</p><dl><dt>线索发布日期</dt><dd>'+esc(r.published||'待确认')+'</dd><dt>线索截止日期</dt><dd>'+esc(r.deadline||'待确认')+'</dd><dt>上次核查</dt><dd>'+stamp(c.at)+'</dd></dl><p>请核对招生资格、申请期和资金覆盖范围。尚未确认可以申请。</p></section>'
 }

 const x=r.check||{},good=r.window==='open'&&x.state==='时间已核对'
 let period=r.annual?'全年接收申请。具体入学批次和奖学金轮次请另查。':r.program?'由院系或资助方另行发布每轮时间。':r.deadline?'请按招生公告注明的时区提交。若未注明具体时刻，建议提前提交。':r.rolling||r.untilFilled?'未确认全年开放，建议尽早申请。':'申请时间尚未确认，请联系招生单位。'
 if(r.rolling)period='院校在申请期内陆续审核收到的申请。'+period
 if(r.untilFilled)period='名额满后停止受理，提交前请确认仍有空缺。'+period
 if(r.archived)period='已不在最新结果中，请到来源页核实。'
 if(x.issue)period='请先对照原文复核，再安排申请。'
 if(r.window==='expired')period='本轮申请已截止，以下链接仅供核对历史要求。'
 if(r.window==='cycle')period='年度计划已核实，尚未确认适用于你的本轮申请时间。'
 if(r.window==='review')period='此收藏尚未通过本轮官网核查，请勿按旧信息申请。'
 return `<section class="audit"><div class="audit-head"><b>申请时间</b><span class="${good?'green':''}">${icon(good?'BadgeCheck':'Info',15)} ${esc(r.archived?'历史记录':x.official?'官网已核查':x.state||'未核查')}</span></div>
 <dl><dt>申请状态</dt><dd>${esc(statusText(r))}</dd>
 ${x.opens?'<dt>开放日期</dt><dd>'+esc(x.opens)+'</dd>':''}
 <dt>发布时间</dt><dd>${esc(x.postStamp?x.postStamp.replace('T',' ').replace(/([+-]\d\d:\d\d)$/,' UTC$1'):r.published||'尚未核实')}</dd>
 <dt>截止时间</dt><dd>${esc(x.zone&&r.deadline?x.zone:r.deadline?r.deadline+'（未核实具体时刻）':cutoff(r))}</dd>
 <dt>申请安排</dt><dd>${esc(r.timing)}</dd></dl>
 ${x.issue?'<p class="urgent">'+esc(x.issue)+'</p>':''}
 <p>${period}</p>${x.cycle?'<p class="cycle-note">'+esc(x.cycle)+'</p>':''}
 ${x.official?`<div class="refs">${reference(x.official,'官网招生公告与时间依据')}${x.fundingUrl!==x.official?reference(x.fundingUrl,'官方资助依据'):''}</div>`:''}
 <details><summary>核查依据 · ${stamp(x.at)}</summary><p>${esc(r.source)} · ${x.official?'核查时间 '+new Date(x.at).toLocaleString('zh-CN')+'。下方为官网原文节选。':'历史记录，待重新核对。'}</p>${x.proof?'<p>…'+esc(x.proof)+'…</p>':''}<p>首次收录 · ${new Date(r.first).toLocaleString('zh-CN')}</p></details></section>`
}
function applyBlock(r){
 if(r.kind==='check'){
  const c=r.check||{}
  return '<h4>人工核查入口</h4><div class="refs">'+reference(c.project,'官方页面 · 内容待核查')+reference(c.dept,'院系或课题组页面')+reference(c.board,'机构招聘网站')+reference(c.institution?.url,'院校或研究机构官网')+reference(r.url,'原始来源')+'</div>'+(!c.institution?.url?'<p>尚未匹配机构官网，请向发布方核对。</p>':'')+(!c.dept?'<p>尚未匹配独立院系页面。</p>':'')
 }

 const x=r.check||{}
 let how=x.mail?'邮件申请。请按公告要求准备材料，向下方指定地址提交。':x.form?'在线申请。已从与标题匹配的院校招聘页提取表单入口，按平台要求登录并提交材料。':x.apply?'从公告指定的申请入口进入，核对项目名称与批次，再按要求完成申请。':'未核实独立申请入口。请查看原文的申请说明，勿将咨询或意向登记当作正式申请。'
 if(r.program||x.method?.startsWith('从 KAUST'))how=x.method||how
 if(x.how)how=x.how
 if(r.window!=='open')return `<h4>官方参考资料</h4><p>未确认当前可提交申请，已隐藏直接申请按钮。</p><div class="refs">${reference(x.dept,'院系或项目页')}${reference(x.institution?.url,'院校或机构官网')}</div>`
 return `<h4>申请方式与官方链接</h4>${x.restriction?'<p class="urgent">申请资格限制 · '+esc(x.restriction==='European/UK Students Only'?'仅限欧洲或英国学生（European/UK Students Only）':x.restriction)+'</p>':''}<p>${esc(how)}</p>
 ${x.mail?`<a class="mail" href="mailto:${esc(x.mail)}">${icon('Mail',16)}${esc(x.mail)}</a>`:''}
 <div class="refs">${reference(x.form,'在线申请表')}${reference(x.apply,x.form?'院校招聘公告':r.channel==='申请指南或入口'?'申请指南或入口':x.guide?'学校申请入口':'公告中的申请入口')}${x.guide!==r.url?reference(x.guide,'申请指南或预联系'):''}${reference(r.url,'查看原始公告')}</div>
 ${x.method&&!r.program&&!x.method.startsWith('从 KAUST')?`<details><summary>申请说明节选</summary><p>…${esc(x.method)}…</p></details>`:''}
 ${x.unit?'<p>公告提及的院系或机构 · '+esc(x.unit)+'</p>':''}
 <div class="refs">${reference(x.dept,'院系、课题组或项目页')}${reference(x.institution?.url,x.institution?.checked?'院校或机构官网':'机构网址 · 待复核')}</div>
 ${x.dept?'':'<p class="micro">未核实独立院系网址，请通过机构官网查找。</p>'}`
}
function detail(id){
 const r=getRecord(id)
 if(!r)return
 const hint={job:'官网列出了薪酬或聘用条款。请另行核实雇佣合同、税费及学费减免情况。',full:'来源提及全额资助，或同时提供学费和生活补助。部分奖学金须另行申请，请核实国际学生资格及资助期限。',check:'能否获得全额资助仍待核实，请向招生单位确认学费和生活费的覆盖范围。'}[r.kind]
 modal('机会详情',`<div data-id="${r.id}" class="detail"><div class="cardtop">${school(r)}${mark(r)}</div><h2>${esc(r.title)}</h2>${r.univ!==r.school?`<p>${esc(r.school)}</p>`:''}${tags(r)}
 ${auditBlock(r)}${applyBlock(r)}
 ${r.archived||r.stale?'<p class="urgent">这是保留的历史记录，当前状态需查原文。</p>':''}
 ${r.program?'<p>此条为资助计划。申请时间、名额及适用范围以当期简章为准。</p>':''}
 <h4>研究方向与培养方式</h4><p>${esc([r.degree,...r.areas].join(' · '))}</p>
 ${r.check?.degreeProof?'<details><summary>查看项目类型的原文依据</summary><p>…'+esc(r.check.degreeProof)+'…</p></details>':''}
 <div class="subjects">${(r.topics||[]).map(t=>'<span>'+esc(t)+'</span>').join('')}</div>
 ${r.check?.fields?.length?'<details><summary>查看原文中的学科标签</summary><p>'+esc(r.check.fields.join(' · '))+'</p></details>':''}
 <h4>项目简介</h4><p>${esc(r.desc||r.title)}</p>
 <h4>资助依据</h4><div class="evidence">${esc(evidence(r))}</div>${r.check?.flag?'<p class="urgent">存在费用限制 · …'+esc(r.check.flag)+'…</p>':''}<p>${hint}</p>
 <p>信息来源 · ${esc(r.source)} · 首次收录 ${stamp(r.first)}</p>
 <div class="dactions"><a class="primary" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">查看原文 ${icon('ExternalLink',16)}</a>${track[id]?btn('untrack','移出追踪','X','secondary','移出追踪'):btn('track','加入申请追踪','Plus','secondary','加入申请追踪')}</div>
 ${track[id]?`<h4>申请阶段</h4>${selectStage(r)}<h4>申请备注</h4><textarea id="note" maxlength="5000" placeholder="记录材料、导师、联系进展…">${esc(track[id].note)}</textarea><p>备注自动保存到当前浏览器</p>`:''}</div>`)
}
function advanced(){
 let sources=[...new Set(pool().map(r=>r.source))]
 modal('更多筛选',`<div class="form"><h4>数据来源</h4><select id="source">${options([['','所有来源'],...sources],filters.source)}</select><h4>信息类型</h4><select id="type">${options([['','全部类型'],'项目与岗位','资助政策'],filters.type)}</select>
 <label class="checkbox"><input type="checkbox" id="strict" ${filters.strict?'checked':''}>仅显示时间已核对且有申请入口或收件邮箱的项目</label><p>须有发布日期、明确的截止日或受理安排，且未发现时间冲突。系统不核实登录后的表单状态或剩余名额。</p>
 <label class="checkbox"><input type="checkbox" id="scope" ${filters.scope?'checked':''}>仅显示官网明确接受国际申请的项目</label><p>以官网明确的国际申请资格为准。国际学生的学费减免范围仍需核实。</p>
 <div class="dactions">${btn('apply','应用筛选','Check','primary','应用筛选')}${btn('reset','全部重置','','secondary','全部重置')}</div></div>`)
}
function alerts(){
 const rows=all.filter(due).sort((a,b)=>days(a)-days(b))
 modal('截止提醒',`<p>未来 7 天内（含今天）有 ${rows.length} 个项目截止。请以招生公告注明的时区为准。</p>${rows.map(r=>`<button class="alert" data-a="detail" data-id="${r.id}">${dateLabel(r)}<b>${esc(r.title)}</b><span>${esc(r.univ)} ${saved[r.id]?'· 已收藏':''}</span></button>`).join('')||'<div class="empty">暂无即将截止的项目</div>'}`)
}
function settings(){
 modal('工作台设置',`<h4>默认视图</h4><select id="view">${options([['grid','卡片视图'],['rows','列表视图']],mode)}</select><h4>数据与隐私</h4><p>收藏、申请阶段和备注仅保存在当前浏览器中。可在对应页面导出 CSV 备份。</p><h4>统计口径</h4><p>全部机会包括已核实项目、待核查线索和历史记录。按院校与标题或来源网址合并，过期项目只作为历史记录保留。年度轮招需有官方明文依据，和全年受理、滚动审核分别标注。跨国政策不计入国家和地区总数。</p><p>综合排序优先展示精选项目和资助信息明确的机会。学科和研究方向来自原文标签与关键词匹配。项目类型和年限为自动识别结果。全额资助和受雇可能同时成立，列表按摘要或薪酬证据归入一个主类。网页摘要可能滞后，申请请查原文。</p><h4>扫描范围</h4><p>自动扫描已接入来源的公开列表、分地区检索结果、国际招聘平台及院校招聘与奖学金页面。无法穷尽所有网站和国家，其他地区可使用数据源页的网页检索。</p>${btn('goSources','查看数据源','Database','secondary','查看数据源')}`)
}
function exportData(){
 if(!filtered.length)return toast('暂无可导出的机会')
 const lines=[['项目','院校','国家或地区','城市','资助类型','学科领域','研究方向','项目类型','发布日期','发布时间（含时区）','截止日期','原文截止时间及时区','申请安排','时间核查','核查说明','核查时间','申请方式','申请说明或原文节选','申请入口或指南','申请邮箱','院系或机构','院系或项目网站','院校或机构官网','机构网站核查状态','院校招聘公告或指南','申请资格限制','数据来源','原文链接','资助依据','申请状态','开放日期','年度招收说明','官网核查链接','官网原文依据','官方资助链接','收藏分区','申请阶段','备注'],...filtered.map(r=>[r.title,r.school,r.place,r.cityName,r.program?'资助计划 · '+kinds[r.kind]:kinds[r.kind],r.areas.join('/'),r.topics?.join('/'),r.degree,r.published,r.check?.postStamp,r.deadline,r.check?.zone,r.timing,r.window==='review'?'待复核':r.check?.state,r.check?.issue,r.check?.at,r.channel,r.window==='open'?(r.check?.how||r.check?.method):'仅供查阅，未确认本轮可提交',r.window==='open'?(r.check?.form||r.check?.apply||r.check?.guide):r.check?.official,r.window==='open'?r.check?.mail:'',r.check?.unit,r.check?.dept,r.check?.institution?.url,r.check?.institution?.checked?'已读取':'待复核',r.check?.official||r.check?.guide||(r.check?.form?r.check?.apply:''),r.check?.restriction,r.source,r.url,evidence(r),statusText(r),r.check?.opens,r.check?.cycle,r.check?.official||r.check?.project,r.check?.proof,r.check?.fundingUrl,saved[r.id]?groupFor(r.id).name:'',stageLabel(track[r.id]?.stage),track[r.id]?.note])]
 const csv=lines.map(a=>a.map(v=>'"'+String(v??'').replace(/^[\s]*[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n')
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));link.download='PhD-Radar-'+new Date().toISOString().slice(0,10)+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
function render(){header();overview();filterBar();results()}
function route(){
 const k=location.hash.slice(1);page=Object.hasOwn(nav,k)?k:'home'
 drawer.close();section='all';level='any';expandedArea='';n=1;filters={};sort='综合排序';render();window.scrollTo(0,0)
}
function refilter(){n=1;filterBar();results()}
function getRecord(id){return filtered.find(r=>r.id===id)||all.find(r=>r.id===id)||saved[id]?.r||track[id]?.r}
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-a]'),article=e.target.closest('article')
 if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)return drawer.close()
 if(e.target.closest('a[href="#home"]')&&page==='home'){e.preventDefault();route();return}
 if(!el){if(article&&!e.target.closest('a,select,option,label'))detail(article.dataset.id);return}
 const a=el.dataset.a,id=el.closest('[data-id]')?.dataset.id,r=getRecord(id)
 switch(a){
 case 'close':return drawer.close()
 case 'level':level=el.dataset.section;n=1;return results()
 case 'reason':history.pushState(null,'','#home');route();filters={reason:el.dataset.why};return refilter()
 case 'window':
  section=el.dataset.section;n=1;results()
  $('#windows button[aria-pressed=true]')?.focus({preventScroll:true})
  return
 case 'expandTopics':
  expandedArea=expandedArea===filters.area?'':filters.area
  results()
  $('.directions .expand')?.focus({preventScroll:true})
  if(!expandedArea)$('#filters').scrollIntoView({block:'nearest'})
  return
 case 'subject':{
  const area=el.dataset.area,topic=el.dataset.topic||''
  filters.area=area
  filters.topic=topic
  expandedArea=''
  refilter()
  if(article)$('#filters').scrollIntoView({block:'start'})
  return
 }
 case 'more':return advanced()
 case 'alerts':return alerts()
 case 'profile':return settings()
 case 'detail':return detail(id)
 case 'goSources':drawer.close();location.hash='sources';return
 case 'web':{
  let key=$('#world').value
  const q=[countries[key]||'',$('#kw').value.trim(),$('#queryLang').value||'fully funded PhD'].join(' ')
  return window.open('https://www.google.com/search?q='+encodeURIComponent(q),'_blank','noopener,noreferrer')
 }
 case 'src':history.pushState(null,'','#home');route();section='all';filters={source:el.dataset.src};return refilter()
 case 'reset':section='all';level='any';expandedArea='';filters={};if(page==='home'){hideSaved=false;save('hideSaved',false)}drawer.close();return refilter()
 case 'apply':Object.assign(filters,{source:$('#source').value,type:$('#type').value,scope:$('#scope').checked,strict:$('#strict').checked});drawer.close();return refilter()
 case 'scan':return poll(true)
 case 'bookmark':return toggleFavorite(r)
 case 'showSaved':hideSaved=false;save('hideSaved',false);return refilter()
 case 'editGroups':return editGroups()
 case 'newGroup':return nameGroup()
 case 'renameGroup':return nameGroup(el.dataset.folder)
 case 'deleteGroup':return deleteGroup(el.dataset.folder)
 case 'board':case 'collectionRows':
  collectionView=a==='board'?'board':'rows';save('collectionView',collectionView);n=1;return results()
 case 'track':track[id]={r,stage:stages[0],note:''};save('track',track);if(page==='home')results();detail(id);$('#note').focus();return
 case 'untrack':
  if(track[id].note&&!confirm('移出追踪将删除该项目的备注，确定继续吗？'))return
  delete track[id];save('track',track);drawer.close();return refilter()
 case 'export':return exportData()
 case 'grid':case 'rows':mode=a;save('view',mode);return results()
 default:if(a==='prev'||a==='next'||/^p\d+$/.test(a)){n=a==='prev'?n-1:a==='next'?n+1:+a.slice(1);results();$('#bar').scrollIntoView({block:'start'})}
 }
})
document.addEventListener('keydown',e=>{
 if(e.key==='/'&&!e.target.closest('input,textarea,select')&&!drawer.open){e.preventDefault();$('#q')?.focus()}
 if(e.key==='Enter'&&e.target.matches('article'))detail(e.target.dataset.id)
 if(e.key==='Enter'&&e.target.id==='kw')$('[data-a="web"]').click()
})
document.addEventListener('input',e=>{
 if(e.target.id==='q'){filters.q=e.target.value;n=1;results()}
 if(e.target.id==='note'){track[e.target.closest('[data-id]').dataset.id].note=e.target.value;save('track',track);if(page==='track')results()}
})
document.addEventListener('change',e=>{
 const t=e.target,key=t.dataset.filter
 if(t.id==='automatic'){
  automatic=t.checked
  api('/api/automatic?enabled='+automatic,{method:'POST',headers:{'X-Radar':'scan'}}).then(()=>toast(automatic?'已启用本机定时扫描':'已关闭定时扫描')).catch(()=>{automatic=!automatic;t.checked=automatic;toast('保存设置失败')})
  return
 }
 if(t.id==='hideSaved'){hideSaved=t.checked;save('hideSaved',hideSaved);n=1;return results()}
 if(t.dataset.group)return moveFavorite(t.dataset.group,t.value)
 if(key){if(key==='sort')sort=t.value||'综合排序';else filters[key]=t.value;if(key==='area'){delete filters.topic;expandedArea=''}refilter();if(key==='area'||key==='topic')$('#'+key)?.focus({preventScroll:true})}
 if(t.dataset.stage){track[t.dataset.stage].stage=t.value;save('track',track);if(page==='track')refilter();else if(page==='home')results()}
 if(t.id==='view'){mode=t.value;save('view',mode);results()}
})
// GitHub's source archive has no embedded data or Windows runtime.
const sourceArchive=location.protocol==='file:'&&!document.getElementById('package-data')
async function api(path,opts){
 if(sourceArchive){
  if(path!=='./public.json'&&path!=='./static/country.json')throw Error('Expected a public data file')
  path='https://raw.githubusercontent.com/liuaiai1327-dot/PhD-Radar/main/'+path.slice(2)
 }
 const res=await fetch(path,{cache:'no-store',...opts})
 if(!res.ok)throw Error()
 return res.json()
}
async function load(snapshot){
 if(staticSite){
  if(!snapshot)latestPublic=await api('./public.json')
  data=snapshot||visibleSnapshot(latestPublic)
 }else data=visibleSnapshot(await api('/api/data'))
 all=data.results.map(prepare)
 for(const [name,items] of [['saved',saved],['track',track]]){
  let moved=false
  for(const r of all)for(const alias of r.aliases||[]){
   if(items[alias]&&!items[r.id]){
    items[r.id]={...items[alias],r}
    delete items[alias]
    moved=true
   }
  }
  if(moved)save(name,items)
 }
 for(const r of all)Object.defineProperty(r,"searchText",{value:searchable(r),configurable:true})
}
async function poll(start=false){
 if(staticSite)return refreshPublic(start)
 clearTimeout(pollTimer)
 try{
 const status=await api(start?'/api/scan':'/api/status',start?{method:'POST',headers:{'X-Radar':'scan'}}:{})
 automatic=!!status.automatic
 if($('#automatic'))$('#automatic').checked=automatic
 if(start&&!status.busy&&status.cooldown)toast('请在 '+status.cooldown+' 秒后再扫描')
 if(status.busy){
  if(!scanning){scanning=true;overview()}
  if($('#progress'))$('#progress').textContent=(status.phase||'正在扫描数据源 '+status.done+' / '+status.total)+' · '+Math.floor(status.elapsed/60)+'分'+(status.elapsed%60)+'秒'
 }else if(!scanning&&status.stamp===data.time&&status.version!==data.version){
  const current=$('#drawer .detail')?.dataset.id
  await load();render()
  if(current&&drawer.open){if(all.some(r=>r.id===current))detail(current);else drawer.close()}
 }else if(scanning||status.stamp!==data.time){
  const current=$('#drawer .detail')?.dataset.id
  await load();n=1;scanning=false;render()
  if(current&&drawer.open){if(all.some(r=>r.id===current))detail(current);else drawer.close()}
  toast(status.error||(Object.values(data.sources).some(m=>m.error)?'部分来源异常，请查看数据源':'扫描完成，共收录 '+all.length+' 条机会'))
 }
 }catch{if(start||scanning)toast('暂时无法连接扫描服务');scanning=false;overview()}
 pollTimer=setTimeout(()=>poll(),scanning?1600:45000)
}
async function init(){
 initCollections()
 countries=await api('./static/country.json')
 for(const [code,name] of Object.entries(countries))codes[name]=code
 await load();route();addEventListener('hashchange',route);if(staticSite)setInterval(()=>refreshPublic(),60000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll()});poll()
}
function sourceHelp(failed=false){
 const releases='https://github.com/liuaiai1327-dot/PhD-Radar/releases/latest/download/'
 $('#list').innerHTML='<section id="local-guide" class="report" style="grid-column:1/-1;margin-top:24px;line-height:1.9">'+
  '<h2>你打开的是源码包</h2><p>'+(failed?'暂时无法从 GitHub 获取清单。请使用下方自带清单的下载版。':'源码包不含 Windows 运行环境。可以联网读取清单，或下载带离线数据的正式版。')+'</p>'+
  '<button type="button" id="read-source" class="primary scan">联网读取清单</button>'+
  '<p><a href="'+releases+'PhD-Radar-Scanner.zip">下载本机扫描版</a>　完整解压后双击 Start-Windows.cmd 可扫描官网。</p>'+
  '<p><a href="'+releases+'PhD-Radar.html">下载单文件清单版</a>　保存后双击即可离线浏览。</p></section>'
 $('#read-source').onclick=()=>{$('#read-source').disabled=true;$('#read-source').textContent='正在读取…';init().catch(()=>sourceHelp(true))}
}
if(sourceArchive)sourceHelp()
else init().catch(()=>{
 $('#list').textContent=staticSite?'无法打开清单。请重新下载完整文件，或在普通浏览器窗口重试。':'无法连接本机工作台。请保持启动窗口运行，重新启动后刷新此页。'
})
