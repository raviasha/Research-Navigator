import {useState, type ReactNode} from 'react'
import {BookOpen, Download, FileSearch, Link2, Search, ShieldCheck} from 'lucide-react'
import {Cited, Raw, type Props} from './Inspector'
import './manuscript.css'

type View = Props & {children?: ReactNode, onSources?: ()=>void}
type Statement = {id:string, text:string, start:number, end:number, citations:string[], testable:boolean}

function ImportSection({act, busy}: Props) {
  const [title,setTitle]=useState('')
  const [text,setText]=useState('')
  const [error,setError]=useState('')
  const [reading,setReading]=useState(false)
  async function read(file?:File) {
    if(!file) return
    setReading(true)
    setError('')
    try {
      if(file.size>48000 || !/\.(md|txt)$/i.test(file.name)) throw Error()
      const body=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer())
      if(body.length>12000 || body.includes('\0')) throw Error()
      setText(body)
      setTitle(file.name.slice(0,180))
    } catch {
      setError('Choose a readable UTF-8 .txt or .md section up to 12,000 characters.')
    } finally { setReading(false) }
  }
  return <form className="card stack" onSubmit={e=>{
    e.preventDefault()
    void act('manuscript_import',{title,text,permitted:new FormData(e.currentTarget).has('permitted')})
  }}>
    <h3>Bring a section to review</h3>
    <p className="muted">Paste a passage from a report or upload plain text. Keep the citations in place. The original stays available after edits.</p>
    <label>Upload a section · .txt or .md
      <input type="file" accept=".txt,.md" disabled={busy||reading}
        onChange={e=>{const file=e.target.files?.[0]; e.target.value=''; void read(file)}}/>
    </label>
    {error&&<p role="alert" className="error">{error}</p>}
    <label>Section title<input name="title" required maxLength={180} value={title}
      placeholder="e.g. Memory retrieval · results" onChange={e=>setTitle(e.target.value)}/></label>
    <label>Manuscript text<textarea name="text" rows={8} required maxLength={12000}
      value={text} onChange={e=>setText(e.target.value)}
      placeholder="Include the claims, citations and any links to published code."/></label>
    <small>{text.length.toLocaleString()} / 12,000 characters · up to 80 statements</small>
    <label><input name="permitted" type="checkbox" required/>I have permission to review this text locally</label>
    <div className="row"><button className="primary" disabled={busy||reading}><FileSearch/>Review section</button>
      <small>Local rules only · no model calls</small>
    </div>
  </form>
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
  const matches=m.matches?.claim===row.id?m.matches:null
  const [selected,choose]=useState('')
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
        <label><input type="radio" checked={selected===r.id} onChange={()=>choose(r.id)}
          name={'link-'+row.id} disabled={busy||s.role!=='reviewer'}/>
          {s.sources.find((d:any)=>d.id===r.source_id)?.title} · {r.locator}</label>
        <small>Rank {r.rank} · {r.score.toFixed(2)}</small>
        <Cited state={s} id={r.id}/>
      </div>)}
      {!!matches.rows.length&&s.role!=='reviewer'&&<small>Switch to Sam to record a link.</small>}
    </div>}
    {s.role==='reviewer'&&(current||matches)&&<form className="stack" key={current?.at||'new'} onSubmit={e=>{
      e.preventDefault()
      const fields=new FormData(e.currentTarget)
      void act('manuscript_link',{claim:row.id,passage:selected||current?.passage,relation,reason:fields.get('reason')})
    }}>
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

function saveSummary(summary:string){
  const url=URL.createObjectURL(new Blob([summary],{type:'text/plain;charset=utf-8'}))
  const a=document.createElement('a')
  a.href=url
  a.download='verification-summary.txt'
  a.click()
  window.setTimeout(()=>URL.revokeObjectURL(url),1500)
}

function Statements({state:s,act,busy}:Props) {
  const m=s.manuscript
  const [active,activate]=useState(m.claims[0].id)
  const row:Statement=m.claims.find((c:Statement)=>c.id===active)||m.claims[0]
  const link=m.links[row.id]
  const source=link&&s.sources.find((d:any)=>d.id===link.source)
  const issues=[...m.findings,...(m.audit?.findings||[]).filter((f:any)=>f.origin==='model')]
    .filter((f:any)=>f.claim_id===row.id)
  return <section className="card stack">
    <div className="spread"><h3>Review statements</h3>
      <span className="badge">{Object.keys(m.links).length} of {m.claims.length} linked</span>
    </div>
    <p className="muted">Check the automatic sentence breaks and citation markers against the original. Select a statement to inspect its evidence.</p>
    <div className="ms-list">
      {m.claims.map((c:Statement,i:number)=><button key={c.id} aria-pressed={c.id===row.id}
        onClick={()=>activate(c.id)}>
        <b>{i+1}</b><span>{c.text}</span><small>{m.links[c.id]?.relation||'Unlinked'}</small>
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
    </div>}
    {issues.map((f:any,i:number)=><div key={i} className={f.severity==='critical'?'error':'notice'}>
      <b>{f.origin==='model'?'AI':'Rule'} · {f.category} · {f.severity}</b>
      <p>{f.rationale}</p>
      {f.repair&&<p><del>{f.repair.before}</del> → <ins>{f.repair.after||'Remove this text'}</ins></p>}
    </div>)}
    {!issues.length&&<small>No current flags for this statement. Review the meaning and evidence manually.</small>}
    <FigureCheck key={row.id} state={s} act={act} busy={busy} row={row}/>
    <LinkPassage key={row.id+(link?.at||"")} state={s} act={act} busy={busy} row={row}/>
  </section>
}

function LocalReview({state:s,act,busy}:Props) {
  const m=s.manuscript
  const unavailable=s.role!=='reviewer'?'Switch to Sam to request local checks.':
    s.mode!=='live'?'For AI checks, choose Live before reviewing the source workflow. Switching modes resets Gate A.':
      !Object.keys(m.links).length?'Link a passage first.':null
  return <section className="card stack">
    <div className="spread"><h3>Local AI review</h3>
      <span className="badge">{m.running?'In progress':m.audit?.complete?'Completed':m.audit?'Incomplete':'Pending'}</span></div>
    <p>Three separate calls to {s.models?.local||'the same local model'} assess reasoning, style and citation links on one frozen version. No hosted calls.</p>
    {m.audit?.audits.map((a:any)=><details key={a.auditor} className="rn-tile">
      <summary>{a.auditor} · {a.verdict}</summary>
      <p>{a.rationale}</p><Raw title="Review record" value={a}/>
    </details>)}
    {m.attempts.length>0&&<Raw title="Attempts and local receipts" value={m.attempts}/>}
    {m.audit_error&&<p className="error">{m.audit_error}</p>}
    {m.audit&&!m.audit.complete&&!m.audit_error&&<p className="notice">Review incomplete. Check local model availability and retry with a short section.</p>}
    {unavailable?<small>{unavailable}</small>:
      <button disabled={busy} onClick={()=>act('manuscript_audit',{confirm:true})}>
        <ShieldCheck/>{m.running?'Reviewing…':'Run three local checks'}
      </button>}
  </section>
}

function Changes({state:s,act,busy}:Props) {
  const m=s.manuscript
  return <section className="card stack">
    <h3>Human review</h3>
    <details><summary>View original section</summary><pre>{m.original}</pre></details>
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
      <details><summary>Correct the section</summary>
        <form className="stack" onSubmit={e=>{
          e.preventDefault()
          const d=new FormData(e.currentTarget)
          void act('manuscript_revise',{text:d.get('text'),reason:d.get('reason')})
        }}>
          <label>Revised section<textarea name="text" required maxLength={12000} rows={8} defaultValue={m.text}/></label>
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
      {m.stale&&<p className="notice">Source review has changed. Recheck links before relying on earlier findings.</p>}
      <div className="ms-grid" key={m.version}>
        <Statements {...props}/>
        <div className="stack">
          <SourceHelp {...props} onSources={onSources}/>
          <LocalReview {...props}/>
          <Changes {...props}/>
        </div>
      </div>
      {!!m.repositories.length&&<section className="card stack">
        <h3>Referenced repositories</h3>
        {m.repositories.map((r:string)=><code key={r}>{r}</code>)}
        <small>Links found in the section are unverified. No repository is fetched or executed from this text.</small>
      </section>}
    </>}
    {children}
    {m&&<section className="card stack">
      <div className="spread"><h3>Verification report</h3><span className="badge">Local only</span></div>
      <pre className="ms-report">{m.report}</pre>
      {m.download&&<div className="row"><button onClick={()=>saveSummary(m.download)}>
        <Download/>Save redacted summary</button><small>Plain text · excludes manuscript, notes and model prose</small></div>}
    </section>}
  </div>
}
