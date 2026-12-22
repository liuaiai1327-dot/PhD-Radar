const localData=JSON.parse(document.getElementById('package-data').textContent)
let storageOK=true
function getLocal(key,def){
 try{return JSON.parse(localStorage.getItem('radar-'+key)||'null')??def}
 catch{storageOK=false;return def}
}
function putLocal(key,val){
 try{localStorage.setItem('radar-'+key,JSON.stringify(val));return true}
 catch{storageOK=false;return false}
}
function validLead(r){
 return r&&/^[0-9a-f]{16}$/.test(r.id)&&typeof r.title==='string'&&typeof r.school==='string'&&
  ['matched','blocked','conflict','pending'].includes(r.level)&&r.kind==='check'&&r.check?.confirmed===false&&
  typeof r.url==='string'&&r.url.startsWith('https://')&&!r.logo&&
  [r.check.project,r.check.dept,r.check.board,r.check.institution?.url].every(u=>!u||typeof u==='string'&&u.startsWith('https://'))&&
  (!r.aliases||Array.isArray(r.aliases)&&r.aliases.every(id=>/^[0-9a-f]{16}$/.test(id)))
}
function goodData(v){
 return v&&(!v.pending||Array.isArray(v.pending)&&v.pending.every(validLead))&&Number.isFinite(Date.parse(v.time))&&v.sources&&Object.values(v.sources).every(m=>m&&typeof m.url==='string')&&Array.isArray(v.results)&&v.results.length>0&&
 v.results.every(r=>r&&['job','full'].includes(r.kind)&&['open','cycle','expired'].includes(r.window)&&
 [r.title,r.school,r.city,r.source,r.country,r.desc].every(x=>typeof x==='string')&&
 (!r.aliases||Array.isArray(r.aliases)&&r.aliases.every(id=>/^[0-9a-f]{16}$/.test(id)))&&
 /^[0-9a-f]{16}$/.test(r.id)&&r.check?.confirmed===true&&Number.isFinite(Date.parse(r.check.at))&&r.check.proof&&r.check.pay&&
 [r.url,r.check.official,r.check.fundingUrl].every(u=>typeof u==='string'&&u.startsWith('https://')))
}
function firstData(){
 const saved=getLocal('verified-list',null)
 return goodData(saved)&&Date.parse(saved.time)>Date.parse(localData.time)?saved:localData
}

const updates=document.getElementById('update-note')
const apiAddress='https://api.github.com/repositories/REPO_ID/contents/public.json?ref=main'
const rawAddress=publicRepo?'https://raw.githubusercontent.com/'+publicRepo+'/main/public.json':''
let updating=false

function updateNote(message,failed=false){
 updates.hidden=false
 updates.classList.toggle('problem',failed)
 updates.textContent=message+' '
 if(failed){
  const help=document.createElement('div')
  if(publicRepo){
   const link=document.createElement('a')
   link.href='https://github.com/'+publicRepo+'/releases/latest/download/PhD-Radar.zip'
   link.target='_blank'
   link.rel='noopener noreferrer'
   link.textContent='下载最新压缩包'
   help.append(link,'，解压到另一个文件夹，再选择其中的 PhD-Radar.html。')
  }
  const pick=document.createElement('input')
  pick.type='file'
  pick.accept='.html'
  pick.hidden=true
  pick.onchange=()=>{if(pick.files[0])refreshPublic(true,pick.files[0])}
  const open=document.createElement('button')
  open.textContent='导入清单'
  open.onclick=()=>pick.click()
  help.append(open,pick)
  updates.append(help)
 }
 const dismiss=document.createElement('button')
 dismiss.textContent='关闭'
 dismiss.className='dismiss'
 dismiss.onclick=()=>updates.hidden=true
 updates.append(dismiss)
}

// Parse only the JSON in the download. Never load the selected page or run its scripts.
async function fromPackage(file){
 if(file.size>40*1024*1024)throw Error('文件过大')
 const text=await file.text()
 const marker='<script id="package-data" type="application/json">'
 const start=text.indexOf(marker)
 const end=text.indexOf('</script>',start+marker.length)
 if(start<0||end<0)throw Error('请选择解压后的 PhD-Radar.html')
 const payload=JSON.parse(text.slice(start+marker.length,end),(k,v)=>{
  if(['__proto__','prototype','constructor','logo'].includes(k))return undefined
  if((typeof v==='string'&&/<|^\s*javascript:/i.test(v))||
     (['url','home','ror'].includes(k)&&v&&(typeof v!=='string'||!v.startsWith('https://'))))
   throw Error('文件包含不支持的内容')
  return v
 })
 return payload
}

async function fetchList(url){
 const controller=new AbortController()
 const timer=setTimeout(()=>controller.abort(),12000)
 try{
  const headers=url===apiAddress?{Accept:'application/vnd.github.raw+json'}:{}
  const resp=await fetch(url,{headers,cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:controller.signal})
  if(!resp.ok)throw Error([403,429].includes(resp.status)?'访问受限（HTTP '+resp.status+'）':'HTTP '+resp.status)
  const value=await resp.json()
  if(value?.encoding==='base64'&&value.path==='public.json'&&typeof value.content==='string'){
   const bytes=Uint8Array.from(atob(value.content),c=>c.charCodeAt(0))
   return JSON.parse(new TextDecoder().decode(bytes))
  }
  return value
 }catch(e){
  if(controller.signal.aborted)throw Error('请求超时')
  if(e instanceof TypeError)throw Error(navigator.onLine?'连接失败或请求被拦截':'设备离线')
  throw e
 }finally{clearTimeout(timer)}
}

async function downloadData(file){
 const button=document.querySelector('[data-a="scan"]')
 if(button){button.disabled=true;button.textContent='更新中…'}
 updating=true
 const errors=[]
 const routes=file?[['文件',()=>fromPackage(file)]]:[['GitHub API',()=>fetchList(apiAddress)]]
 if(!file&&rawAddress)routes.push(['GitHub 原始文件',()=>fetchList(rawAddress)])
 try{
  for(const [label,readList] of routes){
   updateNote(file?'正在检查导入文件…':errors.length?'正在尝试备用地址…':'正在获取最新发布的清单…')
   try{
    const fresh=await readList()
    if(!goodData(fresh))throw Error('数据未通过校验')
    const delta=Date.parse(fresh.time)-Date.parse(latestPublic.time)
    if(delta<0)throw Error('版本早于当前清单')
    if(delta>0){
     // Validate time zones and the reader's required fields before replacing the cache.
     visibleSnapshot(fresh)
     for(const r of [...fresh.results,...(fresh.pending||[])])prepare({...r,check:{...r.check}})
     putLocal('verified-list',fresh)
    }
    const result=delta>0?'已更新清单':'与当前清单相同'
    updateNote(label+' · '+result+'（'+stamp(fresh.time)+'）'+(delta>0&&!storageOK?'。浏览器无法保存，更新仅本次有效。':''))
    return delta>0?fresh:latestPublic
   }catch(e){
    const reason=e instanceof SyntaxError||e instanceof TypeError||e instanceof RangeError?'数据格式异常':e.message
    errors.push(label+'：'+reason)
   }
  }
  updateNote(errors.join(' / ')+'。已保留 '+stamp(latestPublic.time)+' 的清单。',true)
  throw Error('Update failed')
 }finally{
  updating=false
  if(button){button.disabled=false;button.innerHTML=icon('RefreshCw')+'刷新清单'}
 }
}
