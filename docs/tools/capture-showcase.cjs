// Documentation capture only: fresh anonymous browser, no stored profile or inference.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs=require('node:fs/promises');const path=require('node:path');
(async()=>{
 const out=path.resolve(__dirname,'../assets');const base='https://digital-library-x8wa.vercel.app';
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']});
 const context=await browser.newContext({viewport:{width:1440,height:1000},deviceScaleFactor:1});
 const page=await context.newPage();page.setDefaultTimeout(20000);
 const q='regulation=R23&university=JNTUGV&branch=CSE&year=1&semester=1';const manifest=[];
 async function snap(file,label){
  await page.screenshot({path:path.join(out,file),type:'jpeg',quality:85,animations:'disabled'});
  manifest.push({file,label,url:page.url(),viewport:{width:1440,height:1000},capturedAt:new Date().toISOString(),authenticated:false,inferenceRequested:false});
  console.log('Captured',file);
 }
 try{
  for(const [name,url,label] of [['web-home','/','Homepage'],['web-branches','/branches?'+q,'Branch navigation'],['web-semesters','/semesters?'+q,'Semester navigation'],['web-subjects','/subjects?'+q,'Academic subject discovery'],['web-units','/units?'+q+'&subject=Linear%20Algebra%20and%20Calculus','Syllabus unit details']]){
   await page.goto(base+url,{waitUntil:'networkidle'});await page.locator('h1').first().waitFor();await snap(name+'.jpg',label);
  }
  await page.getByRole('button',{name:'View All Subjects',exact:true}).click();
  await page.getByPlaceholder('Search subjects...').fill('math');await snap('web-search.jpg','Subject search: math');
  await page.goto(base,{waitUntil:'networkidle'});
  await page.getByRole('button',{name:'Open Chitti AI Assistant'}).click();
  await page.getByRole('tab',{name:'General',exact:true}).waitFor();await snap('web-chitti-general.jpg','General mode, initial state');
  await page.getByRole('tab',{name:'Digital Library',exact:true}).click();await snap('web-chitti-library.jpg','Digital Library mode, initial state');
 }finally{
  await fs.writeFile(path.join(out,'capture-manifest.json'),JSON.stringify(manifest,null,2)+'\n');await browser.close();
 }
})().catch(e=>{console.error(e.message);process.exitCode=1;});
