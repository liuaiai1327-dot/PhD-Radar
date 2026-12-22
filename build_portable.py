"""Make a self-contained desktop browser download from the public snapshot."""
import base64,json,re,os,html
from pathlib import Path

ROOT=Path(__file__).resolve().parent
STATIC=ROOT/'static'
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
    owner=os.getenv('GITHUB_REPOSITORY','liuaiai1327-dot/PhD-Radar' if str(repo)=='1504208626' else '')
    if owner and not re.fullmatch(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+',owner):raise ValueError('Invalid repository')
    runtime=(STATIC/'portable.js').read_text(encoding='utf-8').replace('REPO_ID',str(repo))
    scripts=['const publicRepo='+pack_json(owner)+';\n'+runtime,'const flagImages='+pack_json(flags)]
    page=page.replace('<div id="overview">','<div id="update-note" role="status" hidden></div><div id="overview">')
    page=page.replace('</style>',(STATIC/'portable.css').read_text(encoding='utf-8')+'</style>')
    for name in ['pages','icons','topics','collections','multilingual','main']:
        code=(STATIC/(name+'.js')).read_text(encoding='utf-8')
        if name=='pages':
            code=code.replace("refreshPublic(manual=false){","refreshPublic(manual=false,file=null){\n if(manual&&updating)return")
            code=code.replace("latestPublic=await api('./public.json')","latestPublic=await downloadData(file)")
            code=code.replace("更新失败，保留已加载的清单。","更新失败，请查看页面上方的提示。")
            code=code.replace("已是最新发布版本","清单内容无变化")
        if name=='main':
            code=code.replace("latestPublic=await api('./public.json')","latestPublic=firstData()")
            code=code.replace("await api('./static/country.json')",pack_json(json.loads((STATIC/'country.json').read_text(encoding='utf-8'))))
            code=code.replace('./static/avatar.svg',svg(STATIC/'avatar.svg')).replace('./static/flags/${code}.svg','${flagImages[code]}')
            code=re.sub(r'^const read=.*$',"const read=getLocal",code,flags=re.M)
            code=re.sub(r'^const save=.*$',"const save=(key,val)=>{if(!putLocal(key,val))toast('浏览器无法保存，请导出 CSV 备份')}",code,flags=re.M)
            code=code.replace('公开版由维护者统一更新。刷新清单可读取最新发布的数据。','刷新清单会读取已发布的数据。来源受限表示上次扫描未能完整访问该网站。')
            code=code.replace('本次数据已超过 24 小时，部分项目已暂停展示。','本地数据已超过 24 小时，请联网点击“刷新清单”或下载新版。')
            code=code.replace("$('#freshness').textContent=","$('#freshness').textContent=(storageOK?'':'浏览器限制了本地存储，请导出 CSV 备份。 ')+")
            code=code.replace(":'上次扫描 '+stamp(data.time)",":'本地版 · '+stamp(data.time)")
            code=code.replace('重新读取最新发布的清单','读取最新发布的清单，不会启动新扫描')
            code=code.replace(" 个受限"," 个扫描受限")
        scripts.append(code)
    if any("api('./public.json')" in s or "api('./static/country.json')" in s for s in scripts):raise ValueError('Unbundled asset')
    content='<script id="package-data" type="application/json">'+pack_json(data)+'</script>'
    for code in scripts:
        content+='<script>'+code.replace('</script','<\\/script')+'</script>\n'
    return page.replace('</body>',content+'</body>')

def standalone_reader():
    d=json.loads((ROOT/'public.json').read_text(encoding='utf-8'))
    if not d.get('results') or any(not r['check'].get('confirmed') for r in d['results']):raise ValueError('Unverified list')
    text=portable(d,os.getenv('PUBLIC_REPOSITORY_ID','1504208626'))
    notices='\n'.join((STATIC/path).read_text(encoding='utf-8') for path in ('lucide-LICENSE','flags/LICENSE'))
    standalone=text.replace('</body>','<template id="licenses">'+html.escape(notices)+'</template></body>')
    return standalone

def build_download():
    (ROOT/'PhD-Radar.html').write_bytes(standalone_reader().encode('utf-8'))

if __name__=='__main__':build_download()
