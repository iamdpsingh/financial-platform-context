from pathlib import Path
import concurrent.futures,subprocess,os,json,time,re
root=Path.cwd();out=Path('/tmp/antigravity-audit');modules={'advanced-rag-system':'advanced_rag_system','autonomous-research-ai-system':'autonomous_research_ai_system','self-improving-ai-trading-agent':'self_improving_trading_agent'}
def check(item):
 slug,version=item;folder=root/slug;dest=out/slug/version;dest.mkdir(parents=True,exist_ok=True);env={**os.environ,'UV_PROJECT_ENVIRONMENT':str(dest/'environment'),'UV_PYTHON':version,'COVERAGE_FILE':str(dest/'coverage.sqlite'),'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
 head=subprocess.check_output(['git','-C',str(folder),'rev-parse','HEAD'],text=True).strip();checks=[]
 steps=[('sync',['uv','sync','--locked','--python',version]),('lint',['uv','run','ruff','check','.']),('format',['uv','run','ruff','format','--check','.']),('tests',['uv','run','pytest','-q','--cov='+modules[slug],'--cov-report=term-missing','--cov-fail-under=90']),('smoke',['uv','run','python','scripts/smoke.py']),('benchmark',['uv','run','python','scripts/benchmark.py']),('audit',['uv','run','pip-audit','--skip-editable','--format','json']),('build',['uv','build','--out-dir',str(dest/'build')])]
 for name,cmd in steps:
  start=time.monotonic()
  try:r=subprocess.run(cmd,cwd=folder,env=env,capture_output=True,text=True,timeout=240);code,stdout,stderr=r.returncode,r.stdout,r.stderr
  except subprocess.TimeoutExpired:code,stdout,stderr=124,'','240-second check timeout'
  (dest/(name+'.stdout.txt')).write_text(stdout);(dest/(name+'.stderr.txt')).write_text(stderr);checks.append({'name':name,'command':cmd,'exit_code':code,'seconds':time.monotonic()-start})
  if name=='sync' and code:break
 report={'slug':slug,'source':head,'python':version,'checks':checks,'passed':all(c['exit_code']==0 for c in checks)};(dest/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(slug,version,[(c['name'],c['exit_code']) for c in checks if c['exit_code']],flush=True);return report
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(check,[(s,v) for s in modules for v in ['3.12','3.13']]))
(out/'standalone-summary.json').write_text(json.dumps(results,indent=2)+'\n')
