// Rasterize the existing product SVG; no generated replacement artwork.
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs=require('node:fs/promises');
const path=require('node:path');
(async()=>{
 const svg=await fs.readFile(path.resolve(__dirname,'../../Digital-Library/public/universityIcon.svg'),'utf8');
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{const page=await browser.newPage({viewport:{width:1024,height:1024},deviceScaleFactor:1});
 await page.setContent(`<html><style>body{margin:0;background:#000611;display:grid;place-items:center;width:1024px;height:1024px;color:#22d3ee}svg{width:720px;height:720px;fill:#22d3ee}svg text{fill:#a5f3fc}</style><body>${svg}</body></html>`);
 await page.screenshot({path:path.resolve(__dirname,'../assets/logos/app-icon.png')});
 }finally{await browser.close();}
})();
