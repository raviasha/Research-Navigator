import {Outcome} from "./ResearchGuide"
import {GapReview,GraphReview,RouteEvidence} from './SectionReview'
import { useState } from 'react'
import { Download, ListChecks, ShieldCheck, FileText, ChevronRight } from 'lucide-react'
import { Audit, Cited, Raw, type Props } from './Inspector'
import { download } from './api'
import {Traceability} from './Traceability'
import rehearsal from '../../../docs/verification/checks.json'
const obligations=['Scoped formal verification','Uploaded-paper retrieval','Citation identity','Three live auditor calls','Per-node model routing','Before-and-after measurement']
function Exports({state:s,types}:{state:any,types:string[]}){
  const [error,fail]=useState('')
  async function save(kind:string){
    try{
      const data=await download(s,kind)
      const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
      const link=document.createElement('a')
      link.download='navigator-'+kind+'-r'+s.revision+'.json'
      link.href=url;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);fail('')
    }catch(e){fail((e as Error).message)}
  }
  return <><div className="row">{types.map(k=><button key={k} disabled={s.private||k==='report'&&!s.approvals.gateC}
    onClick={()=>save(k)}><Download/>{k[0].toUpperCase()+k.slice(1)} JSON</button>)}</div>
    {s.private&&<small>Private project · Exports disabled</small>}{error&&<p className="error">{error}</p>}</>
}
export function Results({state:s,act,onTrace}:Props){
  const steps=(kind:string)=>s.nodes.filter((n:any)=>n.kind===kind&&s.results[n.id])
  const drafts=steps('synthesis'),audits=steps('audit'),signed=s.approvals.gateC
  const section=signed?.scope==='section'
  const ranking=s.decisions.bundle.ranking
  const priorities=s.id==="demo"?ranking:ranking.filter((r:any)=>r.binding?.claim)
  const partial=priorities.length<ranking.length
  return <>
    <div className="spread"><div><span className="eyebrow">Research output · r{s.revision}</span><h2>{s.question||'Results'}</h2></div><span className="badge">{signed?'Signed':'Provisional'}</span></div>
    <div className="rn-results">
      <div className="stack">
        {!drafts.length&&<section className="card stack"><FileText color="var(--teal)" size={24}/><h3>Awaiting section synthesis</h3>
          <p>Run the workflow, inspect sources at Gate A, then review both evidence branches and approve the scoped rules at Gate B.</p></section>}
        {drafts.map((n:any)=>{
          const d=s.results[n.id]
          return <section className="card stack" key={n.id}>
            <Outcome s={s} id={n.id}/><h3>{signed?'Approved section':'Draft section'}</h3>
            {d.abstained&&<p className="notice">Insufficient evidence. This question remains open.</p>}
            {d.claims.map((c:any)=><article className="rn-tile" key={c.id}><p>{c.text}</p>
              <small>{s.sources.find((x:any)=>x.id===c.source_id)?.title} · {c.locator}</small>
              <Cited state={s} id={c.passage_id}/>
              {onTrace&&<button onClick={()=>onTrace({view:"graph",claim:c.id})}>Trace evidence</button>}</article>)}
            <GraphReview state={s} draft={d}/>
            <GapReview state={s} id={n.id} act={act}/>
            {d.counterevidence?.length>0&&<><b>Counterevidence</b>{d.counterevidence.map((x:string)=><Cited key={x} state={s} id={x}/>)}</>}
            {['limitations','hypotheses','tests'].map((k,i)=>d[k]?.length>0&&<div key={k}><b>{['Limitations','Hypotheses','Next experiments'][i]}</b>
              <ul>{d[k].map((x:string,j:number)=><li key={j}>{x}</li>)}</ul></div>)}
            {d.retrieval?.filter((p:any)=>p.method==="reviewed-contradiction").map((p:any)=><div className="notice" key={p.id}>Additional reviewed counterevidence · Outside the ranked search results<Cited state={s} id={p.id}/></div>)}
            <Raw title="Ranked passages and scores" value={d.retrieval}/>
          </section>})}
        {!section&&!!priorities.length&&<section className="card stack"><h3>Investigation priorities</h3>
          <p className="muted">{partial?'Only source-linked comparisons are shown. Link the remaining sources in Opportunities to see ranks.':s.decisions.bundle.reviewed?'Reviewed grades':'Illustrative grades · review in Opportunities'}</p>
          {priorities.map((r:any)=><div className="spread" key={r.id}>
            <span>{!partial&&`${r.rank}. `}{r.id} · {r.title}</span><b>{r.score.toFixed(2)}</b></div>)}
          <Raw title="Review history and experiments" value={s.decisions.attempts}/>
        </section>}
      </div>
      <div className="stack">
        <section className="card stack"><div className="row"><ShieldCheck color="var(--teal)"/><h3>Sign-off</h3></div>
          {['gateA','gateB','gateC'].map((g,i)=><div key={g} className="spread">
            <span>Gate {g.slice(-1)} · {['Corpus','Evidence',section?'Section only':'Recommendation'][i]}</span>
            <span className="badge">{s.approvals[g]?.actor||'Pending'}</span>
          </div>)}
          {signed?<Raw title="Signature" value={signed}/>:<p className="notice">Unsigned work stays provisional. Check all findings before final review.</p>}
          <Exports state={s} types={['report','workflow']}/>
        </section>
        {audits.map((n:any)=><section key={n.id} className="card stack">
          <h3>Independent reviews</h3>
          {s.results[n.id].audits.map((a:any)=><div className="rn-tile" key={a.auditor}><div className="spread"><b>{a.auditor}</b><span className="badge">{a.verdict}</span></div>
            <p>{a.rationale}</p><Raw title="Source and prompt records" value={a}/></div>)}
          <Audit state={s} act={act} id={n.id}/>
        </section>)}
        <section className="card stack"><h3>Model assignments and call history</h3>
          {s.nodes.map((n:any)=><RouteEvidence key={n.id} state={s} node={n}/>)}
          <Raw title="Model receipts" value={s.receipts}/><Raw title="Attempts and timing" value={s.attempts}/>
          <Raw title="Research constraints" value={s.limits}/><Raw title="Run history" value={s.run_history}/>
        </section>
      </div>
    </div>
  </>
}

export function Release({state:s,act,busy}:Props){
  const passed=Object.values(s.checks).filter((x:any)=>x.status==='passed').length
  const exercised=rehearsal.filter(row=>row.status==='passed').length
  const runs=s.attempts.filter((a:any)=>a.origin==='live'&&a.status==='complete')
  const kindById=new Map(s.nodes.map((n:any)=>[n.id,n.kind]))
  return <>
    <div className="spread"><div><span className="eyebrow">Hackathon · team review</span><h2>Seismic deliverables</h2></div>
      <a href="/gate-c.html">Open the recorded demo</a></div>
    <Traceability/>
    <div className="rn-results rn-release"><div className="stack">
      <section className="card stack">
        <h3>Prototype and evidence</h3>
        <ol className="stack">
          <li>Editable canvas with five research operations</li>
          <li>Inspectable edges, human approvals and revision history</li>
          <li>Per-node routing to frontier, specialist and local models</li>
          <li>Separate coherence, style and citation graph auditors</li>
          <li>Single-prompt comparison with provisional AI-assisted ratings</li>
          <li>Sample project, source code, setup guide and recorded tour</li>
        </ol>
        <small>These are package contents. The selected project has its own evidence below.</small>
      </section>
      <details className="card">
        <summary><ListChecks/><strong>Internal assurance register</strong></summary>
        <p>Current project · {passed} of 6 passed</p>
      {obligations.map((name,i)=>{
        const key='P1-0'+(i+1), row=s.checks[key]
        const kind=['graph','synthesis','ingest','audit'][i]
        const latest=i===5?s.benchmark?.id:runs.findLast((a:any)=>!kind||kindById.get(a.node)===kind)?.run_id
        const history=s.check_history?.filter((r:any)=>r.check===key)
        return <details className="card" key={key}>
          <summary><ChevronRight/><small>{key}</small><strong>{name}</strong><span className="badge">{row?.status||'Unassessed'}</span></summary>
          {row?.blocker&&<p className="notice">{row.blocker}</p>}
          {row&&<Raw title="Latest record" value={row}/>}
          {!!history?.length&&<Raw title="Earlier reviews" value={history}/>}
          {s.role==='reviewer'?<form key={latest||s.mode} className="stack" onSubmit={e=>{
            e.preventDefault()
            const values=Object.fromEntries(new FormData(e.currentTarget))
            void act('check',{check:key,...values,live:!!values.live})
          }}>
            <label>Outcome<select name="status"><option>blocked</option><option>failed</option><option disabled={s.mode==='preview'}>passed</option></select></label>
            <label>Test run ID<input required name="run_id" list="live-run-ids" defaultValue={latest||''}/></label>
            <label>Evidence reference<input name="link" required placeholder="Local file or record reference"/></label>
            <label>Reviewer rationale or blocker<textarea required name="reason"/></label>
            <label className="row"><input type="checkbox" name="live"/> I verified the live evidence against the acceptance procedure.</label>
            <button disabled={busy}>Record review</button>
          </form>:<p className="muted">Switch to Sam to record a decision.</p>}
        </details>})}
      </details>
    </div><div className="stack">
      <section className="card stack"><div className="row"><ShieldCheck/><h3>Post-hackathon validation</h3></div>
        <p>P1-03 and P1-05 need independent offline traffic verification. P1-06 needs two independent human reviews of the benchmark.</p>
        <p className="muted">These checks remain open for production assurance. They do not block hackathon review.</p>
        <h3>Selected project</h3>
        <p>Product readiness is separate from a signed report. Replays and previews cannot close live checks.</p>
        <p>{s.approvals.gateC?.scope==="section"?"Signed section only":"Signed recommendation"} · {s.approvals.gateC?'Yes':'Pending'}</p>
        <p>H2 attempts · {s.decisions.attempts.length}</p>
        <p>Benchmark · {s.benchmark?.status||'Not started'}</p>
        <p>Recorded hosted cost and reservations · ${s.budget.toFixed(3)}</p>
        <p className="muted">The team selected MIT for its own code and the adapted pilot.</p>
      </section>
      <section className="card stack">
        <div className="spread"><h3>Build rehearsal</h3><span className="badge">{rehearsal[0].at.slice(0,10)}</span></div>
        <p className="muted"><strong>{exercised} of 6 exercises passed</strong>. Evidence reviewed at build {rehearsal[0].build}. This rehearsal does not grant project approval. Controlled solver cases and earlier draft versions have their own evidence.</p>
        {rehearsal.map(row=><details key={row.check}>
          <summary className="spread"><b>{row.check}</b><span>{row.status}</span></summary>
          <p>{row.blocker || row.reason}</p><small>{row.owner} · {row.reviewer_role}</small>
          <Raw value={row} title="Evidence record"/>
        </details>)}
      </section>
      <section className="card stack"><h3>Local evidence files</h3><Exports state={s} types={['trace','checks','workflow']}/>
        <datalist id="live-run-ids">{[...new Set<string>(runs.map((a:any)=>a.run_id))].map(id=><option key={id} value={id}/>)}</datalist>
        <small>Public files keep citation locations, hashes and review history. Source passages and model prompts stay on this device.</small>
        <Raw title="Model receipts" value={s.receipts}/><Raw title="Execution history" value={s.run_history}/></section>
    </div></div>
  </>
}
