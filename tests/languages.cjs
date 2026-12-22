const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium'})
 try{
  const p=await b.newPage({viewport:{width:1280,height:960}})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.setDefaultTimeout(6500)
  await p.goto((process.env.RADAR_URL||'http://localhost:3000')+'/#sources',{waitUntil:'networkidle'})
  await p.waitForSelector('.report.discovery:has(.metrics) .metrics')
  assert.equal(await p.locator('#queryLang option').count(),34)
  await p.selectOption('#queryLang',{label:'德语'})
  await p.fill('#kw','Robotik')
  await p.evaluate(()=>window.open=(url)=>window.testURL=url)
  await p.click('[data-a=web]')
  const query=await p.evaluate(()=>new URL(window.testURL).searchParams.get('q'))
  assert(query.includes('Robotik')&&query.includes('Doktorand'))
  for(const s of [1,2])await p.locator('.discovery:has(a[href^="https://ror.org/"]) summary').nth(s-1).click()
  assert.equal(await p.locator('.discovery:has(a[href^="https://ror.org/"]) details').first().locator('div').count(),35)
  assert(await p.locator('.discovery a[href^="https://ror.org/"]').count()>0)
  for(const width of [1280,375]){
   await p.setViewportSize({width,height:920})
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  await p.goto((process.env.RADAR_URL||'http://localhost:3000')+'/#home')
  await p.waitForSelector('#q')
  for(const q of ['theoretical physics','理论物理','teoretisk fysik','theoretische physik']){
   await p.fill('#q',q)
   assert(await p.evaluate(()=>filtered.some(r=>/teoretisk fysik/i.test(r.title))),q)
  }
  console.log('34 languages, official directory, mobile and translated topics passed')
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})()
