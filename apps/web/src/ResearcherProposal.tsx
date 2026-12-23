import {useState} from "react"
import type {Props} from "./Inspector"

const prompts = {
  scope: "Which papers and populations did you review?",
  gap: "What comparison is still missing?",
  hypothesis: "What do you predict, for whom and against what alternative?",
  significance: "Which decision would this change?",
  test: "What will you measure and hold constant?",
  falsifier: "What observation would refute the prediction?",
  feasibility: "Which data, permissions and resources are needed?",
  uncertainty: "What else could explain the result? How will you check?"
}

export default function ResearcherProposal({state:s,act,busy,id,saved}:{id:string,saved:any}&Props) {
 const [error,setError]=useState("")
 const draft=s.results[id], entry=s.review_queue[id]
 const passages=draft.retrieval||[]
 if(!passages.length)return <p>Return to the evidence and retrieve supporting passages before proposing a hypothesis.</p>
 return <details open={!saved} className="rn-author">
  <summary>{saved?"Review your saved proposal":"Write your research proposal"}</summary>
  <p>Keep the observations you can defend. Your proposal replaces the current draft and reopens review. Earlier versions stay in history.</p>
  <form className="stack" onSubmit={event=>{
   event.preventDefault()
   const data=new FormData(event.currentTarget)
   const claims=passages.filter((p:any)=>data.has("use-"+p.id)).map((p:any)=>({
    passage_id:p.id,quote:data.get("quote-"+p.id),text:data.get("claim-"+p.id)
   }))
   if(!claims.length){setError("Select at least one passage for your proposal.");return}
   setError("")
   const proposal={...Object.fromEntries(Object.keys(prompts).map(k=>[k,data.get(k)])),claims}
   void act("review_round",{replace_index:data.get("replace")?Number(data.get("replace")):undefined,choice:"author",id,version:entry.version,proposal,reason:data.get("basis"),passage_id:claims[0].passage_id})
  }}>
  <strong>1 · Confirm at least one evidence passage</strong>
  {passages.map((p:any)=>{
   const claim=draft.claims.find((c:any)=>c.passage_id===p.id)
   const title=s.sources.find((d:any)=>d.id===p.source_id)?.title
   return <fieldset key={p.id} className="stack">
    <label><input type="checkbox" name={"use-"+p.id} defaultChecked={!!claim}/> Include {title} · {p.locator}</label>
    <details><summary>Read source</summary><blockquote style={{whiteSpace:"pre-wrap"}}>{p.text}</blockquote></details>
    <label>Exact quotation<textarea name={"quote-"+p.id} defaultValue={claim?.quote||""}/></label>
    <label>What this establishes<textarea name={"claim-"+p.id} defaultValue={claim?.text||""}/></label>
   </fieldset>
  })}
  <strong>2 · Define a testable hypothesis</strong>
  {draft.hypotheses?.length>1&&<><label>Revise one question and keep the others open<select name="replace" required defaultValue="">
    <option disabled value="">Choose the question to revise</option>
    {draft.hypotheses.map((h:string,i:number)=><option key={i} value={i}>{h}</option>)}
  </select></label><small>Existing protocols remain for comparison. Review them for conflicts and rebind the shortlist after editing.</small></>}
  {Object.entries(prompts).map(([key,label])=><label key={key}>{label}<textarea name={key} maxLength={1600} required defaultValue={saved?.proposal?.[key]||""}/></label>)}
  <label>Why this version?<textarea name="basis" required maxLength={1600}/></label>
  {error&&<p role="alert">{error}</p>}
  <button type="submit" disabled={busy||s.running} className="primary">Save proposal for review</button>
  </form>
 </details>
}
