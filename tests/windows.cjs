const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium'})
 try{
  const p=await browser.newPage({viewport:{width:1360,height:1080}})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.setDefaultTimeout(9000)
  await p.goto((process.env.RADAR_URL||'http://localhost:3000')+'/',{waitUntil:'networkidle'})
  const section=async s=>{await p.click('[data-section="'+s+'"]');assert.equal(await p.locator('.periods [data-a=window][aria-pressed=true]').getAttribute('data-section'),s)}
  const stats=await p.evaluate(()=>({
   total:all.length,open:filtered.length,cycle:all.filter(r=>r.recurring).length,expired:all.filter(r=>r.window==='expired').length,
   bad:all.filter(r=>r.kind==="check"?r.check.confirmed!==false||!r.check.issue:!r.check?.official||!r.check?.pay||!r.check?.proof||!r.check?.confirmed||!r.check?.at||!r.check?.fundingUrl||r.check?.issue).map(r=>r.title),sourceCount:Object.keys(data.sources).length,
   unique:new Set(all.map(r=>r.id)).size
  }))
  console.log(stats)
  assert(!stats.bad.length&&stats.unique===stats.total&&stats.total>0)
  assert.equal(stats.open,stats.total)
  await section("open")
  assert(await p.evaluate(()=>filtered.every(r=>r.window==='open'&&(!r.deadline||r.deadline>=new Date().toISOString().slice(0,10)))))
  await section('expired')
  assert.equal(await p.evaluate(()=>filtered.length),stats.expired)
  assert(await p.evaluate(()=>filtered.every(r=>r.window==='expired'&&!due(r))))
  const last=await p.locator('article:has(.yearly)').first().getAttribute('data-id')
  await p.locator('article[data-id="'+last+'"] .mark').click()
  await p.locator('article[data-id="'+last+'"] h3').click()
  assert((await p.locator('dialog').innerText()).includes('已截止'))
  assert.equal(await p.locator('dialog a.mail').count(),0)
  assert((await p.locator('.audit a').count())>0)
  await p.keyboard.press('Escape')
  await section('cycle')
  assert.equal(await p.evaluate(()=>filtered.length),stats.cycle)
  assert(await p.evaluate(()=>filtered.every(r=>r.check.cycle&&r.recurring)))
  assert.equal(await p.locator('article[data-id="'+last+'"] .mark').getAttribute('aria-pressed'),'true')
  await p.click('[data-a=rows]')
  for(const w of [1440,1024,760,390,320]){
   await p.setViewportSize({width:w,height:1000})
   for(const mode of ['grid','rows']){
    await p.click('[data-a='+mode+']')
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow: '+w+' '+mode)
    assert(await p.evaluate(()=>[...document.querySelectorAll('.opportunity .cycle-note')].every(x=>x.getBoundingClientRect().width>0)))
   }
  }
  await section('all')
  assert.equal(await p.evaluate(()=>filtered.length),stats.total)
  await section('open')
  await p.click('.period-note a')
  await p.waitForSelector('.report')
  assert.equal(await p.locator('.sources section').count(),stats.sourceCount)
  assert(await p.locator('[data-a=reason]').count())
  assert((await p.locator('.report details div').count())>0)
  await p.goto((process.env.RADAR_URL||'http://localhost:3000')+'/#saved')
  await p.waitForSelector('.lane article .closed')
  assert.deepEqual(errors,[])
  console.log('Verified listing and window tests passed')
 }finally{await browser.close()}
})()
