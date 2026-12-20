import type {State,Act} from './api'
import {Cited} from './Inspector'

export function GraphReview({state:s,draft:d}:{state:State,draft:any}){
  const g=s.results.gateB?.graph?.[0]
  if(!g)return null
  const linked=new Set(g.edges.flatMap((e:any)=>[e.source,e.target]))
  const isolated=g.nodes.filter((n:any)=>['construct','experiment','hypothesis'].includes(n.type)&&!linked.has(n.id))
  const changes=d.claims.map((c:any)=>({c,old:g.nodes.find((n:any)=>n.id===c.id)?.label})).filter(({c,old}:any)=>old!==c.text)
  if(!changes.length&&!isolated.length)return null
  return <details className="rn-tile"><summary>Review graph wording · {changes.length} differences · {isolated.length} isolated concepts</summary>
    <p>Check meaning, direction and scope. Revise the evidence or draft if a difference changes the conclusion.</p>
    {changes.map(({c,old}:any)=><div className="group" key={c.id}><small>Gate B · {c.id}</small>
      <p>{old||'Missing claim'}</p><b>Section</b><p>{c.text}</p><Cited state={s} id={c.passage_id}/></div>)}
    {isolated.map((n:any)=><p className="notice" key={n.id}>Unlinked · {n.label}</p>)}</details>
}

export function GapReview({state:s,id,act}:{state:State,id:string,act:Act}){
  const d=s.results[id]
  if(d.abstained)return null
  if(!d.gaps?.length)return <p className="muted">No open question established by this draft. Wider literature may differ.</p>
  return <div className="stack"><h3>Research gaps</h3>
    {d.gaps.map((q:string,i:number)=>{
      const link=d.gap_evidence?.[i]
      return <article className="rn-tile stack" key={i}><b>{q}</b>
        {link?<><small>Search boundary</small>{link.scope}<small>Missing evidence</small>{link.missing}
          {['support','against'].map(k=><div key={k}><b>{k==='support'?'Supporting evidence':'Contrary evidence'}</b>
            {!link[k].length&&<p>None linked in this selection.</p>}
            {link[k].map((p:string)=><Cited key={p} state={s} id={p}/>)}</div>)}</>:<p className="notice">Link this question before signing.</p>}
      </article>
    })}
    {!s.approvals.gateC&&<details key={s.revision}><summary>Revise questions and evidence</summary>
      <form className="stack" onSubmit={e=>{
        e.preventDefault()
        const form=new FormData(e.currentTarget)
        const gaps=d.gaps.map((_:string,i:number)=>String(form.get('gap'+i)).trim())
        const gap_evidence=gaps.map((_:string,i:number)=>({scope:form.get('scope'+i),missing:form.get('missing'+i),support:form.getAll('support'+i),against:form.getAll('against'+i)}))
        void act('edit',{id,value:{...d,gaps,gap_evidence},reason:form.get('reason')})
      }}>
        {d.gaps.map((q:string,i:number)=><fieldset key={i} className="stack"><legend>Question {i+1}</legend>
          <label>Open question<textarea required name={'gap'+i} defaultValue={q}/></label>
          {['scope','missing'].map(k=><label key={k}>{k==='scope'?'Search boundary':'Missing comparison or measure'}<textarea required name={k+i} defaultValue={d.gap_evidence?.[i]?.[k]}/></label>)}
          {d.retrieval.map((p:any)=><div key={p.id}><Cited state={s} id={p.id}/>
            {['support','against'].map(k=><label className="row" key={k}><input type="checkbox" name={k+i} value={p.id} defaultChecked={d.gap_evidence?.[i]?.[k]?.includes(p.id)}/>{k==='support'?'Supports':'Challenges'}</label>)}</div>)}
        </fieldset>)}
        <label>Reason for revision<input required name="reason"/></label>
        <button>Save revision and invalidate audits</button>
      </form>
    </details>}
  </div>
}

const tasks:Record<string,string>={ingest:'Extract constructs and metrics locally for sensitive sources.',matrix:'Compare mechanisms, populations and measures across theories.',graph:'Parse typed relationships, ontology and scoped rules.',synthesis:'Resolve competing explanations and state the limits of the evidence.',audit:'Challenge mechanism, style and citation paths independently.'}
export function RouteEvidence({state:s,node:n}:{state:State,node:any}){
  if(!tasks[n.kind])return null
  const history=(s.receipts||[]).filter((r:any)=>r.node===n.id)
  return <details className="rn-tile"><summary>{n.id} · {n.route} · {s.models?.[n.route]}</summary><p>{tasks[n.kind]}</p>
    <small>{n.route==='local'?'Local inference':'Hosted · public inputs only'} · {history.length} recorded calls</small>
    {history.slice().reverse().map((r:any,i:number)=><div className="group" key={r.id||i}><b>{r.task} · {r.status}</b>
      <small>Actual model · {r.model||'Unconfirmed'} · {r.live?'Live':'Controlled'}</small>
      <small>{r.endpoint} · {r.cost==null?'Cost unknown':'$'+r.cost.toFixed(5)} · {r.elapsed_ms} ms</small>
      <small>Run {r.run_id||'unavailable'} · {r.id}</small></div>)}</details>
}
