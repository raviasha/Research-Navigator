
'use strict'
const data={"caps":[{"A":18,"B":19,"n":20,"better":2,"worse":1,"same":17,"delta":5,"cap":128,"status":"admitted","origin":"Project","id":"b0d7ff8421","low":"20.3","high":"27.3"},{"A":19,"B":18,"n":20,"better":1,"worse":2,"same":17,"delta":-5,"cap":64,"status":"withheld","origin":"Project","id":"5d9e9b689f","low":"14.0","high":"22.0"}],"ranking":[{"id":"H2","score":57.5,"rank":1},{"id":"H1","score":53.75,"rank":2},{"id":"H3","score":41.25,"rank":3}],"signed":true,"checks":[{"check":"P1-01","status":"passed","run_id":"383cff9172ff494b8d46128c30095d2d","note":"Approved test translations reproduced the scoped conflict, missing cap and separate observations. The paper workflow correctly retains an empty rule list.","project":"blocked"},{"check":"P1-02","status":"passed","run_id":"acfb6126c7054b4683d0604c5dd537f8","note":"All three public searches ranked the target first. Verified the five exact citations, the unchanged retrieval after correction, the unsupported-query abstention and the offline citation and exclusion path.","project":"blocked"},{"check":"P1-03","status":"blocked","run_id":"1ec981b2c4b840d794117f0618022ad4","note":"Identity and mismatch exercised. The independent observer missed a denial control and process activity. A loss-checked private run remains necessary.","project":"blocked"},{"check":"P1-04","status":"passed","run_id":"3744484353dd4d2a9402aed0c8c8bbd8","note":"The latest three distinct call IDs bind the same candidate. No findings, warnings or blockers. The controlled malformed response blocked completion and the retry succeeded.","project":"passed"},{"check":"P1-05","status":"blocked","run_id":"140d1bc5029a4af1bf4a7995af875254","note":"Three routes and a reversible assignment were observed. The independent offline observer missed control or process events. No zero-egress attestation.","project":"blocked"},{"check":"P1-06","status":"blocked","run_id":"31f0c39e783e49968730abd9872ecec5","note":"All 94 calls and 24 individual comparisons are preserved. The two roles used AI assistance. Two independent human assessments and reconciliation are outstanding.","project":"blocked"}],"date":"2026-12-18","audit":[["coherence","supported","7f04d1aee4"],["style","pass","a6b56abc2a"],["topology","pass","585177e3f3"]],"candidate":"94d48481a1c9","model":"gpt-4.1-2025-04-14","benchmark":[94,94,"0.8086","329.2"],"passage":{"rank":1,"score":15.584867141021562,"id":"p-2e75cc586c056b20ec9f","locator":"p. 27 · chars 0–1394"}}
const $=id=>document.getElementById(id)
const chapters=['Create','Verify','Workflow','Evidence','Pilot','Shortlist','Benchmark','Deliverables']
for(const [button,panel] of [['later','stability'],['caption','precision']]){
 $(button).onclick=()=>{
  $(panel).hidden=!$(panel).hidden
  $(button).setAttribute('aria-expanded',String(!$(panel).hidden))
 }
}
let current=0
const menus=chapters.map((name,i)=>{
 const button=document.createElement('button')
 button.innerHTML='<span>0'+(i+1)+'</span>'+name
 button.onclick=()=>show(i)
 document.querySelector('nav').append(button)
 return button
})
function show(n,focus=true){
 current=Math.max(0,Math.min(7,n))
 menus.forEach((btn,i)=>{
   $('page'+i).hidden=current!==i
   if(i===current)btn.setAttribute('aria-current','step')
   else btn.removeAttribute('aria-current')
 })
 $('prev').disabled=!current
 $('next').textContent=current===7?'Restart ↺':chapters[current+1]+' →'
 $('progress').textContent='0'+(current+1)+' / 08'
 if(focus){
  const title=$('page'+current).querySelector('h1,h2')
  title.tabIndex=-1; title.focus({preventScroll:true});window.scrollTo(0,0)
 }
}
$('prev').onclick=()=>show(current-1)
$('next').onclick=()=>show((current+1)%8)
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return
 const move={ArrowLeft:current-1,ArrowRight:current+1,Home:0,End:7}
 if(Object.hasOwn(move,e.key)){e.preventDefault();show(move[e.key])}
})
$('reveal').onclick=()=>{
 $('proof').hidden=!$('proof').hidden
 $('reveal').setAttribute('aria-expanded',String(!$('proof').hidden))
 $('reveal').textContent=$('proof').hidden?'Inspect Wu et al. · Table 9 ↓':'Hide table finding ↑'
}
const p=data.passage
$('locator').textContent='Targeted BM25 query · rank '+p.rank+' · score '+p.score.toFixed(2)+' · '+p.locator
$('snapshot').textContent='Frozen candidate '+data.candidate+'… · All three calls shared OpenAI '+data.model+'.'
for(const [task,verdict,id] of data.audit){
 const el=document.createElement('div');el.className='line'
 el.innerHTML='<div><span></span><small></small></div><strong></strong>'
 el.querySelector('span').textContent=({coherence:'Mechanistic Coherence Judge',style:'Forensic Style Scrubber',topology:'Topological Graph Auditor'})[task]
 el.querySelector('small').textContent='Call '+id+'…'
 el.querySelector('strong').textContent=verdict
 $('calls').append(el)
}
function bar(label,value,total,gray=false){
 return '<div class="row"><span>'+label+'</span><b>'+value+'/'+total+'</b></div><div class="blocks '+(gray?'gray':'')+'" style="--n:'+total+'" aria-hidden="true">'+Array.from({length:total},(_,i)=>'<i class="'+(i<value?'on':'')+'"></i>').join('')+'</div>'
}
function buttons(names,fn){
 names.forEach((id,i)=>$(id).onclick=()=>{
  names.forEach(k=>$(k).setAttribute('aria-pressed',String(k===id)))
  fn(i)
 })
 $(names[0]).click()
}
buttons(['bigcap','smallcap'],i=>{
 const m=data.caps[i]
 $('pilot').innerHTML='<div class="tag">Session Recall@5 · '+m.cap+' words</div><div class="big '+(i?'bad':'')+'">'+(m.delta<0?'−':'+')+Math.abs(m.delta)+' points</div><p class="sub">'+m.better+' improved · '+m.worse+' declined · '+m.same+' unchanged</p><div class="gap">'+bar('User only',m.A,20,true)+bar('User + assistant',m.B,20)+'</div><p class="note" id="timing"></p>'
 $('timing').textContent=m.origin+' run '+m.id+'… · Timing '+m.status+'. Five repeats projected '+m.low+'–'+m.high+' ms per eligible paired pass. This is a planning range.'
})
$('recorded').textContent=data.ranking.map(h=>h.id+' '+h.score.toFixed(2)).join(' · ')
$('decision').textContent=data.caps.map(m=>m.cap+' words · Timing '+m.status).join('  /  ')
const increment=data.ranking.find(h=>h.id==='H2').score-50
buttons(['actual','base','credit','margin'],i=>{
 const v=[increment,0,7.5,3.75][i]
 $('gradeTitle').textContent=i?'Hypothetical points':'Recorded points · Illustrative rubric'
 $('points').textContent=v?v.toFixed(2):'?'
 $('sum').textContent=(50+v).toFixed(2)
 const lines=[['H1 · Conditional date filters',53.75],['H2 · Include replies',50+v],['H3 · Add user facts',41.25]].sort((x,y)=>y[1]-x[1])
 $('scores').innerHTML=lines.map(([name,val])=>'<div class="row grade">'+name+'<b>'+val.toFixed(2)+'</b></div><div class="bar"><i class="'+(name.startsWith('H2')?'focus':'')+'" style="width:'+val+'%"></i></div>').join('')+'<p class="note">'+[v?'Recorded · Timing added '+v.toFixed(2)+' feasibility points to H2. The change in retrieval earned no credit.':'Recorded · No timing credit has been applied to this baseline.','Hypothetical · H1 would lead by 3.75 points with no timing credit.','Hypothetical · Rating 2 and indirect evidence (0.5) add 7.50 points.','Hypothetical · H1 and H2 would tie. Rating 1 and indirect evidence (0.5) add 3.75 points.'][i]+'</p>'
})
$('coverage').innerHTML=bar('Single prompt',4,16,true)+bar('Combined proposal',7,16)
const [done,total,cost,secs]=data.benchmark
$('expense').textContent=done+'/'+total+' calls completed · US$'+cost+' estimated · '+secs+' s recorded · Human time unmeasured.'
$('date').textContent=data.date
$('buildCount').textContent=data.checks.filter(c=>c.status==='passed').length+'/6 build checks passed'
$('gateState').textContent=data.signed?'Gate C · Signed recommendation':'Gate C · Unsigned recommendation'
if(data.checks.every(c=>c.project))$('projectCount').textContent=data.checks.filter(c=>c.project==='passed').length+'/6 current project checks passed'
else $('projectCount').hidden=true
data.checks.forEach((c,i)=>{
 const box=document.createElement('details')
 box.innerHTML='<summary><span class="status"></span><span class="mono"></span> &nbsp;<b></b></summary><p></p><p><code></code></p>'
 box.querySelector('.status').textContent=c.status
 if(c.status==='passed')box.querySelector('.status').classList.add('passed')
 box.querySelector('.mono').textContent=c.check
 box.querySelector('b').textContent=['Scoped logic','Paper retrieval','Citation checks','Live judgements','Model routing','Comparison'][i]
 box.querySelector('p').textContent=(c.project?'Current project · '+c.project+'. Build exercise · ':'')+c.note
 box.querySelector('code').textContent='Run '+c.run_id
 $('register').append(box)
})
show(0,false)
