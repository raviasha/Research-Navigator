import {useState} from "react"

type Finding={field:string,claim:string,disposition:string,reason:string,cited:boolean,source:string,quote:string,confirmation:{reason:string}|null}
type Screen={total:number,dimensions:Record<string,number>,ratings:{score:number,reason:string,anchors?:Record<string,string>,capped?:string[]}[]}
const numeric=(x:unknown)=>!!x&&typeof x==="object"&&Object.values(x).every(Number.isFinite)
type Option={
 decision?:string,screen?:Screen|null,delta?:Record<string,number>|null,
 requests?:string[],questions?:string[],
 prediction?:{direction:string,comparator:string,outcome:string,missing:string[]},
 id:string,round:number,strategy:string,proposal:Record<string,string>,blocks:string[],
 audit:{findings?:Finding[],strength:string,limitation:string,quote:string,source:string},
 reviews:{reason:string,merit:number}[],warnings:{field:string,reason:string}[]
}
type Topic={question:string,options:Option[],sources:Record<string,string>,pending:string[],final:string|null}
const text=(x:unknown)=>typeof x==="string"
const texts=(x:unknown)=>Array.isArray(x)&&x.every(text)
const record=(x:unknown)=>!!x&&typeof x==="object"&&!Array.isArray(x)&&Object.values(x).every(text)
function valid(t:Topic){
 return text(t.question)&&texts(t.pending)&&record(t.sources)&&Array.isArray(t.options)&&t.options.length>0&&t.options.every((v:Option)=>
  text(v.id)&&text(v.strategy)&&Number.isInteger(v.round)&&record(v.proposal)&&text(v.proposal.hypothesis)&&text(v.proposal.test)&&texts(v.blocks)&&
  (v.decision===undefined||text(v.decision))&&
  (v.screen==null||(Number.isFinite(v.screen.total)&&numeric(v.screen.dimensions)&&numeric(v.delta)&&Array.isArray(v.screen.ratings)&&v.screen.ratings.every((r:Screen["ratings"][number])=>Number.isFinite(r.score)&&text(r.reason)&&(r.anchors===undefined||record(r.anchors))&&(r.capped===undefined||texts(r.capped)))))&&
  (v.questions===undefined||(texts(v.questions)&&v.prediction&&[v.prediction.direction,v.prediction.comparator,v.prediction.outcome].every(text)&&texts(v.prediction.missing)))&&
  (v.requests===undefined||texts(v.requests))&&
  (v.audit.findings===undefined||(Array.isArray(v.audit.findings)&&v.audit.findings.every((f:Finding)=>[f.field,f.claim,f.disposition,f.reason,f.source,f.quote].every(text)&&typeof f.cited==="boolean"&&(f.confirmation===null||text(f.confirmation.reason)))))&&
  [v.audit.strength,v.audit.limitation,v.audit.quote,v.audit.source].every(text)&&Array.isArray(v.reviews)&&v.reviews.every((r:Option["reviews"][number])=>text(r.reason)&&Number.isInteger(r.merit))&&
  Array.isArray(v.warnings)&&v.warnings.every((w:Option["warnings"][number])=>text(w.reason)&&text(w.field)))
}
export default function ProposalReview(){
 const [topics,setTopics]=useState<Topic[]>([])
 const [index,setIndex]=useState(0)
 const [error,setError]=useState(false)
 const [choice,choose]=useState(-1)
 const [revisit,flag]=useState(-1)
 const [note,write]=useState("")
 const t=topics[index]
 const [responses,respond]=useState<string[]>([])
 const [comparison,compare]=useState("")
 const [difference,explain]=useState("")
 const current=t?.options[choice]
 const answers=(current?.questions??[]).map((question,i)=>({question,answer:responses[i]?.trim()??""}))
 const rivals=current?.questions?t.options.filter((x,i,all)=>x.id!==current.id&&!x.blocks.length&&all.findIndex(y=>y.id===x.id&&!y.blocks.length)===i):[]
 const rival=rivals.find(x=>x.id===comparison)??rivals[0]
 const complete=note.trim()&&answers.every(x=>x.answer)&&(!rival||difference.trim())
 function reset(){choose(-1);flag(-1);write("");respond([]);compare("");explain("")}
 async function load(file:File){
  reset();setIndex(0);setTopics([]);setError(false)
  try{
   if(file.size>5000000)throw Error()
   const data=JSON.parse(await file.text())
   if(!Array.isArray(data)||!data.length||!data.every(valid))throw Error()
   setTopics(data)
  }catch{setError(true)}
 }
 function save(){
  const selected=t.options[choice]
  if(!complete||selected?.blocks.length)return
  const blob=new Blob([JSON.stringify({answers,comparison:rival?.id,distinction:difference,question:t.question,reconsider:t.options[revisit]?.id??null,preference:selected?.id??null,hypothesis:selected?.proposal.hypothesis,proposal:selected?.proposal,decision:selected?.decision,delta:selected?.delta,round:selected?.round,reason:note,pending:t.pending,clarifications:selected?.requests??[],approved:false},null,2)],{type:"application/json"})
  const a=document.createElement("a")
  a.href=URL.createObjectURL(blob);a.download="review-note.json";a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 return <article className="stack">
  <h3>Compare hypotheses</h3>
  <p>Open Alternatives.json from the local comparison report. The file stays in this browser. Review notes cannot change a score or approve research.</p>
  <label>Local comparison packet <input type="file" accept=".json" onChange={e=>{const file=e.target.files?.[0];if(file)void load(file)}}/></label>
  {error&&<strong role="alert">Invalid comparison packet.</strong>}
  {t&&<>
   <label>Topic <select style={{maxWidth:"100%"}} value={index} onChange={e=>{reset();setIndex(Number(e.target.value))}}>{topics.map((x,i)=><option key={i} value={i}>{i+1} · {x.question}</option>)}</select></label>
   {t.options.some(v=>v.decision==="tradeoff"||v.decision==="tie")&&<article>
    <strong>Researcher choice needed</strong>
    <p>Compare gains and losses against each round’s starting draft. Choose a proposal or request more evidence. The saved note includes your choice and rationale. No research approval is granted.</p>
   </article>}
   {t.options[0].decision&&<article><strong>Literature conclusion held fixed</strong><p>{t.options[0].proposal.conclusion}</p><small>Check the quoted sources. A preserved conclusion can still be wrong.</small></article>}
   <p>Open questions · {t.pending.join(", ")||"None recorded"}. Check the local report before relying on this unverified packet.</p>
   <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(min(290px,100%),1fr))",gap:12}}>
    {t.options.map((v,i)=><article className="stack" key={i}>
     <strong>Round {v.round} · {v.strategy}{v.id===t.final?" · Retained":""}</strong>
     <p>{v.proposal.hypothesis}</p><p>Test · {v.proposal.test}</p>
     {v.prediction&&v.questions&&<div>
      <p><b>Prediction</b> · {v.prediction.outcome||"Outcome missing"} · {v.prediction.direction} vs {v.prediction.comparator||"unknown"}</p>
      <p>Refutation · {v.proposal.falsifier}</p>
      {!!v.prediction.missing.length&&<strong>Clarify · {v.prediction.missing.join(", ")}</strong>}
      <details><summary>Check source passages</summary>{["1","2"].map(k=>{
       const source=t.sources["S"+k]??"",quote=v.proposal["quote"+k],pos=quote?source.indexOf(quote):-1
       return <p key={k}><b>S{k}</b> · {pos<0?"Exact passage unavailable":<>{source.slice(0,pos)}<mark>{quote}</mark>{source.slice(pos+quote.length)}</>}</p>
      })}</details>
     </div>}
     {v.decision&&<small>Round outcome · {v.decision}</small>}
     {v.screen&&<div><strong>Mini assessment · {v.screen.total}/100</strong>
       <table><thead><tr><th>Dimension</th><th>Out of 2</th><th>Change</th></tr></thead><tbody>
        {Object.entries(v.screen.dimensions).map(([k,n])=>{const change=v.delta?.[k]??0
          return <tr key={k}><td>{k.replace("_"," ")}</td><td>{n}</td><td>{change>0?"+":""}{change}</td></tr>})}
       </tbody></table>
       <details><summary>Both individual ratings</summary>{v.screen.ratings.map((r,j)=><p key={j}>{r.score}/100 · {r.reason}{r.anchors&&Object.entries(r.anchors).filter(([,a])=>a).map(([k,a])=><span key={k}><br/>{k} · {a}</span>)}{!!r.capped?.length&&<strong> Limited credit · {r.capped.join(", ")}</strong>}</p>)}</details>
     </div>}
     <p>Strength · {v.audit.strength}</p><p>Limitation · {v.audit.limitation}</p>
     {v.requests?.map((q,j)=><p key={j}><b>Clarify</b> · {q}</p>)}
     {v.audit.findings&&<details><summary>Inspect claim decisions</summary>
      {v.audit.findings.map((f,j)=><div key={j}>
       <strong>{f.field} · {f.disposition}</strong>
       <p>{f.claim}</p><p>{f.reason}</p>
       {f.cited&&<blockquote>{f.source} · {f.quote}</blockquote>}
       {f.confirmation&&<p>Second check · {f.confirmation.reason}</p>}
      </div>)}
     </details>}
     {v.blocks.length>0&&<strong>Blocked · {v.blocks.join(", ")}</strong>}
     {v.warnings.map((w,j)=><p key={j}>Review {w.field} · {w.reason}</p>)}
     <details><summary>Inspect evidence and rationale</summary>
      <blockquote>{v.audit.source} · {v.audit.quote}</blockquote>
      <p>{t.sources[v.audit.source]||"Source unavailable"}</p>
      {v.reviews.map((r,j)=><p key={j}>Mini · {r.merit}/10 · {r.reason}</p>)}
      {Object.entries(v.proposal).map(([k,val])=><p key={k}>{k} · {val}</p>)}
     </details>
     <label><input type="radio" name="preference" disabled={!!v.blocks.length} checked={choice===i} onChange={()=>{reset();choose(i)}}/> Explore this proposal</label>
     {!!v.blocks.length&&<button aria-pressed={revisit===i} onClick={()=>{reset();flag(i)}}>{revisit===i?"Reconsideration requested in note":"Ask to reconsider this block"}</button>}
    </article>)}
   </div>
   <label><input type="radio" name="preference" checked={choice===-1&&revisit===-1} onChange={reset}/> Request more evidence</label>
   {!!answers.length&&<article className="stack">
    <h3>Review your choice</h3><strong>{current.proposal.hypothesis}</strong>
    {rival&&<>
     <label>Compare with <select value={rival.id} onChange={e=>{compare(e.target.value);explain("")}}>{rivals.map(x=><option value={x.id} key={x.id}>Round {x.round} · {x.strategy}</option>)}</select></label>
     <p>{rival.proposal.hypothesis}</p><p>{rival.proposal.test}</p>
     <label>What distinguishes these alternatives?<textarea value={difference} onChange={e=>explain(e.target.value)}/></label>
    </>}
    {answers.map(({question},i)=><label key={i}>{question}<textarea value={responses[i]??""} onChange={e=>respond(answers.map((_,j)=>j===i?e.target.value:responses[j]??""))}/></label>)}
    <small>Answer each question or request more evidence. Your answers stay in the downloaded note.</small>
   </article>}
   <label>Review rationale <textarea value={note} onChange={e=>write(e.target.value)}/></label>
   <button disabled={!complete} onClick={save}>Save review note</button>
  </>}
 </article>
}
