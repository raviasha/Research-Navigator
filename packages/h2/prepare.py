from pathlib import Path
import hashlib,json,re,collections
ROOT=Path(__file__).resolve().parent
raw=ROOT/'raw.json'
digest=hashlib.sha256(raw.read_bytes()).hexdigest()
assert digest=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
ds=json.loads(raw.read_text())
group=[r for r in ds if r['question_type']=='single-session-assistant' and not r['question_id'].endswith('_abs')]
def terms(s):return re.findall('[a-z0-9]+',s.lower())
qualified=[]; skipped={}
for x in group:
 h=x['haystack_sessions'];ids=x['haystack_session_ids']; gold=x['answer_session_ids']; qid=x['question_id']
 if len(set(ids))!=len(ids): skipped[qid]='Repeated ID'
 elif len(gold)!=1 or gold[0] not in ids or len(ids)!=len(h):skipped[qid]='Invalid reference'
 elif any(not all(any(t['role']==r and terms(t['content']) for t in conv) for r in ['assistant','user']) for conv in h):skipped[qid]='Incomplete speaker coverage'
 elif len(ids)<6 or not terms(x['question']):skipped[qid]='Insufficient text'
 else:qualified.append(x)
qualified.sort(key=lambda x:hashlib.sha256(('RN-v1|'+x['question_id']).encode()).hexdigest())
data=[]; full=len(qualified)
for x in qualified[:20]:
 d={}
 def encode(ws):return [d.setdefault(w,len(d)+1) for w in ws]
 def role(conv,r):return encode(terms(' '.join(t['content'] for t in conv if t['role']==r))[:256])
 q=encode(terms(x['question']));docs=[]
 for sid,conv in zip(x['haystack_session_ids'],x['haystack_sessions']):
  docs.append([hashlib.sha256(sid.encode()).hexdigest()[:12],role(conv,'user'),role(conv,'assistant')])
 assert len(set(z[0] for z in docs))==len(docs)
 data.append({'id':x['question_id'],'q':q,'docs':docs,'gold':hashlib.sha256(x['answer_session_ids'][0].encode()).hexdigest()[:12]})
out={'sample':data,'all':len(group),'eligible':full,'excluded':skipped,'source':digest,'rev':'98d7416c24c778c2fee6e6f3006e7a073259d48f','size':sum(len(x['haystack_sessions']) for x in qualified),'pilotSize':sum(len(r['docs']) for r in data),'split':'RN-v1','sha':hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()}
(ROOT/'data.json').write_text(json.dumps(out,separators=(',',':')))
print({k:v for k,v in out.items() if k!='sample'},'bytes',(ROOT/'data.json').stat().st_size)
print('IDs',[x['id'] for x in data])
print('shared reference IDs',len(set(x['answer_session_ids'][0] for x in qualified[:20])&set(x['answer_session_ids'][0] for x in qualified[20:])))
