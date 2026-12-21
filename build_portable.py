"""Make a self-contained desktop browser download from the public snapshot."""
import base64,json,re,zipfile,hashlib,os
from pathlib import Path

ROOT=Path(__file__).resolve().parent
STATIC=ROOT/'static'
NOTICE="""PhD Radar  全球博士机会雷达

1. 将压缩包完整解压到固定文件夹，双击 PhD-Radar.html。推荐使用电脑上的 Chrome、Edge 或 Firefox。
2. 打开时使用包内清单或上次刷新后保存的清单。无需安装程序、注册或启动服务器。
3. 联网后可以点击“刷新清单”，从 GitHub 读取最新已核查数据。无法刷新时可以重新下载新版并在相同目录替换 HTML 文件。
4. 超过 24 小时未复核的开放项目会暂缓展示。链接和空缺可能随时变化，申请前请核对官网。
5. 收藏和进度保存在当前浏览器。请使用同一浏览器，避免移动、改名或使用隐私模式，并定期导出 CSV。
6. 本地打开和筛选不联网。刷新清单、手动网页检索及访问外部公告需要网络。不会把收藏和备注发送给维护者。
"""
RUNTIME=r"""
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
function goodData(v){
 return v&&Number.isFinite(Date.parse(v.time))&&v.sources&&Array.isArray(v.results)&&v.results.length>0&&
 v.results.every(r=>/^[0-9a-f]{16}$/.test(r.id)&&typeof r.title==='string'&&r.check?.confirmed&&r.check.proof&&r.check.pay&&
 [r.url,r.check.official,r.check.fundingUrl].every(u=>typeof u==='string'&&u.startsWith('https://')))
}
function firstData(){
 const saved=getLocal('verified-list',null)
 return goodData(saved)&&Date.parse(saved.time)>Date.parse(localData.time)?saved:localData
}
async function downloadData(){
 const button=document.querySelector('[data-a="scan"]')
 if(button){button.disabled=true;button.textContent='更新中…'}
 try{
  const resp=await fetch('https://api.github.com/repositories/REPO_ID/contents/public.json?ref=main',{
   headers:{Accept:'application/vnd.github.raw+json'},cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(25000)})
  if(!resp.ok)throw Error('Download unavailable')
  const fresh=await resp.json()
  if(!goodData(fresh))throw Error('Invalid publication')
  if(Date.parse(fresh.time)<Date.parse(latestPublic.time))return latestPublic
  putLocal('verified-list',fresh)
  return fresh
 }finally{if(button){button.disabled=false;button.innerHTML=icon('RefreshCw')+'刷新清单'}}
}
"""

def pack_json(d):
    return json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')

def svg(file):
    return 'data:image/svg+xml;base64,'+base64.b64encode(file.read_bytes()).decode()

def portable(data,repo):
    if not str(repo).isdigit():raise ValueError('Expected numeric public repository ID')
    page=(ROOT/'index.html').read_text(encoding='utf-8')
    css='\n'.join((STATIC/name).read_text(encoding='utf-8') for name in ['style.css','collections.css','discovery.css'])
    css=css.replace('url(world.svg)','url('+svg(STATIC/'world.svg')+')')
    page=re.sub(r'<link rel="stylesheet"[^>]+>|<script defer[^>]+></script>','',page)
    page=page.replace('./static/brand.svg',svg(STATIC/'brand.svg')).replace('</head>','<style>'+css+'</style></head>')
    page=page.replace('<title>PhD Radar','<title>PhD Radar 本地版')
    flags={f.stem:svg(f) for f in sorted((STATIC/'flags').glob('*.svg'))}
    scripts=[RUNTIME.replace('REPO_ID',str(repo)),'const flagImages='+pack_json(flags)]
    for name in ['pages','icons','topics','collections','multilingual','main']:
        code=(STATIC/(name+'.js')).read_text(encoding='utf-8')
        if name=='pages':
            code=code.replace("latestPublic=await api('./public.json')","latestPublic=await downloadData()")
        if name=='main':
            code=code.replace("latestPublic=await api('./public.json')","latestPublic=firstData()")
            code=code.replace("await api('./static/country.json')",pack_json(json.loads((STATIC/'country.json').read_text(encoding='utf-8'))))
            code=code.replace('./static/avatar.svg',svg(STATIC/'avatar.svg')).replace('./static/flags/${code}.svg','${flagImages[code]}')
            code=re.sub(r'^const read=.*$',"const read=getLocal",code,flags=re.M)
            code=re.sub(r'^const save=.*$',"const save=(key,val)=>{if(!putLocal(key,val))toast('浏览器无法保存，请导出 CSV 备份')}",code,flags=re.M)
            code=code.replace('公开版由维护者统一更新。刷新清单可读取最新发布的数据。','本地版使用已下载的数据。点击“刷新清单”可联网获取最新核查结果。')
            code=code.replace('本次数据已超过 24 小时，部分项目已暂停展示。','本地数据已超过 24 小时，请联网点击“刷新清单”或下载新版。')
            code=code.replace("$('#freshness').textContent=","$('#freshness').textContent=(storageOK?'':'浏览器限制了本地存储，请导出 CSV 备份。 ')+")
            code=code.replace(":'上次扫描 '+stamp(data.time)",":'本地版 · '+stamp(data.time)")
        scripts.append(code)
    if any("api('./public.json')" in s or "api('./static/country.json')" in s for s in scripts):raise ValueError('Unbundled asset')
    content='<script id="package-data" type="application/json">'+pack_json(data)+'</script>'
    for code in scripts:
        content+='<script>'+code.replace('</script','<\\/script')+'</script>\n'
    return page.replace('</body>',content+'</body>')

def build_download():
    d=json.loads((ROOT/'public.json').read_text(encoding='utf-8'))
    if not d.get('results') or any(not r['check'].get('confirmed') for r in d['results']):raise ValueError('Unverified list')
    text=portable(d,os.getenv('PUBLIC_REPOSITORY_ID','1504208626'))
    out=ROOT/'PhD-Radar.zip'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        z.writestr('PhD-Radar.html',text)
        z.writestr('使用说明.txt','\ufeff'+NOTICE+'\n数据核查时间（UTC） '+d['time']+'\n')
        z.writestr('licenses/Lucide.txt',(STATIC/'lucide-LICENSE').read_bytes())
        z.writestr('licenses/flag-icons.txt',(STATIC/'flags/LICENSE').read_bytes())
    print('Packaged',len(d['results']),'listings at',d['time'])
    print(hashlib.sha256(out.read_bytes()).hexdigest(),out.name)

if __name__=='__main__':build_download()
