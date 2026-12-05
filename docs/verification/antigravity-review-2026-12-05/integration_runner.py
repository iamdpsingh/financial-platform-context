import concurrent.futures,subprocess,os,json
from pathlib import Path
root=Path('/Volumes/Work/Data Engineer Projects/YANTRIKA/Fintech - Components/financial-platform-context');out=Path('/tmp/antigravity-audit')
jobs={'platform':['components/intelligence-command-centre/.venv/bin/python','components/intelligence-command-centre/scripts/integration_platform.py','--workspace','components'],'market-maker':['python3','tools/integration_market_maker.py'],'learned':['python3','tools/integration_learned_components.py']}
def run(item):
 name,args=item
 try:
  p=subprocess.run(args,cwd=root,capture_output=True,text=True,timeout=240,env={**os.environ,'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
  (out/(name+'-integration.stdout.txt')).write_text(p.stdout);(out/(name+'-integration.stderr.txt')).write_text(p.stderr)
  return {'name':name,'exit_code':p.returncode}
 except subprocess.TimeoutExpired:return {'name':name,'timed_out':True}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,jobs.items()))
(out/'integration-summary.json').write_text(json.dumps(results,indent=2));print(results)
