const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright');
const {AxeBuilder}=require('@axe-core/playwright');
(async()=>{
 const args=process.argv.slice(2);const info=JSON.parse(fs.readFileSync(args[args.indexOf('--info')+1],'utf8'));const origin=new URL(info.url);if(origin.hostname!=='127.0.0.1'||origin.protocol!=='http:')throw Error('Loopback QA only');
 const out=path.resolve(args[args.indexOf('--output')+1]);fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true});const report={browser:browser.version(),fixtures:'Original synthetic UI data; no credentials in report',viewports:[]};
 for(const [label,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
  const context=await browser.newContext({viewport:{width,height},httpCredentials:{username:info.username,password:info.token},bypassCSP:true});
  const page=await context.newPage();let pageErrors=[];page.on('pageerror',e=>pageErrors.push(e.message));
  await page.goto(info.url,{waitUntil:'networkidle'});
  if(await page.locator('h1').textContent()!=='Intelligence Command Centre')throw Error('missing heading');
  if(await page.locator('tbody tr').count()!==6)throw Error('missing visible components');
  await page.keyboard.press('Tab');if(await page.locator(':focus').textContent()!=='Skip to component overview')throw Error('skip link unreachable');
  await page.keyboard.press('Enter');if(await page.locator(':focus').getAttribute('id')!=='overview')throw Error('skip target not focused');
  const region=page.locator('.table-wrapper');await region.focus();await page.keyboard.press('ArrowDown');await page.waitForTimeout(150);if(await region.evaluate(el=>el.scrollHeight>el.clientHeight && el.scrollTop<=0))throw Error('keyboard region scroll failed');await region.evaluate(el=>el.scrollTop=0);
  const summary=page.locator('summary').first();await summary.focus();await page.keyboard.press('Enter');if(!await page.locator('details').first().getAttribute('open').then(v=>v!==null))throw Error('keyboard details failed');
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth);if(overflow)throw Error(label+' viewport overflow');
  await page.screenshot({path:path.join(out,label+'.png'),fullPage:true});
  const axe=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
  if(axe.violations.length)throw Error(JSON.stringify(axe.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))));
  if(pageErrors.length)throw Error(JSON.stringify(pageErrors));
  report.viewports.push({label,width,height,axe_violations:0,axe_incomplete:axe.incomplete.length,keyboard_skip_details_region_scroll:'passed',viewport_overflow:false,script_errors:pageErrors});
  await context.close();
 }
 // Separate production-CSP context: no bypass, page remains usable without any application JS.
 const context=await browser.newContext({viewport:{width:1280,height:900},httpCredentials:{username:info.username,password:info.token}});const page=await context.newPage();
 await page.goto(info.url,{waitUntil:'networkidle'});if(await page.locator('tbody tr').count()!==6)throw Error('production CSP broke rendering');report.enforced_csp_render='passed';await context.close();
 await browser.close();
 report.limitations='Axe and keyboard/browser checks do not replace disabled-user or screen-reader testing. CSP bypass was used only to inject axe, with a separate enforced-CSP rendering check.';
 fs.writeFileSync(path.join(out,'../browser-results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
})().catch(error=>{console.error(error);process.exit(1)});
