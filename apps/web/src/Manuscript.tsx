import {useState, type ReactNode} from 'react'
import {BookOpen, Download, FileSearch, Link2, Search, ShieldCheck} from 'lucide-react'
import {Cited, Raw, type Props} from './Inspector'
import './manuscript.css'
import {ClaimPilot} from './PilotLab'

type View = Props & {children?: ReactNode, onSources?: ()=>void}
type Statement = {id:string, text:string, start:number, end:number, citations:string[], testable:boolean, page?:number}

function ImportSection({act, busy}: Props) {
  const [title,setTitle]=useState('')
  const [text,setText]=useState('')
  const [error,setError]=useState('')
  const [upload,setUpload]=useState<{data:string,filename:string}|null>(null)
  const [reading,setReading]=useState(false)
  async function read(file?:File) {
    if(!file) return
    setReading(true)
    setError('')
    try {
      if(!file.size||file.size>10*1024*1024||!/\.(pdf|md|txt)$/i.test(file.name))throw Error()
      const data=await new Promise<string>((resolve,reject)=>{
        const r=new FileReader()
        r.onload=()=>resolve(String(r.result).split(',')[1])
        r.onerror=()=>reject(r.error)
        r.readAsDataURL(file)
      })
      setUpload({data,filename:file.name})
      setTitle(file.name.slice(0,180))
    } catch {
      setUpload(null)
      setError('Choose a searchable PDF or UTF-8 text file up to 10 MiB.')
    } finally { setReading(false) }
  }
  return <form className="card stack" onSubmit={e=>{
    e.preventDefault()
    void act('manuscript_import',{title,...(upload||{text}),permitted:new FormData(e.currentTarget).has('permitted')})
  }}>
    <h3>Upload a research paper</h3>
    <p className="muted">Review a whole paper or paste one section. Extraction runs on this computer. Check equations and tables against the original PDF.</p>
    <label>Full paper · PDF, TXT or Markdown
      <input type="file" accept=".pdf,.txt,.md" disabled={busy||reading}
        onChange={e=>{const file=e.target.files?.[0]; e.target.value=''; void read(file)}}/>
    </label>
    {error&&<p role="alert" className="error">{error}</p>}
    <small>10 MiB · 300,000 characters · 3,000 statements. Scanned pages require OCR first.</small>
    {upload&&<div className="row"><b>{upload.filename}</b><button type="button" onClick={()=>setUpload(null)}>Remove file</button></div>}
    <label>{upload?'Paper title':'Section title'}<input name="title" required maxLength={180} value={title}
      placeholder="e.g. Memory retrieval · results" onChange={e=>setTitle(e.target.value)}/></label>
    {!upload&&<><label>Manuscript text<textarea name="text" rows={8} required maxLength={12000}
      value={text} onChange={e=>setText(e.target.value)}
      placeholder="Include the claims, citations and any links to published code."/></label>
    <small>{text.length.toLocaleString()} / 12,000 characters · up to 80 statements</small></>}
    <label><input name="permitted" type="checkbox" required/>I have permission to review this text locally</label>
    <div className="row"><button className="primary" disabled={busy||reading}><FileSearch/>{upload?"Review paper":"Review section"}</button>
      <small>Local rules only · no model calls</small>
    </div>
  </form>
}

function Literature({state:s,act,busy}:Props) {
  const m=s.manuscript
  const [year,setYear]=useState(String(m.lookup_plan?.year||""))
  const [consent,setConsent]=useState(false)
  const run=m.lookups?.at(-1)
  const plan=m.lookup_plan
  const blocked=s.offline||s.private
  return <section className="card stack">
    <h3>Discover earlier research</h3>
    <p>Review suggested searches from the original bibliography and topic. Only papers from earlier years are eligible. Source coverage is limited.</p>
    {run&&<details open><summary>{run.status} · {run.added} added before Gate A</summary>
      {run.log.map((r:any,i:number)=><p key={i}>{r.query.title} · <b>{r.status}</b> {r.title} {r.year}</p>)}
      <small>Review the candidates in the source library. Check the PDF version and publication date before admission.</small>
    </details>}
    {m.running?.kind==='literature'&&<p role="status">Searching public sources… Changing the project will discard late results.</p>}
    {s.approvals.gateA?<small>Library reviewed. Use a separate project for another search.</small>:
    s.role!=='reviewer'?<small>Switch to Sam to preview literature searches.</small>:<>
      <label>Publication year of this paper<input type="number" min="1900" max={new Date().getFullYear()} value={year} onChange={e=>{setYear(e.target.value);setConsent(false)}}/></label>
      <button disabled={busy||!year} onClick={()=>{setConsent(false);act("manuscript_plan",{year:Number(year)})}}>Preview searches locally</button>
      {plan&&plan.year===Number(year)&&<>
        <ol>{plan.queries.map((q:any,i:number)=><li key={i}>{q.kind} · {q.title}</li>)}</ol>
        {blocked?<small>External search is disabled for private or offline projects.</small>:<>
          <label><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/>This paper is public. Send the displayed queries and cutoff to OpenAlex and fetch open PDFs from ACL, CEUR, PMLR or arXiv.</label>
          <button disabled={busy||!consent} onClick={()=>{setConsent(false);act("manuscript_discover",{public:true})}}>Find up to five public papers</button>
        </>}
      </>}
    </>}
  </section>
}

function SourceHelp({state:s,onSources,busy}:View) {
  const gate=s.approvals.gateA
  return <section className="card stack">
    <div className="spread"><h3>Independent sources</h3>
      <span className="badge">{gate?'Gate A reviewed':'Gate A pending'}</span>
    </div>
    {gate?<p>Use <b>Find passages</b> on a statement to inspect the approved papers. Sam can link an exact passage and record agreement or disagreement.</p>:
      <p>In Workflow, enter a question and add the original cited papers separately. Run ingestion, then ask Sam to review the citations and approve Gate A.</p>}
    {!s.private&&<p className="notice">For confidential work, start in a private project. For local processing in Workflow, select local routes before running it.</p>}
    <div className="row"><button disabled={!onSources||busy} onClick={onSources}><BookOpen/>Open source library</button></div>
    <small>Only evidence admitted at Gate A can be linked. Matching a citation alone cannot establish that a claim is true.</small>
  </section>
}

function LinkPassage({state:s, act,busy, row}:Props & {row:Statement}){
  const m=s.manuscript
  const current=m.links[row.id]
  const candidates=(m.screen?.[row.id]||[]).map((hit:any,i:number)=>({...s.sources.flatMap((d:any)=>d.passages).find((p:any)=>p.id===hit.passage),rank:i+1,score:hit.score})).filter((r:any)=>r.id)
  const matches=m.matches?.claim===row.id?m.matches:candidates.length?{rows:candidates}:null
  const [context,setContext]=useState<string[]>(current?.context||[])
  const [selected,choose]=useState(current?.passage||'')
  const [relation,relate]=useState(current?.relation||'supports')
  if(!s.approvals.gateA)return null
  return <>
    <form className="ms-find row" onSubmit={e=>{
      e.preventDefault()
      const query=new FormData(e.currentTarget).get('query')
      choose('')
      void act('manuscript_search',{claim:row.id,query})
    }}>
      <input aria-label="Passage search terms" type="search" name="query" maxLength={600} required
        defaultValue={matches?.query||row.text.slice(0,600)}/>
      <button disabled={busy}><Search/>Find passages</button>
    </form>
    {matches&&<div className="stack">
      <small>BM25 · {matches.rows.length} matches. A higher search rank indicates closer wording.</small>
      {matches.rows.map((r:any)=><div className="ms-match" key={r.id}>
        <label><input type="radio" checked={selected===r.id} onChange={()=>{choose(r.id);setContext(context.filter(id=>id!==r.id))}}
          name={'link-'+row.id} disabled={busy||s.role!=='reviewer'}/>
          {s.sources.find((d:any)=>d.id===r.source_id)?.title} · {r.locator}</label>
        <small>Rank {r.rank} · {r.score.toFixed(2)}</small>
        <Cited state={s} id={r.id}/>
        {s.role==='reviewer'&&r.id!==selected&&<label><input type="checkbox" checked={context.includes(r.id)} disabled={busy||(!context.includes(r.id)&&context.length>=2)} onChange={e=>setContext(e.target.checked?[...context,r.id]:context.filter(id=>id!==r.id))}/> Include as additional context</label>}
      </div>)}
      {!!matches.rows.length&&s.role!=='reviewer'&&<small>Switch to Sam to record a link.</small>}
    </div>}
    {s.role==='reviewer'&&(current||matches)&&<form className="stack" key={current?.at||'new'} onSubmit={e=>{
      e.preventDefault()
      const fields=new FormData(e.currentTarget)
      void act('manuscript_link',{claim:row.id,passage:selected||current?.passage,relation,context,reason:fields.get('reason')})
    }}>
      {context.map(id=><div key={id}><Cited state={s} id={id}/><button type="button" onClick={()=>setContext(context.filter(x=>x!==id))}>Remove context</button></div>)}
      <label>How does this passage relate to the statement?
        <select name="relation" value={relation} onChange={e=>relate(e.target.value)}>
          <option value="supports">Supports it</option><option value="contradicts">Contradicts it</option>
          <option value="unclear">Unclear or incomplete</option>
          {current&&<option value="unlink">Remove this link</option>}
        </select>
      </label>
      <label>Evidence rationale<input required name="reason" maxLength={4000} placeholder="Describe the scope, metric and limitations"/></label>
      <button disabled={busy||(!selected&&!current)}><Link2/>{relation==='unlink'?'Remove link':'Link passage and recheck'}</button>
    </form>}
  </>
}

function FigureCheck({state:s, row, act,busy}:Props & {row:Statement}){
  const m=s.manuscript
  const [selected,choose]=useState('')
  if(!m.publication)return null
  const link=m.attachments?.[row.id]
  const records=Object.values<any>(m.publication)
  const applied=link&&m.publication[link.receipt]
  const receipt=m.publication[selected]||records[0]
  return <details className="rn-tile">
    <summary>Figure 6 statistics · {applied?'receipt attached':'citation found'}</summary>
    <p>This section cites <i>Same Stats, Different Graphs</i> or its repository. The reproduction checks only the five summary statistics in Figure 6.</p>
    {applied&&<p><b>{applied.result.verdict}</b> · {applied.id.slice(0,10)} · {link.actor} · {link.reason}</p>}
    {!receipt?<p className="muted">Open Reproduce a publication to run and review the calculation first.</p>:
      s.role!=='reviewer'?<p>Sam can associate a reviewed measurement with this statement.</p>:
        <form className="stack" key={link?.at||'new'} onSubmit={e=>{
          e.preventDefault()
          const data=new FormData(e.currentTarget)
          void act('manuscript_attach',{version:m.version,claim:row.id,receipt:receipt.id,
            reason:data.get('reason'),confirm:data.has('applicable')})
        }}>
          <label>Admitted measurement<select value={receipt.id} onChange={e=>choose(e.target.value)}>
            {records.map(r=><option key={r.id} value={r.id}>{r.id.slice(0,10)} · {r.result.verdict}</option>)}
          </select></label>
          <p>{receipt.result.metric}</p>
          <label>Scope of this comparison<input name="reason" maxLength={4000} required
            placeholder="Which part of this statement is tested?"/></label>
          <label><input name="applicable" type="checkbox" required/>I confirm this measurement applies to the selected statement.</label>
          <button disabled={busy}>Attach Figure 6 receipt</button>
        </form>}
  </details>
}

function saveSummary(summary:string, filename="verification-summary.txt"){
  const url=URL.createObjectURL(new Blob([summary],{type:'text/plain;charset=utf-8'}))
  const a=document.createElement('a')
  a.href=url
  a.download=filename
  a.click()
  window.setTimeout(()=>URL.revokeObjectURL(url),1500)
}

function Statements({state:s,act,busy}:Props) {
  const m=s.manuscript
  const [active,activate]=useState(m.claims[0].id)
  const row:Statement=m.claims.find((c:Statement)=>c.id===active)||m.claims[0]
  const [filter,setFilter]=useState('')
  const [scope,show]=useState('all')
  const rows=m.claims.map((c:Statement,i:number)=>({c,i})).filter(({c}:{c:Statement})=>
    c.text.toLowerCase().includes(filter.toLowerCase()) && (scope==='all'||(scope==='flag'&&m.leads?.[c.id]&&!m.links[c.id])||(scope==='test'&&c.testable)||(scope==='open'&&!m.links[c.id])||(scope==='matched'&&m.screen?.[c.id])||(scope==='reviewed'&&m.reviews?.[c.id])))
  const link=m.links[row.id]
  const source=link&&s.sources.find((d:any)=>d.id===link.source)
  const issues=[...m.findings,...((m.reviews?.[row.id]||m.audit)?.findings||[]).filter((f:any)=>f.origin==='model')]
    .filter((f:any)=>f.claim_id===row.id)
  return <section className="card stack">
    <div className="spread"><h3>Review statements</h3>
      <span className="badge">{Object.keys(m.links).length} of {m.claims.length} linked</span>
    </div>
    <p className="muted">Check the automatic sentence breaks and citation markers against the original. Select a statement to inspect its evidence.</p>
    {s.approvals.gateA&&<div className="stack">
      <button disabled={busy} onClick={()=>act('manuscript_scan',{})}><Search/>Find evidence across the paper</button>
      {m.screen&&<small>{Object.keys(m.screen).length} statements with BM25 matches. {Object.keys(m.leads||{}).filter(id=>!m.links[id]).length} possible conflicts to review. Review suggestions before linking. Similar wording alone cannot establish support.</small>}
    </div>}
    <div className="ms-find row"><input aria-label="Filter statements" placeholder="Find a claim or citation" value={filter} onChange={e=>setFilter(e.target.value)}/>
      <select aria-label="Statement group" value={scope} onChange={e=>show(e.target.value)}>
        <option value="all">All statements</option><option value="flag">Possible conflicts</option><option value="test">Possible experiments</option><option value="open">Unlinked</option><option value="matched">Evidence matches</option><option value="reviewed">AI reviewed</option>
      </select>
    </div>
    <small>{rows.length} shown · Select a row to inspect it below</small>
    <div className="ms-list">
      {rows.map(({c,i}:{c:Statement,i:number})=><button key={c.id} aria-pressed={c.id===row.id}
        onClick={()=>activate(c.id)}>
        <b>{i+1}</b><span>{c.page?"p. "+c.page+" · ":""}{c.text}</span><small>{m.links[c.id]?.relation||(m.leads?.[c.id]?'Inspect':'Unlinked')}</small>
      </button>)}
    </div>
    <div className="row">
      <span className="eyebrow">Statement {m.claims.indexOf(row)+1}</span>
      {row.testable&&<span className="badge">Possible experiment</span>}
      <small>Characters {row.start+1}–{row.end}</small>
    </div>
    <blockquote>{row.text}</blockquote>
    <small>{row.citations.length?'Citation markers · '+row.citations.join(' · '):'No citation marker recognized'}</small>
    {link&&<div className="rn-tile stack">
      <b>{source?.title} · {link.locator}</b>
      <small>Registry · {source?.check?.status||'unverified'} · Gate A reviewed</small>
      <p>{link.actor} · {link.relation} · {link.reason}</p>
      <Cited state={s} id={link.passage}/>
      {link.context?.map((id:string)=><Cited key={id} state={s} id={id}/>)}
    </div>}
    {issues.map((f:any,i:number)=><div key={i} className={f.severity==='critical'?'error':'notice'}>
      <b>{f.origin==='model'?'AI':'Rule'} · {f.category} · {f.severity}</b>
      <p>{f.rationale}</p>
      {f.repair&&<p><del>{f.repair.before}</del> → <ins>{f.repair.after||'Remove this text'}</ins></p>}
    </div>)}
    {!issues.length&&<small>No current flags for this statement. Review the meaning and evidence manually.</small>}
    {!link&&m.leads?.[row.id]?.map((lead:any,i:number)=><div key={i} className="notice">
      <b>Unconfirmed · {lead.category}</b><p>{lead.reason}</p><Cited state={s} id={lead.passage}/>
    </div>)}
    <FigureCheck key={row.id} state={s} act={act} busy={busy} row={row}/>
    <LinkPassage key={row.id+(link?.at||"")} state={s} act={act} busy={busy} row={row}/>
    {m.paper&&<LocalReview state={s} act={act} busy={busy} claim={row.id}/>}
    {m.paper&&s.lab&&<ClaimPilot key={row.id} state={s} act={act} busy={busy} selected={row.id}/>}
  </section>
}

function LocalReview({state:s,act,busy,claim}:Props & {claim?:string}) {
  const m=s.manuscript
  const audit=claim?m.reviews?.[claim]:m.audit
  const unavailable=s.role!=='reviewer'?'Switch to Sam to request local checks.':
    s.mode!=='live'?'For AI checks, choose Live before reviewing the source workflow. Switching modes resets Gate A.':
      (claim?!m.links[claim]:!Object.keys(m.links).length)?'Link a passage first.':null
  return <section className="card stack">
    <div className="spread"><h3>Local AI review {claim?'· selected statement':''}</h3>
      <span className="badge">{m.running?'In progress':audit?.complete?'Completed':audit?'Incomplete':'Pending'}</span></div>
    <p>Three separate calls to {s.models?.local||'the same local model'} assess reasoning, style and citation links on {claim?'this statement and its linked passages':'one frozen version'}. No hosted calls.</p>
    {audit?.audits.map((a:any)=><details key={a.auditor} className="rn-tile">
      <summary>{a.auditor} · {a.verdict}</summary>
      <p>{a.rationale}</p><Raw title="Review record" value={a}/>
    </details>)}
    {m.attempts.length>0&&<Raw title="Attempts and local receipts" value={m.attempts}/>}
    {m.audit_error&&<p className="error">{m.audit_error}</p>}
    {audit&&!audit.complete&&!m.audit_error&&<p className="notice">Review incomplete. Check local model availability and retry with a short section.</p>}
    {unavailable?<small>{unavailable}</small>:
      <button disabled={busy} onClick={()=>act('manuscript_audit',{confirm:true,claim})}>
        <ShieldCheck/>{m.running?'Reviewing…':'Run three local checks'}
      </button>}
  </section>
}

function Changes({state:s,act,busy}:Props) {
  const m=s.manuscript
  return <section className="card stack">
    <h3>Human review</h3>
    <details><summary>View original text</summary><pre>{m.original}</pre></details>
    {!!m.changes.length&&<Raw title="Revision reasons and before/after counts" value={m.changes}/>}
    {m.note&&<p>{m.note.actor} · {m.note.reason}</p>}
    {s.role!=='reviewer'?<small>Switch to Sam to annotate the findings or correct the text.</small>:<>
      <details><summary>Record a reviewer note</summary>
        <form className="stack" onSubmit={e=>{
          e.preventDefault()
          void act('manuscript_note',{reason:new FormData(e.currentTarget).get('reason')})
        }}>
          <label>Decision and rationale<textarea rows={3} required name="reason" maxLength={4000}
            defaultValue={m.note?.reason}/></label>
          <button disabled={busy}>Save review note</button>
        </form>
      </details>
      <details><summary>Correct the text</summary>
        <form className="stack" onSubmit={e=>{
          e.preventDefault()
          const d=new FormData(e.currentTarget)
          void act('manuscript_revise',{text:d.get('text'),reason:d.get('reason')})
        }}>
          <label>Revised section<textarea name="text" required maxLength={m.paper?300000:12000} rows={8} defaultValue={m.text}/></label>
          <label>Revision reason<input name="reason" required maxLength={4000}/></label>
          <small>Earlier evidence and reviews stay in History. Relink sources and request fresh AI checks for the revision.</small>
          <button disabled={busy}>Save revision and recheck rules</button>
        </form>
      </details>
    </>}
  </section>
}

export function Manuscript({state:s, act, busy, onSources, children}:View){
  const m=s.manuscript
  const signed=!!s.approvals.gateC
  const props={state:s,act,busy:busy||!!s.running||!!m?.running||signed}
  return <div className="ms-wrap stack" key={s.id}>
    <header>
      <div className="eyebrow">Verify research · local review</div>
      <h2>{m?.title||'Check an existing manuscript'}</h2>
    </header>
    <aside className="rn-tile">
      <b>Automatic discovery · Corrections withheld</b>
      <p><a href="/automatic-comparison.html" target="_blank" rel="noreferrer">Inspect the original-only rerun and all ten retrieved papers</a> · Two flags found, one audit incomplete.</p>
      <p>Earlier comparison with preselected sources. Compare one Astra prompt, Navigator with earlier sources and Navigator with numerical challenges. A single prompt with those same sources also flagged both errors.</p>
      <a href="/verification.html" target="_blank" rel="noreferrer">Explore the three-way comparison and download evidence</a>
    </aside>
    <details className="rn-tile">
      <summary>Separate example · Checks with corrections available</summary>
      <p>A corrected sentiment table gives seven counterexamples in ten comparisons. Both Astra and the single-prompt baseline detected both published issues.</p>
      <a href="/verification-benchmark.html" target="_blank" rel="noreferrer">Inspect the measurements and matched benchmark</a>
    </details>
    {signed&&<p className="notice">This recommendation is signed. Start a new project to review another document.</p>}
    {!m&&!signed&&<div className="ms-grid">
      <ImportSection {...props}/>
      <div className="stack">
        <SourceHelp {...props} onSources={onSources}/>
        <section className="card stack"><h3>What you can check</h3>
          <p>Trace statements to exact passages, investigate conflicting results and test measurable claims with local pilots.</p>
          <p className="muted">The review is advisory. It cannot approve a study or sign a recommendation.</p>
        </section>
      </div>
    </div>}
    {m&&<>
      {m.paper&&<Literature {...props} key={m.id}/>}
      {m.stale&&<p className="notice">Source review has changed. Recheck links before relying on earlier findings.</p>}
      <div className="ms-grid" key={m.version}>
        <Statements {...props}/>
        <div className="stack">
          <SourceHelp {...props} onSources={onSources}/>
          {!m.paper&&<LocalReview {...props}/>}
          {m.paper&&<section className="card stack"><h3>Paper coverage</h3>
            <strong>{m.paper.pages} page(s) · {m.claims.length} statements</strong>
            <p>{Object.keys(m.links).length} linked · {Object.values<any>(m.reviews||{}).filter(v=>v.complete).length} reviewed by all three local auditors</p>
            {m.screen&&<strong>{Object.keys(m.leads||{}).filter(id=>!m.links[id]).length} possible conflicts · filter statements to inspect</strong>}
            <small>Check page boundaries, numbers and reference entries. Statements without a review stay unresolved. Corrected text requires new links.</small>
          </section>}
          <Changes {...props}/>
        </div>
      </div>
      {!!m.repositories.length&&<section className="card stack">
        <h3>Referenced repositories</h3>
        {m.repositories.map((r:string)=><code key={r}>{r}</code>)}
        <small>Links found in the section are unverified. No repository is fetched or executed from this text.</small>
      </section>}
    </>}
    {!m?.paper&&children}
    {m&&<section className="card stack">
      <div className="spread"><h3>Verification report</h3><span className="badge">Local only</span></div>
      <pre className="ms-report">{m.report}</pre>
      {m.download&&<details className="rn-tile"><summary>Download evidence-backed report</summary>
        <p>Includes manuscript text, cited passages, judgments and reviewer notes. Keep this copy local and respect source permissions.</p>
        <button disabled={!!m.running} onClick={()=>saveSummary(m.report,"verification-evidence.txt")}><Download/>Download full report</button>
      </details>}
      {m.download&&<div className="row"><button onClick={()=>saveSummary(m.download)}>
        <Download/>Save redacted summary</button><small>Plain text · excludes manuscript, notes and model prose</small></div>}
    </section>}
  </div>
}
