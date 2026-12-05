import json,tempfile,sqlite3
from pathlib import Path
from advanced_rag_system.security import RAGDatabase,verify_audit_chain
root=Path(tempfile.mkdtemp()); db=RAGDatabase(root/'live')
with db.transaction() as c:db.append_audit(c,actor='admin',action='original',detail={})
db.backup(root/'backup')
with sqlite3.connect(root/'backup/rag.db.bak') as c:c.execute("UPDATE audit_events SET action='tampered'")
with db.transaction() as c:db.append_audit(c,actor='admin',action='newer_good_event',detail={})
before=verify_audit_chain(db)
r=db.restore(root/'backup')
with db.transaction() as c:actions=[x[0] for x in c.execute('SELECT action FROM audit_events ORDER BY seq')]
print(json.dumps({'before':before,'restore_result':r,'after':verify_audit_chain(db),'live_actions_after_restore':actions},indent=2))
