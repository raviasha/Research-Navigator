import {useState} from "react"
import {Cited,type Props} from "./Inspector"
import {names,type Kind} from "./graph"

export default function ReviewRounds({state:s,act,busy,id,open}:{id:string,open:(id:string)=>void}&Props){
 const entry=s.review_queue?.[id], tip=s.suggestions?.[id]
 const sources=(s.sources||[]).filter((d:any)=>!d.excluded).flatMap((d:any)=>d.passages
    .filter((p:any)=>!p.rejected&&!d.rejected?.includes(p.id))
    .map((p:any)=>({id:p.id,label:d.title+" · "+p.locator})))
 const [picked,pick]=useState("")
 const passage=sources.some((p:any)=>p.id===picked)?picked:tip?.passage_id||sources[0]?.id
 if(!s.iterative)return id===s.nodes?.find((n:any)=>n.kind==="ingest")?.id&&!Object.keys(s.results).length?
   <section className="group"><b>Review every stage</b>
    <p>Pause after each operation to question evidence, request another version or continue. Sam decides when to proceed. The three approval gates still apply.</p>
    <small>Live runs add a model review per operation. Reruns use the selected route and budget. Preview uses guided questions.</small>
    <button disabled={busy||s.running} onClick={()=>act("review_start")}>Enable iterative review</button></section>:null
 const audit=s.nodes.find((n:any)=>n.id===id)?.kind==="audit"
 const draft=s.results[id]
 const history=s.rounds.filter((r:any)=>r.node===id)
 const latest=history[history.length-1]
 const answering=latest?.version===entry?.version&&latest?.epoch===(s.epochs?.[id]||0)&&latest?.choice==="question"
 const waiting=s.nodes.find((n:any)=>s.review_queue[n.id]||n.status==="review")
 return <section className="group rn-round">
   <b>Iterative review</b>
   {!entry&&waiting&&waiting.id!==id&&<button onClick={()=>open(waiting.id)}>Review {names[waiting.kind as Kind]}</button>}
   {s.reviewed[id]&&<small>Reviewed version · {s.reviewed[id].slice(0,10)}</small>}
   {history.length>0&&<details><summary>Review history ({history.length})</summary>{history.map((r:any,i:number)=>
    <article key={i}><small>r{r.revision} · {r.actor} · {r.choice}</small>
    {r.suggestion&&<p>{r.suggestion.question} {r.suggestion.answer}</p>}<p>{r.reason}</p><Cited state={s} id={r.passage_id}/></article>)}</details>}
   {entry&&<form className="stack" key={s.revision} onSubmit={e=>{
     e.preventDefault()
     const choice=(e.nativeEvent as SubmitEvent).submitter?.getAttribute("value")
     if(choice)void act("review_round",{id,version:entry.version,choice,passage_id:passage,reason:new FormData(e.currentTarget).get("reason")})
   }}>
     <small>Paused · {entry.version.slice(0,10)}</small>
     <strong>{tip?.question||entry.question}</strong>
     {draft?.gaps?.length>0&&draft.gap_evidence?.length!==draft.gaps.length&&<p className="error">A research gap lacks an evidence link. Revise the section before sign-off.</p>}
     {draft?.claims?.map((c:any)=><details key={c.id}><summary>Check claim · {c.locator}</summary><p>{c.text}</p><blockquote>{c.quote}</blockquote><Cited state={s} id={c.passage_id}/></details>)}
     {audit&&draft?.blockers?.length>0&&<p className="error">{draft.blockers.length} audit blockers. Continuing cannot authorise sign-off.</p>}
     {tip&&<p>AI proposal · {tip.answer}</p>}
     {answering&&<blockquote>{latest.actor} asked · {latest.reason}</blockquote>}
     <label>Evidence for this round<select value={passage||""} onChange={e=>pick(e.target.value)}>{sources.map((p:any)=><option key={p.id} value={p.id}>{p.label}</option>)}</select></label>
     {passage&&<Cited state={s} id={passage}/>}
     <label>Review response<textarea required maxLength={1600} name="reason" placeholder={answering?"Answer using the selected evidence":"What supports or challenges this version?"}/></label>
     <button value={answering?"answer":"question"} disabled={busy||s.running}>{answering?"Record answer":"Ask a question"}</button>
     {s.role==="reviewer"?<>
       <button value="revise" disabled={busy||s.running}>{audit?"Revise the section and recheck":"Request revision and rerun"}</button>
       <button className="primary" value="accept" disabled={busy||s.running||answering}>Continue with this version</button>
       <small>Live revisions send your response to the generation route. Audit revisions return to synthesis. Changes invalidate downstream reviews.</small></>:<small>Sam can request a revision or continue.</small>}
   </form>}
 </section>
}
