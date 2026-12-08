// Development-only reference capture; never reads stored browser profiles.
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs/promises');
const path = require('node:path');
(async () => {
 const output=path.resolve(process.env.REFERENCE_OUTPUT || path.join(__dirname,'../docs/references')); await fs.mkdir(output,{recursive:true});
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']});
 const base=process.env.WEBSITE_REFERENCE_URL || 'http://127.0.0.1:3100';
 const manifest=[];
 const q='regulation=R23&university=JNTUGV&branch=CSE&year=1&semester=1';
 const routes=[['home','/'],['branches','/branches?'+q],['years','/years?'+q],['semesters','/semesters?'+q],['subjects','/subjects?'+q],['units','/units?'+q+'&subject=Linear%20Algebra%20and%20Calculus'],['materials-unauthorized','/subject-pdfs?subject=Linear%20Algebra%20and%20Calculus'],['login','/login'],['signup','/signup'],['forgot-password','/forgot-password'],['reset-missing-link','/reset-password'],['404','/missing-reference-page']];
 for(const width of [360,390,430]) {
  const context=await browser.newContext({viewport:{width,height:844},deviceScaleFactor:1});
  const page=await context.newPage();
  async function capture(name){
   await page.screenshot({path:path.join(output,`${width}-${name}.png`),fullPage:true,animations:'disabled'});
   const styles=await page.evaluate(()=>Array.from(document.querySelectorAll('h1,h2,nav,main,input,button,.custom-card,.chatbot-container')).slice(0,40).map(el=>{const s=getComputedStyle(el),r=el.getBoundingClientRect();return {tag:el.tagName,class:el.className,text:el.textContent.trim().slice(0,80),width:r.width,height:r.height,font:s.font,fontFamily:s.fontFamily,color:s.color,background:s.background,border:s.border,borderRadius:s.borderRadius,padding:s.padding};}));
   manifest.push({name,width,height:844,url:page.url(),authenticated:false,verification:'Rendered capture only; client hydration and named interaction outcome require review',file:`${width}-${name}.png`,styles});
  }
  for(const [name,url] of routes){await page.goto(base+url,{waitUntil:'networkidle'});await capture(name);}
  await page.goto(base,{waitUntil:'networkidle'});
  await page.getByRole('button',{name:'Toggle menu'}).click();await capture('home-menu');
  await page.getByRole('button',{name:'Toggle menu'}).click();
  await page.getByText('R23',{exact:true}).first().click();await capture('home-selected');
  if(await page.getByRole('button',{name:'Open Chitti AI Assistant'}).count()) { await page.getByRole('button',{name:'Open Chitti AI Assistant'}).click();await capture('chitti-general');
  await page.getByRole('tab',{name:'My Documents'}).click();await capture('chitti-documents-signed-out');
  await page.getByRole('tab',{name:'Digital Library',exact:true}).click();await capture('chitti-library'); } else { manifest.push({width,state:'chitti',status:'blocked',reason:'Launcher unavailable in rendered website'}); }
  await page.goto(base+'/units?'+q+'&subject=Linear%20Algebra%20and%20Calculus',{waitUntil:'networkidle'});
  await page.getByRole('button',{name:'View All Subjects',exact:true}).click();await capture('subject-search-attempt');
  if(await page.getByPlaceholder('Search subjects...').count()){await page.getByPlaceholder('Search subjects...').fill('zzzz-not-found');await capture('subject-search-empty');} else {manifest.push({width,state:'subject-search',status:'blocked',reason:'Website client did not activate the dialog'});}
  await page.goto(base+'/subjects?regulation=missing&university=missing&branch=CSE&year=1&semester=1',{waitUntil:'networkidle'});await capture('subjects-empty');
  await fs.writeFile(path.join(output,'manifest.json'),JSON.stringify(manifest,null,2)); await context.close();
 }
 await fs.writeFile(path.join(output,'manifest.json'),JSON.stringify(manifest,null,2));
 await browser.close();console.log(`Captured ${manifest.length} real website states; authenticated states pending.`);
})().catch(e=>{console.error(e);process.exit(1);});
