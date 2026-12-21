const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium'})
 try{
  const p=await b.newPage({viewport:{width:1400,height:1000}})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.setDefaultTimeout(6500)
  await p.goto('http://localhost:3000/',{waitUntil:'networkidle'})
  assert(await p.isDisabled('#topic'))
  const verifyCards=async()=>assert.deepEqual(await p.evaluate(()=>{
   const bad=[]
   for(const card of document.querySelectorAll('.opportunity')){
    const r=all.find(x=>x.id===card.dataset.id)
    const content=card.innerText
    if(![...r.areas,...r.topics,kinds[r.kind],r.degree,r.channel,r.source,posting(r),cutoff(r),r.length].every(x=>content.includes(x)))bad.push(r.id)
   }
   return bad
  }),[])
  await verifyCards()
  await p.selectOption('#area','物理学')
  assert(await p.isEnabled('#topic'))
  assert.equal(await p.locator('#topic option[value="电气工程"]').count(),0)
  assert(await p.locator('#topic option[value="量子纠错"]').count())
  await p.click('.directions .expand')
  assert.equal(await p.locator('.directions [data-topic]').count(),await p.locator('#topic option').count())
  await p.click('.directions [data-topic="量子纠错"]')
  assert.equal(await p.inputValue('#topic'),'量子纠错')
  assert(await p.evaluate(()=>filtered.length&&filtered.every(x=>x.byArea.get('物理学')?.has('量子纠错'))))
  await p.locator('.opportunity .topic-link[data-topic="量子计算"]').first().click()
  assert.equal(await p.inputValue('#area'),'计算机科学')
  assert.equal(await p.inputValue('#topic'),'量子计算')
  await p.selectOption('#area','人工智能')
  assert.equal(await p.inputValue('#topic'),'')
  await p.selectOption('#topic','机器学习')
  const counted=()=>p.evaluate(()=>[filtered.length,Number(document.querySelector('.directions [aria-pressed=true] small').textContent)])
  const [n,count]=await counted()
  assert(n>0&&n===count)
  await p.fill('#q','zzzzzzzzzz')
  assert.deepEqual(await counted(),[0,0])
  await p.fill('#q','')
  assert.deepEqual(await counted(),[n,n])
  await p.click('[data-a=rows]')
  await verifyCards()
  for(const width of [1440,1150,1024,900,768,700,680,390,360,320]){
   await p.setViewportSize({width,height:950})
   for(const view of ['rows','grid']){
    await p.click('[data-a='+view+']')
    const overflow=await p.evaluate(()=>[document.documentElement,...document.querySelectorAll('.opportunity,#filters,.hierarchy')].filter(x=>x.scrollWidth>x.clientWidth+2).map(x=>[x.className,x.scrollWidth,x.clientWidth]))
    assert.deepEqual(overflow,[],view+' at '+width+': '+JSON.stringify(overflow))
   }
  }
  await p.click('.bar [data-a=reset]')
  assert(await p.isDisabled('#topic'))
  assert.equal(await p.inputValue('#area'),'')
  await p.click('[data-section=all]')
  const report=await p.evaluate(()=>{
   const bad=[]
   const areas=[...document.querySelector('#area').options].map(o=>o.value).filter(Boolean)
   const owners=new Map(Object.values(mapping).map(o=>[o.cn,o.area]))
   for(const r of all)for(const t of r.topics)if(!r.byArea.get(owners.get(t))?.has(t))bad.push(t)
   for(const a of areas){
    filters.area=a
    results()
    const shown=[...document.querySelector('#topic').options].map(o=>o.value).filter(Boolean)
    const expected=new Set(all.filter(r=>r.areas.includes(a)).flatMap(r=>r.topics.filter(t=>owners.get(t)===a)))
    if(shown.some(t=>!expected.has(t))||shown.length!==expected.size)bad.push(a)
   }
   return {records:all.length,topics:new Set(all.flatMap(r=>r.topics)).size,areas:new Set(all.filter(r=>!r.program).flatMap(r=>r.areas)).size,missing:all.filter(r=>!r.program&&!r.topics.length).length,bad}
  })
  console.log(report)
  assert.deepEqual(report.bad,[])
  assert.deepEqual(errors,[])
  console.log('All discipline and card tests passed')
 }finally{await b.close()}
})()
