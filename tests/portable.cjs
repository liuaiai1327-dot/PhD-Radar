// Run after python build_portable.py with node tests/portable.cjs.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const {execFileSync}=require('node:child_process')
const fs=require('node:fs')
const html=execFileSync('unzip',['-p','PhD-Radar.zip','PhD-Radar.html'],{encoding:'utf8',maxBuffer:40*1024*1024})
const current=JSON.parse(fs.readFileSync('public.json','utf8'))
const newer={...current,time:new Date(Date.parse(current.time)+1000).toISOString()}
const later={...current,time:new Date(Date.parse(current.time)+2000).toISOString()}
const buildFile=d=>({name:'PhD-Radar.html',mimeType:'text/html',buffer:Buffer.from(html.replace(/(<script id="package-data" type="application\/json">)[\s\S]*?(<\/script>)/,(_,start,end)=>start+JSON.stringify(d).replaceAll('<','\\u003c')+end))})
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium'})
 try{
  const page=await browser.newPage()
  page.setDefaultTimeout(5000)
  const errors=[],requests=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.addInitScript(()=>{AbortSignal.timeout=undefined})
  const base='http://127.0.0.1:8101/'
  let mode='wrap'
  await page.route(base,r=>r.fulfill({body:html,contentType:'text/html; charset=utf-8'}))
  await page.route(/^https:/,async route=>{
   const url=new URL(route.request().url())
   requests.push(url.hostname)
   const headers={'Access-Control-Allow-Origin':'*'}
   if(mode==='wrap')return route.fulfill({json:{encoding:'base64',path:'public.json',content:Buffer.from(JSON.stringify(current)).toString('base64')},headers})
   if(mode==='invalid')return route.fulfill({json:{...later,results:[{...later.results[0],check:{confirmed:false}}]},headers})
   if(mode==='fail'||url.hostname==='api.github.com')return route.fulfill({status:403,body:'',headers})
   return route.fulfill({json:newer,headers})
  })
  await page.goto(base)
  const scan=()=>page.click('[data-a=scan]')
  const note=s=>page.locator('#update-note').filter({hasText:s}).waitFor()
  assert.deepEqual(requests,[])
  const id=await page.locator('article').first().getAttribute('data-id')
  await page.click('article .mark')
  await scan()
  await note('与当前清单相同')
  assert.deepEqual(requests,['api.github.com'])
  mode='fail'
  await scan()
  await note('HTTP 403')
  assert.deepEqual(requests.slice(-2),['api.github.com','raw.githubusercontent.com'])
  if(process.argv[2]){
   await page.setInputFiles('#update-note input',process.argv[2])
   await note('文件 · 与当前清单相同')
   await scan()
   await note('HTTP 403')
  }
  await page.setInputFiles('#update-note input',buildFile({...later,results:[]}))
  await note('未通过校验')
  assert.equal(await page.evaluate(()=>data.time),current.time)
  mode='backup'
  await scan()
  await note('原始文件 · 已更新清单')
  await page.reload()
  assert.equal(await page.evaluate(()=>data.time),newer.time)
  mode='invalid'
  await scan()
  await note('未通过校验')
  await page.setInputFiles('#update-note input',buildFile(current))
  await note('早于当前清单')
  assert.equal(await page.evaluate(()=>data.time),newer.time)
  await page.setInputFiles('#update-note input',buildFile(later))
  await note('文件 · 已更新清单')
  await page.reload()
  assert.equal(await page.evaluate(()=>data.time),later.time)
  assert.equal(await page.locator('article[data-id="'+id+'"] .mark').getAttribute('aria-pressed'),'true')
  assert.deepEqual(errors,[])
  console.log('Passed: no startup requests, wrapped API response, backup, failures, import, rollback protection, persistent favorites.')
 }finally{await browser.close()}
})()
