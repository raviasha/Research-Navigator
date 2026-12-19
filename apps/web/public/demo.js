
'use strict'
const data={"caps":[{"A":18,"B":19,"n":20,"better":2,"worse":1,"same":17,"delta":5,"cap":128,"status":"admitted","origin":"Project","id":"b0d7ff8421","low":"20.3","high":"27.3"},{"A":19,"B":18,"n":20,"better":1,"worse":2,"same":17,"delta":-5,"cap":64,"status":"withheld","origin":"Project","id":"5d9e9b689f","low":"14.0","high":"22.0"}],"ranking":[{"id":"H2","score":57.5,"rank":1},{"id":"H1","score":53.75,"rank":2},{"id":"H3","score":41.25,"rank":3}],"signed":true,"checks":[{"check":"P1-01","status":"passed","run_id":"383cff9172ff494b8d46128c30095d2d","note":"Approved test translations reproduced the scoped conflict, missing cap and separate observations. The paper workflow correctly retains an empty rule list.","project":"blocked"},{"check":"P1-02","status":"passed","run_id":"acfb6126c7054b4683d0604c5dd537f8","note":"All three public searches ranked the target first. Verified the five exact citations, the unchanged retrieval after correction, the unsupported-query abstention and the offline citation and exclusion path.","project":"blocked"},{"check":"P1-03","status":"blocked","run_id":"1ec981b2c4b840d794117f0618022ad4","note":"Identity and mismatch exercised. The independent observer missed a denial control and process activity. A loss-checked private run remains necessary.","project":"blocked"},{"check":"P1-04","status":"passed","run_id":"3744484353dd4d2a9402aed0c8c8bbd8","note":"The latest three distinct call IDs bind the same candidate. No findings, warnings or blockers. The controlled malformed response blocked completion and the retry succeeded.","project":"passed"},{"check":"P1-05","status":"blocked","run_id":"140d1bc5029a4af1bf4a7995af875254","note":"Three routes and a reversible assignment were observed. The independent offline observer missed control or process events. No zero-egress attestation.","project":"blocked"},{"check":"P1-06","status":"blocked","run_id":"31f0c39e783e49968730abd9872ecec5","note":"All 94 calls and 24 individual comparisons are preserved. The two roles used AI assistance. Two independent human assessments and reconciliation are outstanding.","project":"blocked"}],"date":"2026-12-18","audit":[["coherence","supported","7f04d1aee4"],["style","pass","a6b56abc2a"],["topology","pass","585177e3f3"]],"candidate":"94d48481a1c9","model":"gpt-4.1-2025-04-14","benchmark":[94,94,"0.8086","329.2"],"passage":{"rank":1,"score":15.584867141021562,"id":"p-2e75cc586c056b20ec9f","locator":"p. 27 · chars 0–1394"}}
const $=id=>document.getElementById(id)
const chapters=['Compare','Create','Verify','Workflow','Evidence','Pilot','Shortlist','Benchmark','Deliverables']
for(const [button,panel] of [['later','stability'],['caption','precision']]){
 $(button).onclick=()=>{
  $(panel).hidden=!$(panel).hidden
  $(button).setAttribute('aria-expanded',String(!$(panel).hidden))
 }
}
const panel=i=>i===0?$('comparison'):$('page'+(i-1))
let current=0
const menus=chapters.map((name,i)=>{
 const button=document.createElement('button')
 button.innerHTML='<span>0'+(i+1)+'</span>'+name
 button.onclick=()=>show(i)
 document.querySelector('nav').append(button)
 return button
})
function show(n,focus=true){
 current=Math.max(0,Math.min(chapters.length-1,n))
 menus.forEach((btn,i)=>{
   panel(i).hidden=current!==i
   if(i===current)btn.setAttribute('aria-current','step')
   else btn.removeAttribute('aria-current')
 })
 $('prev').disabled=!current
 $('next').textContent=current===chapters.length-1?'Restart ↺':chapters[current+1]+' →'
 $('progress').textContent='0'+(current+1)+' / 0'+chapters.length
 if(focus){
  const title=panel(current).querySelector('h1,h2')
  title.tabIndex=-1; title.focus({preventScroll:true});window.scrollTo(0,0)
 }
}
$('prev').onclick=()=>show(current-1)
$('next').onclick=()=>show((current+1)%chapters.length)
document.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return
 const move={ArrowLeft:current-1,ArrowRight:current+1,Home:0,End:chapters.length-1}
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

const historical={"cases":{"A":{"digest":"72354ba28bf048c3edbd9684db5235be94b41e1ca611d2a050db6a26172878af","sources":{"A":"aclanthology.org/W16-6212.pdf","A1":"ceur-ws.org/Vol-1228/tweetlid-0-overview.pdf","A2":"ceur-ws.org/Vol-1228/tweetlid-1-gamallo.pdf","A3":"ceur-ws.org/Vol-1228/tweetlid-6-hurtado.pdf"}},"B":{"digest":"d49557fd13b247257cd17019af1b87107bacae94823eaffd9c1f12a14e81265c","sources":{"B":"aclanthology.org/C18-1230.pdf","B1":"aclanthology.org/D13-1170.pdf","B2":"proceedings.mlr.press/v32/le14.pdf","B3":"arxiv.org/pdf/1709.05074v1"}}},"measurements":{"A":{"reported":"75.6","other_track":"75.3","delta":"2.7","implied":"72.6","prior":"72.600","discrepancy":"3.0","maximum_rounding_gap":"0.15"},"B":{"quoted_baseline":"51.3","reported_method":"35.6","apparent_difference":"15.7","rows":[{"model":"NB","quoted":"59.0","root_error":"59.0","all_error":"32.8","apparent_gain":"23.4","all_gain":"-2.8"},{"model":"SVM","quoted":"59.3","root_error":"59.3","all_error":"35.7","apparent_gain":"23.7","all_gain":"0.1"},{"model":"BiNB","quoted":"58.1","root_error":"58.1","all_error":"29.0","apparent_gain":"22.5","all_gain":"-6.6"},{"model":"VecAvg","quoted":"67.3","root_error":"67.3","all_error":"26.7","apparent_gain":"31.7","all_gain":"-8.9"},{"model":"RNN","quoted":"56.8","root_error":"56.8","all_error":"21.0","apparent_gain":"21.2","all_gain":"-14.6"},{"model":"MV-RNN","quoted":"55.6","root_error":"55.6","all_error":"21.3","apparent_gain":"20.0","all_gain":"-14.3"},{"model":"RNTN","quoted":"54.3","root_error":"54.3","all_error":"19.3","apparent_gain":"18.7","all_gain":"-16.3"}],"reversals":6}},"top_three_target_rank":{"alone":[2,null],"nav":[2,1],"stress_inherits_nav":[2,1]},"matched_single_hits":2,"protocol":"A language, B sentiment. Each original alone vs original with earlier sources (nav + coherence/style/topology) vs same frozen run plus stress and operator arithmetic. Single is a separate matched-reference control. Corrections withheld. Only the language mechanism was fully corroborated by the auditors.","limits":"Selected known errors, one run, operator aware, no clean controls. Pretraining unknown. Sensitivity only, splits may differ. No retraining. Costs in USD. Source paths use HTTPS. Hashes identify private records, not independently verifiable responses.","calls":{"A-alone":{"model":"gpt-6.3-astra","tokens":{"input":11536,"output":874},"cost":0.15032,"prompt_hash":"222d65475589e2dcf35fa24773fac1dae4b50cdec9000046f5363d74781620a7","input_hash":"9dd69cea17295c3b1177a455af355d554d29240e29420955fdc2b06b9da8c1f1","output_hash":"2c62afeef0828c85de8f69907b470d30a787845653a15177bca4c62ff7a5eccf"},"A-nav":{"model":"gpt-6.3-astra","tokens":{"input":19993,"output":980},"cost":0.23913,"prompt_hash":"cd6123b7bd310f9c305209fc75e868c943df9454c65e8e3bc4d990af14a5541f","input_hash":"72354ba28bf048c3edbd9684db5235be94b41e1ca611d2a050db6a26172878af","output_hash":"27316e41414f8346d247bbc25e31d34111846497e10bc02a50de9987b78bb5f9"},"A-coherence":{"model":"gpt-6.3-astra","tokens":{"input":13472,"output":737},"cost":0.1642,"prompt_hash":"fb91fbc54f058b347b7e801e4b0679a3833b86e827d81f400e0fe5d53c739377","input_hash":"b6e6db27307f52af2559417f8371eb8af44218f42c0fb2da42fbb52e2ecdf620","output_hash":"331a508dcb44ee557c5a0ea570508035e5def52ba3bb042220f14bd169fc5562"},"A-style":{"model":"gpt-6.3-astra","tokens":{"input":13447,"output":500},"cost":0.15447,"prompt_hash":"d7313e638977254076ef0ee9a2854495fdd3eb517fd23707f4a53a739a83ea18","input_hash":"b6e6db27307f52af2559417f8371eb8af44218f42c0fb2da42fbb52e2ecdf620","output_hash":"453a374cfea4515a97aeea391cff8ed8e06421befd3b61486c96165ac326f295"},"A-topology":{"model":"gpt-6.3-astra","tokens":{"input":13458,"output":701},"cost":0.16262,"prompt_hash":"6af44127af87af18d7da58f368066fa7b6a921a4258226737e51993b85dcdb83","input_hash":"b6e6db27307f52af2559417f8371eb8af44218f42c0fb2da42fbb52e2ecdf620","output_hash":"cf5acbfc3615cb7e678a47ab686edce0e095767c062d6b73448bf9ded3f246e2"},"A-stress":{"model":"gpt-6.3-astra","tokens":{"input":20107,"output":438},"cost":0.21859,"prompt_hash":"8b9b23551600e3dff7a209e5c3dcfda6a11995054e4a8e25dfee68303afbf691","input_hash":"7d1e615a9fca730a23d5211e974f33a6a53e164433702e4d94c9b9de15eb75d9","output_hash":"2f0fe57632ee90cf682b133fd64f3fa075774f5651e59c60d062898b6dad33f3"},"A-single":{"model":"gpt-6.3-astra","tokens":{"input":19993,"output":930},"cost":0.23713,"prompt_hash":"cd6123b7bd310f9c305209fc75e868c943df9454c65e8e3bc4d990af14a5541f","input_hash":"72354ba28bf048c3edbd9684db5235be94b41e1ca611d2a050db6a26172878af","output_hash":"849febb41f896b6bf10cc0164856781b7950dc77405232184d83b296437d2c21"},"B-alone":{"model":"gpt-6.3-astra","tokens":{"input":13462,"output":1067},"cost":0.1773,"prompt_hash":"222d65475589e2dcf35fa24773fac1dae4b50cdec9000046f5363d74781620a7","input_hash":"ac6fc2a80d31c955098c802dc5e070106284c2fb6db20252971abb61e82c73c3","output_hash":"94811c007ca10519db6563d32e60d28526280b9cb2eefeb58663462204734091"},"B-nav":{"model":"gpt-6.3-astra","tokens":{"input":22984,"output":1196},"cost":0.27768,"prompt_hash":"cd6123b7bd310f9c305209fc75e868c943df9454c65e8e3bc4d990af14a5541f","input_hash":"d49557fd13b247257cd17019af1b87107bacae94823eaffd9c1f12a14e81265c","output_hash":"fa287575ffff19c2501c4c8c50c0d09eb9ab7c85df7bdd5ff13b169777501e79"},"B-coherence":{"model":"gpt-6.3-astra","tokens":{"input":13028,"output":910},"cost":0.16668,"prompt_hash":"fb91fbc54f058b347b7e801e4b0679a3833b86e827d81f400e0fe5d53c739377","input_hash":"83b60ba6034109e25c96dc200d9fac9fe704b0230441da3e20d8ee1828ae5508","output_hash":"dc61d68dd37b79a802dc8b595a65227f1ce5981e129abe9cfc9547fe5a6639c1"},"B-style":{"model":"gpt-6.3-astra","tokens":{"input":13003,"output":539},"cost":0.15159,"prompt_hash":"d7313e638977254076ef0ee9a2854495fdd3eb517fd23707f4a53a739a83ea18","input_hash":"83b60ba6034109e25c96dc200d9fac9fe704b0230441da3e20d8ee1828ae5508","output_hash":"40aaba43fe8034e1376444cc66b81ac61196838d205930f395c52121a8177e73"},"B-topology":{"model":"gpt-6.3-astra","tokens":{"input":13014,"output":261},"cost":0.14058,"prompt_hash":"6af44127af87af18d7da58f368066fa7b6a921a4258226737e51993b85dcdb83","input_hash":"83b60ba6034109e25c96dc200d9fac9fe704b0230441da3e20d8ee1828ae5508","output_hash":"d246dcef648695922cd90a797151ded09b6a29951c089413eb7d179039d83d5d"},"B-stress":{"model":"gpt-6.3-astra","tokens":{"input":23101,"output":463},"cost":0.24953,"prompt_hash":"8b9b23551600e3dff7a209e5c3dcfda6a11995054e4a8e25dfee68303afbf691","input_hash":"e78a88049726b3d44a2dbe9885cb2063e10d49eb3f45e216b27ce90f2e82f54a","output_hash":"bff5b3d13e3cdb4572834200f1b6549cf5d7d08e45c550ab6a65a4f8d0803a0d"},"B-single":{"model":"gpt-6.3-astra","tokens":{"input":22984,"output":821},"cost":0.26268,"prompt_hash":"cd6123b7bd310f9c305209fc75e868c943df9454c65e8e3bc4d990af14a5541f","input_hash":"d49557fd13b247257cd17019af1b87107bacae94823eaffd9c1f12a14e81265c","output_hash":"b51308973d596d10df4643bc7c6681ed662083fcfe43c87cbbe1ebd223dfc5b2"}}}
// M12 · frozen historical inputs, with no correction documents.
let matched=false
function drawGains(){
 const {rows,reported_method}=historical.measurements.B
 let reversed=0
 $('gains').replaceChildren()
 for(const item of rows){
  const baseline=matched?item.all_error:item.root_error
  const gain=Number(baseline)-Number(reported_method)
  if(gain<0 && Number(item.apparent_gain)>0)reversed++
  const row=document.createElement('div')
  row.innerHTML='<span></span><div><i></i></div><b></b>'
  row.firstChild.textContent=item.model
  const bar=row.querySelector('i')
  bar.style.width=Math.abs(gain)*1.5+'%'
  bar.style.left=(50+Math.min(0,gain)*1.5)+'%'
  if(gain<0)bar.style.background='var(--rust)'
  row.lastChild.textContent=(gain<0?'−':'+')+Math.abs(gain).toFixed(1)
  $('gains').append(row)
 }
 $('verdict').textContent=matched?reversed+' of 7 advantages reverse':'7 apparent advantages'
 $('units').textContent=matched?'All phrases vs all phrases':'Sentences vs all phrases'
 $('match').textContent=matched?'Restore original units':'Match the units'
}
$('match').onclick=()=>{matched=!matched;drawGains()}
drawGains()
$('downloadEvidence').onclick=()=>{
 const url=URL.createObjectURL(new Blob([JSON.stringify(historical,null,2)],{type:'application/json'}))
 const a=Object.assign(document.createElement('a'),{href:url,download:'three-way.json'})
 a.click()
 setTimeout(()=>URL.revokeObjectURL(url),30000)
}
