// GitHub Pages only. Keep eligibility and deadlines current between scheduled scans.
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
  const r={...row},c=r.check
  const end=r.deadline,day=localDay(c.timezone||'UTC')
  if(c.closed||r.window==='expired'||(c.exact&&Date.parse(c.exact)<=now.getTime())||
     (!c.exact&&end&&end<(c.timezone?day:new Date(now.getTime()-43200000).toISOString().slice(0,10))))r.window='expired'
  else if(!Number.isFinite(Date.parse(c.at))||now-Date.parse(c.at)>=86400000||
          (end&&!c.exact&&end<=day)||c.opens>day||r.published>day){hidden++;continue}
  results.push(r)
 }
 const sources=Object.fromEntries(Object.entries(payload.sources).map(([name,m])=>[name,{...m,passed:0}]))
 for(const r of results)if(sources[r.source])sources[r.source].passed++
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
