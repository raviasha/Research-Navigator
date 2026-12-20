import {useState} from "react"
import type {Act,State} from "./api"

export default function Experiment({s,id,act,busy}:{s:State,id:string,act:Act,busy:boolean}){
 const parent=s.edges.find((e:any)=>e.target===id)?.source
 const d=s.results[parent]
 const x=s.experiments?.find((a:any)=>a.node===id&&!a.obsolete)
 const [error,setError]=useState("")
 const [reason,setReason]=useState("")
 const blocked=busy||s.running
 const send=(action:string,p:any)=>act("experiment",{id,action,...p})
 if(!parent)return <p>Connect a section to this node and its output to Gate C.</p>
 if(!d||s.iterative&&!s.reviewed?.[parent])return <p>Complete section synthesis and any required review before choosing a claim.</p>
 const r=x?.result
 return <section className="stack">
  <b>Does the F1 threshold hold across averaging methods?</b>
  <small>Local sensitivity check · $0 · no training. The three synthesis audits remain mandatory.</small>
  {!r&&<form className="stack" onSubmit={e=>{
    e.preventDefault()
    const data=new FormData(e.currentTarget)
    let matrix
    try{matrix=JSON.parse(String(data.get("matrix")))}catch{setError("Enter counts as nested arrays.");return}
    setError("")
    void send("plan",{matrix,dataset:data.get("dataset"),threshold:Number(data.get("threshold")),target:data.get("target")})
  }}>
   <label>Claim or hypothesis<select name="target" required defaultValue={x?.target}>{[...d.claims.map((c:any)=>c.text),...(d.hypotheses||[])].map((t,i)=><option key={i}>{t}</option>)}</select></label>
   <label>Dataset, split and source<input name="dataset" required defaultValue={x?.dataset}/></label>
   <label>Minimum F1<input type="number" name="threshold" required min="0.000001" max="1" step="any" defaultValue={x?.threshold}/></label>
   <label>Confusion matrix · actual rows, predicted columns<textarea required name="matrix" placeholder="[[8,0],[1,1]]" defaultValue={x&&JSON.stringify(x.matrix)}/></label>
   <small>Use 2–10 classes in identical order. Enter aggregate counts only.</small>
   {error&&<p className="error">{error}</p>}
   <button disabled={blocked}>{x?"Replace saved plan":"Save plan for review"}</button>
  </form>}
  {x&&<article className="rn-evidence stack">
    <b>Saved plan · {x.plan.slice(0,10)}</b><p>{x.target}</p>
    <p>{x.dataset} · F1 ≥ {x.threshold}</p>
    <code style={{overflowWrap:"anywhere"}}>{JSON.stringify(x.matrix)}</code>
    {!r&&<small>Only the saved counts above will run. Save edits first.</small>}
    {r&&<>
      <strong>{r.robust?"All averages meet threshold":"Threshold missed"} · {r.n} examples</strong>
      {["micro","macro","weighted"].map(k=><span key={k}>{k} F1 · {r[k].toFixed(4)}</span>)}
      <small>{r.limitation}</small><small>Receipt · {x.receipt.slice(0,12)}</small>
    </>}
    {x.decision?<p>{x.decision} · {x.reason}</p>:s.role!=="reviewer"?<p>Sam must review this {r?"result":"plan"}.</p>:!r?
      <button disabled={blocked} onClick={()=>send("execute",{plan:x.plan})}>Authorise and run saved plan once</button>:
      <><label>Evidence limits and decision<textarea value={reason} onChange={e=>setReason(e.target.value)}/></label>
      {["admit","withhold"].map(a=><button key={a} disabled={blocked||!reason.trim()} onClick={()=>send(a,{receipt:x.receipt,reason})}>{a==="admit"?"Admit for this sample only":"Withhold evidence"}</button>)}</>}
  </article>}
 </section>
}
