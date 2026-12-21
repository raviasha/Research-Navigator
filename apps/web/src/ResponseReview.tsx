export function responseChoices(report:any,form:FormData){
 if(!report)return undefined
 return Object.fromEntries(Object.keys(report.rows).map(id=>[id,form.get("response-"+id)]))
}

export function ResponseReview({report:r,editable=false,saved}:{report:any,editable?:boolean,saved?:any}){
 return <section className="rn-evidence stack">
  <strong>What changed after criticism?</strong>
  {r.retrieved?.length>0&&<details><summary>Inspect additional passages · {r.retrieved.length}</summary>
    <p>These passages matched earlier questions in the approved corpus. Check their relevance before relying on them.</p>
    {r.retrieved.map((p:any)=><article key={p.id}><b>{p.id} · {p.locator}</b><p>Questions · {p.matched_queries.join(", ")}</p><blockquote>{p.text}</blockquote><small>Matched terms · {p.terms.join(", ")}</small></article>)}
  </details>}
  <p>{r.pending.length} open out of {Object.keys(r.rows).length} model checks. Verify each excerpt in context. A matching phrase alone cannot prove a criticism was answered.</p>
  {r.losses.length>0&&<p className="error">Recheck lost qualifications in {r.losses.join(", ")}.</p>}
  {Object.entries(r.rows).map(([id,v]:[string,any])=><article key={id} className="stack">
   <b>{id} · {v.choice}</b>
   <p>{v.criticism}</p>
   {v.action&&<aside><strong>{({revise:"Review the edit",defend:"Check the defense",literature:"Request literature",human:"Researcher decision"} as Record<string,string>)[v.action]}</strong><p>{v.request}</p>
    {v.action==="literature"&&<small>Search separately and review new sources at Gate A. This request remains open.</small>}
    {v.action==="human"&&<small>Record your decision in the review note and request a revision.</small>}
   </aside>}
   {v.excerpt&&<><small>{v.choice==="rejected"?"Source":"Proposal"} · {v.target}</small><blockquote>{v.excerpt}</blockquote></>}
   <p>{v.reason}</p>
   {editable&&<label>Your decision for {id}
    <select name={"response-"+id} defaultValue="">
     <option value="">Choose before continuing</option>
     {v.choice==="incorporated"&&<option value="incorporated">Confirm the revision addresses this</option>}
     {v.choice==="rejected"&&<option value="rejected">Reject the criticism on the cited evidence</option>}
     {v.action&&<><option value="literature">Request additional literature</option><option value="human">Escalate to a researcher</option></>}
     <option value="unresolved">Leave unresolved</option>
    </select>
   </label>}
   {saved&&<small>Reviewer decision · {saved.choices[id]}</small>}
  </article>)}
  {r.patch&&<details><summary>Compare correction attempts · selected {r.patch.selection}</summary>
   {r.patch.attempts.map((a:any)=><article key={a.version}>
    <b>{a.version}</b>
    <p>Potential losses · {a.verification.losses.join(", ")||"None reported"}</p>
    <p>Reopened issues · {a.regressions.join(", ")||"None"}</p>
    {Object.entries(a.proposal).filter(([k,v])=>r.patch.baseline[k]!==v).map(([k,v])=><div key={k}><small>{k}</small><p>Earlier · {r.patch.baseline[k]}</p><p>Proposed · {String(v)}</p></div>)}
   </article>)}
  </details>}
  {editable&&<small>Request a revision to address remaining issues. Leaving any open permits section review only. Withhold the guided hypothesis if applicable.</small>}
 </section>
}
