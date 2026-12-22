const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium'})
 try{
  const base=process.env.RADAR_URL||'http://127.0.0.1:3181/PhD-Radar/'
  const p=await browser.newPage()
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())})
  p.on('request',r=>{if(!r.url().startsWith(base)||r.method()!=='GET')errors.push(r.url())})
  await p.goto(base,{waitUntil:'networkidle'})
  await p.locator('article').first().waitFor({timeout:8000})
  const id=await p.locator('article').first().getAttribute('data-id')
  await p.click('article .mark')
  await p.click('[data-a=scan]')
  await p.reload({waitUntil:'networkidle'})
  assert.equal(await p.locator('article[data-id="'+id+'"] .mark').getAttribute('aria-pressed'),'true')
  await p.click('nav a[href="#saved"]')
  assert(await p.locator('article[data-id="'+id+'"]').count())
  await p.click('nav a[href="#sources"]')
  assert.equal(await p.locator('#queryLang option').count(),34)
  await p.setViewportSize({width:380,height:850})
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  const aging=await p.evaluate(()=>{
    const r={source:'test',country:'China',deadline:'2031-02-02',window:'open',check:{timezone:'Asia/Shanghai',at:'2031-02-01T06:00:00Z'}}
    const check=t=>visibleSnapshot({results:[r],sources:{}},new Date(t)).results[0]?.window||'hidden'
    const states=['2031-02-01T15:00:00Z','2031-02-01T16:00:00Z','2031-02-02T17:00:00Z'].map(check)
    r.deadline='2031-05-05'
    states.push(check('2031-02-02T08:00:00Z'))
    return states
  })
  assert.deepEqual(aging,['open','review','expired','review'])
  assert.deepEqual(errors,[])
  console.log('GitHub Pages subpath, privacy, saved data, multilingual sources, timing and mobile passed.')
 }finally{await browser.close()}
})()
