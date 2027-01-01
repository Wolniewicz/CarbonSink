const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:process.env.CI?'chromium':'msedge'})
 try{
 const page=await browser.newPage()
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto(require('node:url').pathToFileURL(require('node:path').resolve('dashboard.html')).href)
 for(const width of [1280,375,320]){
 await page.setViewportSize({width,height:850})
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
 await page.click('#pause')
 for(const control of ['A','B']){
 await page.selectOption('#control',control)
 for(const mode of ['blank','effect','fault','wet','low']){
 await page.selectOption('#mode',mode)
 const invalid=['fault','wet','low'].includes(mode)
 assert.equal((await page.textContent('#delta')).includes('—'),invalid)
 const [download]=await Promise.all([page.waitForEvent('download'),page.click('#download')])
 const lines=require('node:fs').readFileSync(await download.path(),'utf8').split('\r\n')
 assert.equal(lines.length,451)
 const fields=lines.at(-1).split(',')
 assert.equal(fields.length,21)
 assert.equal(fields[12]==='',invalid)
 assert.equal(fields[20],control)
 if(!invalid)assert.equal(+fields[12],(fields[6]-fields[7])*(control==='A'?1:-1))
 }
 }
 assert.deepEqual(errors,[])
 console.log('Passed three widths, both assignments and five scenarios')
 }finally{await browser.close()}
})()
