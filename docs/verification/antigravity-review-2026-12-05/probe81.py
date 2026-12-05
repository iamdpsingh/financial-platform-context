import json,tempfile,copy,sqlite3
from pathlib import Path
from datetime import datetime
import numpy as np
from fastapi.testclient import TestClient
from self_improving_trading_agent.api import create_app
from self_improving_trading_agent.data import generate_regime_bars,CausalMarketDataset
from self_improving_trading_agent.security import AgentDatabase,AuthStore
root=Path(tempfile.mkdtemp())/'agent'
db=AgentDatabase(root); tokens=AuthStore(root).initialize()
c=TestClient(create_app(str(root)))
bars=generate_regime_bars(count=260,seed=7)
h={'Authorization':'Bearer '+tokens['researcher']}
r=c.post('/v1/loop/run',headers=h,json={'dataset':{'symbol':'MOM','bars':bars},'config':{'experiment_id':'audit','min_sharpe_improvement':.05,'min_dsr':.5}})
s=r.json()
p=c.post('/v1/promote',headers=h,json={'model_id':s['selected_model'],'version':s['selected_version']})
with db.transaction() as conn:
 deployments=[dict(row) for row in conn.execute('SELECT * FROM deployments')]
 artifacts=[json.loads(row[0]) for row in conn.execute('SELECT artifact_json FROM models')]
future=copy.deepcopy(bars)
for b in future:b['available_at']='2099-01-01T00:00:00Z'
a=CausalMarketDataset(symbol='MOM',bars=bars).build_features_and_splits()
b=CausalMarketDataset(symbol='MOM',bars=future).build_features_and_splits()
invalid=[]
for row in bars:
 try:datetime.fromisoformat(row['timestamp'].replace('Z','+00:00'))
 except ValueError:invalid.append(row['timestamp'])
print(json.dumps({'loop_status':r.status_code,'researcher_auto_promoted':s['promoted'],'direct_promote_status':p.status_code,'deployment_count':len(deployments),'deployment_actor':deployments[0]['actor'] if deployments else None,'artifact':artifacts,'future_availability_accepted':True,'features_unchanged':bool(np.array_equal(a['x_train'],b['x_train'])),'invalid_generated_dates':invalid},indent=2))
