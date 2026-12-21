import {Uncertainty} from "./Uncertainty"
import {useState} from "react"
import {Cited} from "./Inspector"

export function estimate(s:any,guide:string,review:string,correct:boolean,coverage:boolean,meaning=false,merge=false,recover=false,track=false){
 const counts:Record<string,number>={}
 const papers=Math.max(1,(s.sources||[]).filter((x:any)=>!x.excluded).length)
 const add=(r:string,n:number)=>{counts[r]=(counts[r]||0)+n}
 for(const node of s.nodes){
   if(!["ingest","graph","matrix","audit","synthesis"].includes(node.kind))continue
   const route=s.private||s.offline?"local":node.route
   const coach=route==="local"?"local":guide||route
   const judge=route==="local"?"local":s.evaluation_route||review
   add(route,node.kind==="audit"?3:1)
   add(coach,1)
   if(node.kind!=="synthesis")continue
   if(review){
     add(coach,1)
     add(route,papers+1)
     add(route==="local"?"local":review,1);add(judge,1)
     if(track){add(route,2);add(judge,4)}
     if(correct){add(route,7);add(judge,1);if(meaning)add(coach,1);if(meaning&&merge){add(route,4);add(judge,1);add(coach,1);if(recover){add(route,3);add(judge,1);add(coach,1)}}}
   }else if(coverage)add(route,1)
 }
 let dollars=0
 for(const [route,n] of Object.entries(counts)){
   if(route==="local")continue
   const [input,output]=s.model_rates?.[route]||[NaN,NaN]
   dollars+=n*(4000*input+800*output)/1e6
 }
 return {counts,dollars}
}

export function Budget({s,guide,review,correct,coverage,meaning=false,merge=false,recover=false,track=false}:{track?:boolean,s:any,guide:string,review:string,correct:boolean,coverage:boolean,meaning?:boolean,merge?:boolean,recover?:boolean}){
 const {counts,dollars}=estimate(s,guide,review,correct,coverage,meaning,merge,recover,track)
 return <div className="rn-evidence stack">
  <strong>Estimated live run · {Number.isFinite(dollars)?"$"+dollars.toFixed(3):"Pricing unavailable"}</strong>
  {Object.entries(counts).map(([k,n])=><small key={k}>{s.models?.[k]||k} · {n} calls</small>)}
  <small>One pass with all active papers, 4,000 input and 800 output tokens per call at configured rates. Includes enabled corrections. Actual usage varies. External surveys and reruns are separate. Preview costs $0.</small>
  {s.budget_summary&&<small>Available after reservations · ${s.budget_summary.remaining.toFixed(3)}</small>}
  {dollars>s.budget_summary?.remaining&&<strong>Estimate exceeds available budget. Choose cheaper routes.</strong>}
 </div>
}

export const gateQuestions:Record<string,string>={
 gateA:"Which missing paper, search term or contradictory result could overturn this apparent gap?",
 gateB:"Which direct comparison is missing, and which source most strongly challenges that conclusion?",
 gateC:"Does the reviewed evidence justify this exact prediction? Which observation would refute it, and what uncertainty remains?"
}

export function Prompt({text}:{text:string}){
 const [copied,set]=useState("")
 return <details><summary>Suggested prompt</summary>
  <label>Edit prompt<textarea defaultValue={text} rows={4}/></label>
  <button type="button" onClick={async e=>{
   const el=e.currentTarget.parentElement?.querySelector("textarea")
   if(!el)return
   el.select()
   try{await navigator.clipboard.writeText(el.value);set("Copied")}catch{set("Text selected. Copy with your keyboard.")}
  }}>Copy prompt</button> <small>{copied}</small>
 </details>
}

export function hypothesisFields(form:FormData){
 const index=(k:string)=>form.get(k)?Number(form.get(k)):null
 const kind=form.get("kind")
 const design={kind,prediction:form.get("prediction"),refutation:form.get("refutation"),outcome:form.get("outcome"),controls:form.get("controls"),failure:form.get("falsifier"),aligned:form.has("aligned")}
 return {kind,design,hypothesis:index("hypothesis"),gap:index("gap"),test:index("test"),falsifier:form.get("falsifier"),basis:form.get("basis"),withhold:form.has("withhold")}
}

export function Hypothesis({d}:{d:any}){
 const [hold,setHold]=useState(false)
 const [classification,setClassification]=useState("uncertain")
 const [selection,pick]=useState<Record<string,string>>({})
 const selectedGap=selection.gap
 const link=selectedGap?d.gap_evidence?.[Number(selectedGap)]:null
 return <fieldset className="stack"><legend>Refined hypothesis</legend>
 <p>Choose the exact wording to audit. Request revision if the comparison, prediction or test needs changing.</p>
 <label>What does this literature establish?
 <select name="kind" value={classification} onChange={e=>{setClassification(e.target.value);setHold(e.target.value!=="opportunity")}}>
 <option value="uncertain">Unclear · check search coverage</option>
 <option value="missing">Missing evidence only · look for additional sources</option>
 <option value="answered">Already answered within scope</option>
 <option value="opportunity">Open comparison · worth testing</option>
 </select></label>
 <small>A missing number is a reason to search further. Explain which two findings leave competing predictions open and why resolving them matters.</small>
 <label><input type="checkbox" name="withhold" checked={hold} onChange={e=>setHold(e.target.checked)}/> Withhold the hypothesis because evidence is insufficient</label>
 {!hold&&<>
 {["gap","hypothesis","test"].map(k=><label key={k}>Reviewed {k}<select name={k} value={selection[k]||""} onChange={e=>pick({...selection,[k]:e.target.value})}><option value="">Choose from the current draft</option>
 {(d[k==="hypothesis"?"hypotheses":k+"s"]||[]).map((t:string,i:number)=><option key={i} value={i}>{t}</option>)}</select></label>)}
 {["gap","hypothesis","test"].map(k=>selection[k]&&<p key={k}><b>Selected {k}</b> · {d[k==="hypothesis"?"hypotheses":k+"s"][Number(selection[k])]}</p>)}
 {link&&<article className="rn-evidence stack"><b>Search boundary · {link.scope}</b><p>{link.missing}</p>
 {[...link.support,...link.against].map((id:string)=><p key={id}>{link.against.includes(id)?"Contrary":"Supporting"} · {id} · {d.claims?.find((c:any)=>c.passage_id===id)?.quote||"Review citation"}</p>)}</article>}
 <label>Measured endpoint · copy from both prediction and test<input name="outcome"/></label>
 <label>Shared controls · copy from the test<input name="controls"/></label>
 <small>Keep the methods in the same order. Compare the first method to the second.</small>
 <label>Predicted relation<select name="prediction"><option value="">Choose</option><option value="higher">Higher</option><option value="lower">Lower</option><option value="equal">Equal</option></select></label>
 <label>Refuting relation<select name="refutation"><option value="">Choose</option><option value="at_most">At most</option><option value="at_least">At least</option><option value="different">Different</option></select></label>
 <label>What observation would refute this prediction? Copy the exact condition from the test.<textarea name="falsifier" maxLength={1200}/></label>
 <label><input type="checkbox" name="aligned"/> I checked both methods, their order, the population and the endpoint against the test.</label></>}
 <label>{hold?"Why withhold?":"Which evidence leaves this question open? What did the search cover?"}<textarea name="basis" maxLength={1200}/></label>
 </fieldset>
}

export function Outcome({s,id}:{s:any,id:string}){
 const r=s.results.gateC?.refinements?.[id]||((s.reviewed?.[id])&&[...(s.rounds||[])].reverse().find((x:any)=>x.node===id&&x.choice==="accept"&&x.version===s.reviewed[id])?.refinement)
 if(!r)return null
 return <article className="rn-evidence stack"><strong>{r.status==="withheld"?"Hypothesis withheld":"Refined hypothesis · "+(s.approvals.gateC?"signed":"pending sign-off")}</strong>
 {r.hypothesis&&<><p>{r.hypothesis}</p><p><b>Gap</b> {r.gap}</p><p><b>Search scope</b> {r.evidence.scope}</p>
 {[...r.evidence.support,...r.evidence.against].map((p:string)=><Cited key={p} state={s} id={p}/>)}
 {r.design&&<p><b>{r.design.outcome}</b> · {r.design.controls} · prediction {r.design.prediction} · refutation {r.design.refutation.replace("_"," ")}</p>}
 <p><b>Test</b> {r.test}</p><p><b>Would refute</b> {r.falsifier}</p></>}
 {r.uncertainty&&<Uncertainty notes={r.uncertainty.notes} issues={r.uncertainty.issues}/>}
 {r.kind&&<p>Evidence assessment · {r.kind}</p>}<p>{r.rationale}</p><small>Limited to reviewed sources. Global novelty remains unverified.</small></article>
}

function MeaningReview({review:m,state}:{review:any,state?:any}){
 const rows=[...m.rows,...m.gains]
 const flags=rows.filter(r=>r.hold||!["preserved","merged","addition"].includes(r.status))
 return <article className="stack">
  <b>Scientific meaning · {m.corrections_verified?"Source correction proposed":m.preserved?"appears preserved":"review changes"}</b>
  <small>{m.rows.length} original items · {m.gains.length} additions · {flags.length} flagged. Verify each interpretation against the cited source.</small>
  <strong>{m.question}</strong>
  {[...flags,...rows.filter(r=>!flags.includes(r))].map((r,i)=>
   <details key={i} open={r.status==="corrected"||!!r.hold}><summary>{r.status} · {r.kind} · {r.reason}</summary>
    {r.hold&&<p className="error">{r.hold}</p>}
    {r.status==="corrected"&&<div className="rn-evidence stack">
     <b>Confirm the correction against the source</b>
     {m.corrections_verified&&<small>Correction checked separately from new findings. Human review is still required.</small>}
     <p><del>{r.unsupported||"Missing original wording"}</del> → <ins>{r.replacement||"Missing replacement"}</ins></p>
     <p>Source excerpt · {r.evidence||"Missing excerpt"}</p>
     <small>Check whether the original overstated the result and whether the new wording retains every supported limit.</small>
    </div>}
    {r.before&&<p><b>Original</b> {r.before}</p>}
    <p><b>Revision</b> {r.after||"Omitted"}</p>
    <blockquote>{r.quote}</blockquote>
    {state&&<Cited state={state} id={r.passage_id}/>}
   </details>)}
  <small>A source can motivate a proposed test without validating the prediction.</small>
 </article>
}

function Candidate({title,draft:d,evaluation:e,audit:a}:{title:string,draft:any,evaluation:any,audit:any}){
 if(!d)return null
 return <details><summary>{title} · {e?.verdict||"pending"} · {a?.blockers.length??"?"} blockers</summary>
 <p>{d.text}</p>{["limitations","gaps","hypotheses","tests"].map(k=><p key={k}><b>{k}</b> {d[k]?.join(" ")}</p>)}
 {e?.opportunity&&<article className="rn-evidence stack"><b>Evidence assessment · {e.opportunity.kind}</b>
 {e.model_verdict!==e.verdict&&<p>The model suggested {e.model_verdict}. The design checks require revision.</p>}
 {e.opportunity.holds.map((h:string)=><p key={h}>{h}</p>)}</article>}
 <p>{e?.reason}</p><p>{e?.action}</p>{a?.blockers.map((b:string,i:number)=><p key={i}>{b}</p>)}
 {a?.audits?.map((v:any)=><p key={v.auditor}><b>{v.auditor} · {v.verdict}</b> {v.rationale}</p>)}
 </details>
}

export function Correction({record:r,state}:{record:any,state?:any}){
 if(!r)return null
 const first=r.first_pass||r, combined=r.merge
 const active=r.decision.choice==="propose"?(r.recovery?.decision.choice==="propose"?"recovered draft":combined?"combined draft":"first correction"):"original draft"
 return <section className="rn-evidence stack">
 <strong>Under review · {active}</strong>
 {r.patches&&<article className="stack"><b>Claim changes · {r.patches.filter((e:any)=>e.applied).length} of {r.patches.length} included in proposal</b>
 <small>The decision below applies to the entire proposal. Check each change against its passage.</small>
 {r.patches.map((e:any)=><details key={e.claim} open={e.applied||r.requests?.some((t:any)=>t.claim_id===e.claim)}><summary>{e.claim} · {e.reason}</summary>
 {r.requests?.filter((t:any)=>t.claim_id===e.claim).map((t:any,i:number)=><article key={i}><b>Review question</b><p>{t.question}</p><blockquote>{t.quote}</blockquote><small>{t.action}</small></article>)}
 <p><b>Original wording</b> {r.original.claims.find((c:any)=>c.id===e.claim)?.text}</p>
 {e.rationale&&<p><b>Writer’s explanation</b> {e.rationale}</p>}
 {typeof e.edit?.replacement==="string"&&e.edit.replacement&&<p><b>Suggested wording</b> {e.edit.replacement}</p>}
 {e.quote&&<blockquote>{e.quote}</blockquote>}{state&&<Cited state={state} id={e.passage_id}/>}</details>)}</article>}
 {r.original?.hypotheses?.length>0&&<details open><summary>Which result would refute the prediction?</summary>
 <div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(min(100%, 15rem),1fr))",gap:"1rem"}}>
 <div><b>Original predictions</b>{r.original.hypotheses.map((h:string,i:number)=><p key={i}>{h}</p>)}</div>
 <div><b>Original test</b><p>{r.original.tests?.join(" ")||"No test supplied"}</p>
 {[["First correction",first.proposal],["Merge",combined?.proposal],["Recovery",r.recovery?.proposal]].map(([label,d])=>
 d&&JSON.stringify(d.tests)!==JSON.stringify(r.original.tests)?<div key={label}><b>{label} test</b><p>{d.tests?.join(" ")||"Test omitted"}</p></div>:null)}
 </div></div>
 <small>Check the comparator, direction and endpoint. A result that supports the prediction cannot also be its failure condition.</small></details>}
 {r.recovery&&<article className="rn-evidence stack"><b>Claim recovery · {r.recovery.decision.choice}</b>
 <p>{r.recovery.decision.reason}</p>
 {r.recovery.edits?.map((e:any)=><div key={e.claim}><small>{e.from} · {e.passage_id}</small><p><del>{e.before}</del></p><p>{e.after}</p>{state&&<Cited state={state} id={e.passage_id}/>}</div>)}
 {r.recovery.meaning&&<MeaningReview review={r.recovery.meaning} state={state}/>}
 <Candidate title="Recovered draft" draft={r.recovery.proposal} evaluation={r.recovery.reassessment} audit={r.recovery.proposal_audit}/>
 </article>}
 {combined&&<article className="rn-evidence stack">
   <b>Targeted merge · {combined.decision.choice==="propose"?"proposed":"held"}</b>
   <p>{combined.decision.reason}</p>
   {combined.risks?.map((risk:any,i:number)=><details key={i}>
     <summary>{risk.issue==="first person"?"Attribution warning · check who did the work":"Check wording or number · "+risk.issue}</summary>
     <p>{risk.text}</p>
     {risk.issue==="first person"&&<small>First-person wording can attribute another paper’s work to the current authors.</small>}
     {state&&<Cited state={state} id={risk.passage_id}/>}
   </details>)}
   {combined.proposal&&<small>Only selected claims, limitations or tests can change. The original hypothesis and gap stay fixed.</small>}
   {combined.meaning&&<MeaningReview review={combined.meaning} state={state}/>}
 </article>}
 <Candidate title="Original draft" draft={r.original} evaluation={r.initial} audit={r.initial_audit}/>
 <Candidate title="First correction" draft={first.proposal} evaluation={first.reassessment} audit={first.proposal_audit}/>
 {combined&&<Candidate title="Combined draft" draft={combined.proposal} evaluation={combined.reassessment} audit={combined.proposal_audit}/>}
 <details open={!combined}><summary>First comparison</summary>
 <p>{first.decision?.reason}</p>
 {first.meaning&&<MeaningReview review={first.meaning} state={state}/>}
 </details>
 <small>Checks are advisory. Confirm every finding and review the downstream audits.</small></section>
}
