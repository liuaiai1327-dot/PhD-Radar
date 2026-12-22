// Local scanner and portable reader. Keep eligibility and deadlines current between scheduled scans.
const staticSite=document.documentElement.hasAttribute('data-public')
function visibleSnapshot(payload,now=new Date()){
 const localDates=new Map()
 const localDay=zone=>{
  if(!localDates.has(zone)){
   const parts=new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now)
   const part=name=>parts.find(t=>t.type===name).value
   localDates.set(zone,[part('year'),part('month'),part('day')].join('-'))
  }
  return localDates.get(zone)
 }
 let hidden=0
 const results=[]
 for(const row of payload.results){
  const r={...row,level:'verified'},c=r.check
  const end=r.deadline,day=localDay(c.timezone||'UTC')
  if(c.closed||r.window==='expired'||(c.exact&&Date.parse(c.exact)<=now.getTime())||
     (!c.exact&&end&&end<(c.timezone?day:new Date(now.getTime()-43200000).toISOString().slice(0,10))))r.window='expired'
  else if(!Number.isFinite(Date.parse(c.at))||now-Date.parse(c.at)>=86400000||
          (end&&!c.exact&&end<=day)||c.opens>day||r.published>day){
   const future=c.opens>day||r.published>day
   r.window=future?'future':'review'
   r.level='matched';r.kind='check'
   r.check={...c,confirmed:false,project:c.official,issue:future?'尚未开放':end===day?'今日截止，具体时刻待核实':'超过 24 小时未复核',state:'待核查'}
  }
  results.push(r)
 }
 const seen=new Set(results.map(r=>r.id))
 for(const entry of payload.pending||[]){
  if(seen.has(entry.id))continue
  const r={...entry,kind:'check',check:{...entry.check,confirmed:false}}
  const x=r.check,day=localDay(x.timezone||'UTC')
  if(r.window==='future'&&(!x.opens||x.opens<=day)&&(!r.published||r.published<=day)){r.window='review';x.issue='已到预计开放日，请重新核查'}
  if(x.issue?.startsWith('今日截止')&&r.deadline<day){r.window='expired';x.issue='原定截止日已过，请复核'}
  if(!['review','future','expired'].includes(r.window))r.window='review'
  results.push(r);seen.add(r.id)
 }
 const sources=Object.fromEntries(Object.entries(payload.sources).map(([name,m])=>[name,{...m,passed:0,waiting:0}]))
 for(const r of results)if(Object.hasOwn(sources,r.source))sources[r.source][r.level==='verified'?'passed':'waiting']++
 return {...payload,results,sources,hidden}
}
let latestPublic
async function refreshPublic(manual=false){
 const before=data
 if(manual){
  try{latestPublic=await api('./public.json')}
  catch{toast('更新失败，保留已加载的清单。');return}
 }
 const checked=visibleSnapshot(latestPublic)
 const signature=d=>d.time+'|'+d.results.map(r=>r.id+r.window).join()
 if(manual||signature(checked)!==signature(before)){
  const current=$('#drawer .detail')?.dataset.id
  await load(checked)
  render()
  if(current&&drawer.open){if(all.some(r=>r.id===current))detail(current);else drawer.close()}
 }
 if(manual)toast(data.time===before.time?'已是最新发布版本':'已加载新版清单')
}
