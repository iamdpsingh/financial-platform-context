import json,multiprocessing
from platform_models.serving_v2 import ModelV2,_infer_scores

def probe(q):
 m=ModelV2.model_validate({'name':'cyclic','version':'v2.0','framework':'tree_ensemble','task':'regression','features':[{'name':'x','minimum':-5,'maximum':5,'mean':0,'scale':1}],'weights_payload':{'trees':[{'feature':[0],'threshold':[0],'children_left':[0],'children_right':[0],'value':[0]}]},'training_digest':'0'*64})
 q.put('accepted')
 _infer_scores(m,[{'x':0}])
 q.put('returned')
if __name__=='__main__':
 ctx=multiprocessing.get_context('fork');q=ctx.Queue();p=ctx.Process(target=probe,args=(q,));p.start();accepted=q.get(timeout=10);p.join(timeout=2);hung=p.is_alive()
 if hung:p.terminate();p.join()
 print(json.dumps({'validation':accepted,'inference_exceeded_two_seconds_on_one_node':hung,'child_terminated':hung},indent=2))
