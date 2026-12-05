from pathlib import Path
import os
root=Path('/Volumes/Work/Data Engineer Projects/YANTRIKA/Fintech - Components/financial-platform-context/components/intelligence-command-centre')
out=Path('/tmp/antigravity-audit/browser');out.mkdir(exist_ok=True)
js=(root/'scripts/browser_check.cjs').read_text()
js=js.replace("require('playwright')", "require(process.cwd()+'/node_modules/playwright')").replace("require('@axe-core/playwright')", "require(process.cwd()+'/node_modules/@axe-core/playwright')")
extra='''
 report.terminal=[];
 for(const [label,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
  const c=await browser.newContext({viewport:{width,height},httpCredentials:{username:info.username,password:info.token},bypassCSP:true});
  const p=await c.newPage();await p.goto(info.url+'/terminal',{waitUntil:'networkidle'});
  if(await p.locator('h1').textContent()!=='Multi-Domain Terminal')throw Error('terminal missing');
  const overflow=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
  const axe=await new AxeBuilder({page:p}).withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
  await p.screenshot({path:path.join(out,'terminal-'+label+'.png'),fullPage:true});
  report.terminal.push({label,overflow,axe_violations:axe.violations.map(x=>x.id)});await c.close();
 }
'''
js=js.replace(' await browser.close();',extra+' await browser.close();')
jsfile=out/'browser_check.cjs';jsfile.write_text(js)
py=(root/'scripts/browser_qa.py').read_text().replace('"scripts/browser_check.cjs"',repr(str(jsfile))).replace('"docs/images"',repr(str(out/'images')))
os.chdir(root)
exec(compile(py,str(root/'scripts/browser_qa.py'),'exec'))
