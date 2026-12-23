import {Planning} from "./Planning"
import {Assisted} from "./Assisted";
import {LocalPicker} from "./AssistantChoice"
import Experiment from "./Experiment"
import {Prompt,gateQuestions} from "./ResearchGuide"
import EvidenceCoverage,{decisions} from "./EvidenceCoverage"
import ReviewRounds from "./ReviewRounds"
import {GraphReview,RouteEvidence} from './SectionReview'
import {useState,type FormEvent} from 'react'
import {ArrowUpRight, Check, ChevronRight, FileText, LibraryBig, MessageSquare, Search, SlidersHorizontal, UploadCloud} from 'lucide-react'
import {type Act,type State} from './api'
import {names,type Kind} from './graph'
import {Results,Release} from './Results'
import Shortlist from './Shortlist'
import Benchmark from './Benchmark'
import './inspector.css'

export type Props={state:State,act:Act,busy:boolean,onTrace?:(target:import('./Evidence').Trace)=>void}
type Inspect=Props & {selected:string,section:string,openNode?:(id:string)=>void}
const json=(v:any)=>JSON.stringify(v,null,2)
const label=(k:Kind)=>names[k]
export function Raw({value,title='View JSON'}:{value:any,title?:string}){
  return <details className="rn-raw"><summary>{title}</summary><pre>{json(value)}</pre></details>
}
export function Cited({state,id}:{state:State,id:string}){
  for(const src of state.sources){
    const at=src.passages.findIndex((v:any)=>v.id===id)
    if(at<0) continue
    const p=src.passages[at]
    return <details className="rn-pass"><summary><span>Show cited passage</span><ArrowUpRight size={14}/></summary>
      <strong>Exact passage</strong><p className="muted">{src.title} · {p.locator}</p>
      <blockquote>{p.text}</blockquote>
      <details><summary>Surrounding text</summary>{src.passages.slice(Math.max(0,at-1),at+2).map((x:any)=><p key={x.id}>{x.text}</p>)}</details>
      <small>{p.id}</small>
    </details>
  }
  return <span className="error">Passage unavailable</span>
}
function fields(e:FormEvent<HTMLFormElement>){
  e.preventDefault()
  return Object.fromEntries(new FormData(e.currentTarget))
}
const bibliography=['title','authors','year','doi','url']
function Metadata({source}:{source?:any}){
  return <>{bibliography.map(k=><label key={k}>{k==='doi'?'DOI':k==='url'?'Canonical URL':k[0].toUpperCase()+k.slice(1)}
    <input name={k} defaultValue={source?.[k]||''} maxLength={500}/></label>)}</>
}
function Source({state,src,act}:Props&{src:any}){
  const [page,go]=useState(0)
  const id=src.id,pass=src.passages[page],reviewer=state.role==='reviewer'
  const [filter,setFilter]=useState('')
  return <details className={'rn-source'+(src.excluded?' excluded':'')}>
    <summary><FileText size={18}/><span><b>{src.title}</b>
      <small>{src.year} · {src.passages.length} passages · {src.excluded?'Excluded':src.fixture?'Exercise':src.check?.status||'Unchecked'}</small></span><ChevronRight size={15}/></summary>
    <div className="stack">
      <small>{src.filename} · {src.hash.slice(0,16)}</small>
      {src.fixture&&<p className="notice">Revision 4 summary for preview. Import the paper for live review.</p>}
      {src.errors.map((v:any,i:number)=><p className="error" key={i}>{v.page} {v.reason}</p>)}
      {pass&&<><label>Find a passage<input type="search" value={filter} onChange={e=>{setFilter(e.target.value);const i=src.passages.findIndex((p:any)=>p.text.toLowerCase().includes(e.target.value.toLowerCase()));if(i>=0)go(i)}}/></label>
        <div className="row"><button disabled={!page} onClick={()=>go(page-1)}>Previous</button>
          <small>{page+1} / {src.passages.length}</small><button disabled={page+1===src.passages.length} onClick={()=>go(page+1)}>Next</button></div>
        <small>{pass.locator}</small><blockquote>{pass.text}</blockquote>
        <button onClick={()=>act('reject',{id,passage:pass.id})}>{src.rejected?.includes(pass.id)?'Restore passage':'Reject passage'}</button></>}
      <details><summary>Bibliographic details</summary><form className="stack" onSubmit={e=>act('metadata',{id,...fields(e)})}>
        <Metadata source={src}/><button>Save metadata revision</button></form></details>
      <button onClick={()=>act('verify',{id})}>{state.private||state.offline?'Record offline skip':'Check DOI in Crossref'}</button>
      {src.check&&<div><b>{src.check.status}</b> · {src.check.mode} {src.check.reason}
        {src.check.differences?.map((k:string)=><p className="error" key={k}>{k} · {src.check.original[k]} → {src.check.registry[k]}</p>)}
        <Raw value={src.check} title="Compare records"/></div>}
      {src.resolution&&<Raw value={src.resolution} title="Identity decision"/>}
      {reviewer&&<form className="stack" onSubmit={e=>act('resolve',{id,...fields(e)})}>
        <label>Local identity evidence<textarea name="reason" required placeholder="Document version, locator and resolution"/></label>
        <button>Record local decision</button></form>}
      <button onClick={()=>act('exclude',{id})}>{src.excluded?'Restore source':'Exclude source'}</button>
    </div>
  </details>
}

const constraints={comparison:'Comparison',outcome:'Outcome',effect:'Effect that matters',setting:'Setting',tools:'Available tools',time:'Time limit',cost:'Cost ceiling',terms:'Search terms',databases:'Databases',dates:'Search dates',criteria:'Inclusion and exclusion decisions',inaccessible:'Inaccessible studies'}
function Corpus(p:Props){
  const {state:s,act}=p
  const [message,msg]=useState('')
  const [editing,setEditing]=useState(!s.question)
  async function upload(e:FormEvent<HTMLFormElement>){
    const form=e.currentTarget
    const {file,...metadata}=fields(e)
    if(!(file instanceof File)||file.size>12000000){msg('Select a PDF or text file up to 12 MB.');return}
    const reader=new FileReader()
    reader.onload=async()=>{
      const res=await act('upload',{filename:file.name,metadata,data:String(reader.result).split(',')[1]})
      if(res){form.reset();msg('Saved a new source revision.')}
    }
    reader.onerror=()=>msg('Unable to read this file.')
    reader.readAsDataURL(file)
  }
  return <>
    <div className="rn-heading"><b>Research question</b><button title="Edit question and constraints" aria-label="Edit question and constraints" onClick={()=>setEditing(!editing)}><SlidersHorizontal size={15}/></button></div>
    {editing?<form className="stack" onSubmit={async e=>{const {question,...limits}=fields(e);if(await act('question',{question,limits}))setEditing(false)}}>
      <label>Question<textarea required defaultValue={s.question} rows={3} name="question"/></label>
      <details><summary>Study limits & search log</summary>{Object.entries(constraints).map(([k,v])=><label key={k}>{v}<input name={k} defaultValue={s.limits[k]}/></label>)}</details>
      <button className="primary">Save question</button>
    </form>:<p className="rn-question">{s.question}</p>}
    <div className="rn-heading"><b>Source library</b><small>{s.sources.filter((x:any)=>!x.excluded).length} active</small></div>
    <div className="rn-library">{s.sources.map((src:any)=><Source key={src.version} src={src} {...p}/>)}</div>
    {!!s.duplicates.length&&<Raw value={s.duplicates} title="Duplicates skipped"/>}
    <details className="rn-upload"><summary><UploadCloud size={17}/> Add a paper</summary>
      <form className="stack" onSubmit={upload}>
        <label>Readable PDF or UTF-8 text<input type="file" name="file" accept=".pdf,.txt" required/></label><Metadata/>
        {!s.private&&<label className="row"><input type="checkbox" name="private"/> Make this project private permanently</label>}
        <button className="primary">Upload to this device</button>
        {message&&<small>{message}</small>}
      </form>
      {!s.private&&<button onClick={()=>act('sample')}><LibraryBig/> Import prepared PDFs</button>}
    </details>
  </>
}

function SearchPanel({state:s,act}:Props){
  const search=s.retrieval.at(-1)
  return <div className="stack">
    <form className="stack" onSubmit={e=>act('search',fields(e))}>
      <label>Search approved passages<input name="query" type="search" required defaultValue={search?.query||s.question}/></label>
      <button><Search/> Search BM25</button>
    </form>
    {search&&<><b>{search.matches.length?search.matches.length+' matches':'Insufficient evidence'}</b>
      {search.matches.map((m:any)=><div className="rn-tile" key={m.id}>
        <b>#{m.rank} · BM25 {m.score.toFixed(3)}</b>
        <p>{m.text.slice(0,135)}…</p><Cited state={s} id={m.id}/>
        <button onClick={()=>act('reject',{id:m.source_id,passage:m.id})}>Reject and recheck</button>
      </div>)}<Raw value={s.retrieval} title="Index settings & query history"/></>}
  </div>
}

export function Logic({state:s,act}:Props){
  const [buffer,update]=useState<string|null>(null), [error,fail]=useState('')
  const proposed=s.nodes.filter((n:any)=>n.kind==='graph').flatMap((n:any)=>s.results[n.id]?.rules||[])
  const held=s.nodes.filter((n:any)=>n.kind==='graph').flatMap((n:any)=>(s.results[n.id]?.held_rules||[]).map((h:any)=>({...h,branch:n.id})))
  const value=buffer??json(s.logic?.rules||proposed)
  const solve=(e:FormEvent<HTMLFormElement>)=>{
    const data=fields(e)
    const exclusions=held.map((h:any,i:number)=>({id:h.id,reason:data['exclude-'+i]}))
    try{const rules=JSON.parse(value);fail('');void act('rules',{rules,reason:data.reason,exclusions})}
    catch{fail('Enter valid JSON.')}
  }
  return <div className="stack">
    <b>Scoped rules · Z3</b>
    <p className="muted">Only compare the same metric under identical conditions. Inspect the translation before solving.</p>
    <div className="row">{s.mode==='preview'&&!proposed.length&&!held.length&&<button onClick={()=>update(json(s.example))}>Load H2 conflict</button>}
      <button onClick={()=>update(json(proposed))}>Use proposal</button></div>
    {s.mode==='live'&&!held.length&&<small>{proposed.length
      ?'Review all proposed rules. To exclude a translation, edit the graph and record why.'
      :'No numerical rules were proposed. Check both branches and explain whether the empty list is appropriate.'}</small>}
    {s.mode==='preview'&&value.includes('controlled-error')&&<button onClick={()=>{try{update(json(JSON.parse(value).filter((r:any)=>r.claim_id!=='controlled-error')))}catch{fail('Invalid rules')}}}>Remove controlled fault</button>}
    <form className="stack" onSubmit={solve}>
      {held.length>0&&<section className="rn-evidence stack">
       <strong>{held.length} numerical {held.length===1?"comparison":"comparisons"} held for review</strong>
       <p>Check each translation against its passage. To correct one, revise the graph with a supported rule. Explain why the original must stay out of the solver. Gate B still requires separate approval.</p>
       {held.map((h:any,i:number)=><article key={h.branch+h.id} className="stack">
        <b>{h.branch} · {h.rule.metric||"Measurement"} · {h.rule.locator}</b>
        <span>{String(h.rule.left??"?")} − {String(h.rule.right??"?")} {String(h.rule.op)} {String(h.rule.value)} {h.rule.unit}</span>
        <strong>{h.reason}</strong><Cited state={s} id={h.rule.passage_id}/>
        <Raw title="Original translation" value={h.rule}/>
        <label>Reason to exclude comparison {i+1}<textarea required name={"exclude-"+i} maxLength={1000} defaultValue={s.logic?.exclusions?.[i]?.reason} placeholder="Which metric, comparator or condition is unsupported?"/></label>
        <label><input type="checkbox" required/> Exclude comparison {i+1} from this solve</label>
       </article>)}
       <small>Eligible rules for review · {proposed.length}</small>
      </section>}
      <textarea aria-label="Rule JSON" className="rn-code" rows={value==='[]'?2:12} value={value} onChange={e=>update(e.target.value)}/>
      <label>Translation rationale<input name="reason" required placeholder="How did you check the scope?"/></label>
      {error&&<span className="error">{error}</span>}
      <button disabled={s.role!=='reviewer'}>Approve rules and solve</button>
    </form>
    {s.logic&&<div className="rn-tile"><b>Z3 · {s.logic.result.status}</b>
      {s.logic.result.blockers.map((x:string)=><p className="error" key={x}>{x}</p>)}
      <Raw title="Constraints and source IDs" value={s.logic}/></div>}
  </div>
}

function Gate({id,...p}:Props&{id:string}){
  const {state:s,act}=p, a=s.approvals[id],n=s.nodes.find((x:any)=>x.id===id)
  const [scope,choose]=useState('recommendation')
  const section=(a?.scope||scope)==='section'
  const ready=n?.status==='review'&&!s.running
  const canReviewRules=id==='gateB'&&s.reconciliation&&!s.running&&s.approvals.gateA&&
    s.nodes.filter((node:any)=>['matrix','graph'].includes(node.kind)).every((node:any)=>s.results[node.id])
  const evidenceBlocked=id==='gateB'&&(!canReviewRules||!s.logic||s.logic.result.blockers.length>0||s.reconciliation.blockers.length>0)
  const blocks:string[]=s.nodes.filter((n:any)=>n.kind==='audit').flatMap((n:any)=>s.results[n.id]?.blockers||[])
  return <>
    {a?<><p className="success">Approved by {a.actor} · revision {a.revision}</p><Raw title="Decision record" value={a}/></>
      :canReviewRules&&!s.logic?<p className="notice">Review both branches and the rule list. Choose Approve rules and solve before accepting the evidence.</p>
      :!ready&&<p className="notice">Run and review all preceding steps first.</p>}
    {id==='gateA'&&<>{s.sources.map((src:any)=><Source key={src.version} src={src} {...p}/>)}{a&&<SearchPanel {...p}/>}</>}
    {id==='gateB'&&s.reconciliation&&<>
      {s.reconciliation.blockers.map((x:string)=><p className="error" key={x}>{x}</p>)}
      {s.nodes.filter((n:any)=>n.kind==="graph").map((node:any)=>{
        const graph=s.results[node.id]
        return graph?.edges?.filter((e:any)=>e.type==="contradicts"||e.type==="qualifies").map((e:any,i:number)=>{
          const conflict=e.type==="contradicts"
          const claim=graph.nodes.find((n:any)=>n.id===e.target)
          const src=s.sources.find((paper:any)=>paper.passages.some((v:any)=>v.id===e.passage_id))
          return <div className="rn-tile stack" key={node.id+"-"+i}>
            <b>{conflict?"Review contradictory evidence":"Review a qualification"}</b>
            <p>{claim?.label}</p>
            <small>{src?.title} · {e.locator} · {node.id}</small>
            {p.onTrace&&<button onClick={()=>p.onTrace?.({view:"graph",branch:node.id,claim:e.target,edge:graph.edges.indexOf(e)})}>
              {conflict?"Inspect conflicting passage":"Inspect qualifying passage"}</button>}
          </div>
        })
      })}
      <Raw value={s.reconciliation.warnings} title={s.reconciliation.warnings.length+' review notes'}/>
      {canReviewRules&&<Logic key={s.revision} {...p}/>}
    </>}
    {id==='gateC'&&<>
      <Planning state={s} busy={p.busy} act={act}/>
      {s.nodes.filter((n:any)=>n.kind==="experiment").map((n:any)=><div key={n.id}><b>Experimental validation · {s.results[n.id]?.decision||"review pending"}</b><p>{s.results[n.id]?.reason}</p>{s.results[n.id]&&<Raw title="View result and limits" value={s.results[n.id]}/>}</div>)}
      {!a&&<label>Sign-off scope<select value={scope} onChange={e=>choose(e.target.value)}>
        <option value="recommendation">Recommendation and roadmap</option>
        <option value="section">Section only</option></select></label>}
      {s.nodes.filter((n:any)=>n.kind==='synthesis'&&s.results[n.id]).map((n:any)=>
        <div key={n.id} className="stack"><p>{s.results[n.id].text}</p>
          <GraphReview state={s} draft={s.results[n.id]}/>
          {s.results[n.id].gaps?.map((q:string,i:number)=><details key={i}><summary>{q}</summary>
          {s.results[n.id].gap_evidence?.[i]?<Raw title="Review evidence links and scope" value={s.results[n.id].gap_evidence[i]}/>:<p className="error">Link this gap in Results and rerun audits.</p>}</details>)}
        </div>)}
      {section?<p>Section only · Covers the reviewed text and evidence. No priority ranking, pilot or study approval.</p>:<>
      <p>Sign only this version of the recommendation, grades and plan. Study execution requires separate approval.</p>
      {(!s.decisions.bundle.reviewed||!s.decisions.bundle.ranking.every((r:any)=>r.binding?.claim)||!s.decisions.resolution)&&<p className="notice">Link each opportunity to a claim, review grades and record the pilot decision in Opportunities.</p>}
      <Raw title="Review shortlist and roadmap" value={s.decisions.bundle}/></>}
      {blocks.map((v,i)=><p className="error" key={i}>{v}</p>)}
    </>}
    {!a&&<form className="stack" onSubmit={e=>{const data=fields(e);const payload=Object.fromEntries(Object.entries(data).filter(([k])=>!k.startsWith('coverage-')&&!k.startsWith('why-')));const form=new FormData(e.currentTarget);void act('approve',{...payload,id,coverage:id==='gateC'&&!s.iterative?Object.fromEntries(Object.entries(s.coverage||{}).map(([key,rows])=>[key,decisions(form,rows as any[])])):undefined,...(id==='gateC'?{scope}:{}),ack:!!data.ack})}}>
      {id==='gateC'&&!s.iterative&&s.role==='reviewer'&&Object.keys(s.coverage||{}).map(k=><EvidenceCoverage key={k} state={s} id={k}/>)}
      {id==='gateB'&&['matrix','graph'].map(kind=>{
        const choices=s.nodes.filter((n:any)=>n.kind===kind)
        return choices.length>1&&<label key={kind}>Primary {kind} for synthesis
          <select name={kind} required defaultValue=""><option disabled value="">Select reviewed output</option>
            {choices.map((n:any)=><option key={n.id}>{n.id}</option>)}
          </select></label>
      })}
      {s.guided?<label key={id}>Review question<textarea name="review_question" maxLength={1600} required defaultValue={gateQuestions[id]}/></label>:<Prompt key={id} text={gateQuestions[id]}/>}
      <label>Decision reason<textarea disabled={!ready} name="reason" required rows={2} placeholder="What did you verify?"/></label>
      {id!=='gateA'&&<label className="row"><input type="checkbox" name="ack"/> Acknowledge warnings</label>}
      {s.role!=='reviewer'&&<p className="muted">Switch to Sam to record a review.</p>}
      <button className="primary" disabled={!ready||evidenceBlocked||s.role!=='reviewer'||(id==='gateC'&&(s.mode!=='live'||!!blocks.length||(!section&&!s.decisions.bundle.reviewed)))}>
        <Check/>{id==='gateA'?'Approve corpus':id==='gateB'?'Approve evidence':section?'Sign section only':'Sign recommendation'}</button>
    </form>}
  </>
}
function Artifact({s,id,act}:{s:State,id:string,act:Act}){
  const [mode,tab]=useState('Inspect'),[error,fail]=useState('')
  const value=s.results[id]
  const kind=s.nodes.find((n:any)=>n.id===id)?.kind
  const editable=['matrix','graph','synthesis'].includes(kind)
  if(!value)return <p className="muted">This step has no current output. Run the workflow to populate its outgoing edges.</p>
  const rows=value.rows||value.claims||value.edges||value.sources||value.audits
  return <>
    <div className="tabs">{['Inspect','JSON',...(editable?['Revise']:[])].map(x=><button key={x} aria-selected={mode===x} onClick={()=>tab(x)}>{x}</button>)}</div>
    {editable&&<details><summary>Schema and restore</summary>
      <form className="stack" onSubmit={e=>{const d=fields(e);void act('schema',{id,required:String(d.required).split(',').map(k=>k.trim()),reason:d.reason})}}>
        <label>Required output fields<input name="required" defaultValue={(s.schemas[id]?.required||Object.keys(value)).join(', ')} required/></label>
        <small>These requirements supplement the built-in type and citation checks.</small>
        <label>Schema change reason<input name="reason" required/></label>
        <button>Validate schema revision</button>
      </form>
      <form className="stack" onSubmit={e=>{const d=fields(e);void act('restore_artifact',{id,base:Number(d.base),reason:d.reason})}}>
        <label>Restore prior output<select name="base">{s.history.filter((r:any)=>r.revision<s.revision).map((r:any)=><option key={r.revision} value={r.revision}>r{r.revision} · {r.reason}</option>)}</select></label>
        <label>Reason for this restore<input name="reason" required/></label>
        <button>Restore as new artifact</button>
      </form></details>}
    {mode==='JSON'?<pre>{json(value)}</pre>:mode==='Revise'?<form className="stack" key={json(value)} onSubmit={async e=>{
      const data=fields(e)
      try{
        const v=JSON.parse(String(data.value))
        if(kind==='synthesis') v.text=v.claims.map((c:any)=>c.text).join('\n')||'Insufficient evidence.'
        const saved=await act('edit',{id,value:v,reason:data.reason})
        if(saved){tab('Inspect');fail('')}
      }catch{fail('Enter a valid artifact in JSON.')}
    }}>
      <p>Edit the {kind} fields. Saving a new revision invalidates affected results and approvals.</p>
      <textarea aria-label="Artifact JSON" name="value" className="rn-code" rows={16} defaultValue={json(value)}/>
      <label>Revision reason<input required name="reason"/></label>
      {error&&<span className="error">{error}</span>}<button className="primary">Validate and save</button>
    </form>:<>
      {value.text&&<p>{value.text}</p>}
      {rows?rows.map((x:any,i:number)=>typeof x==='string'?<small key={i}>{x}</small>:<div key={i} className="rn-tile">
        <b>{x.title||x.claim||x.text||x.auditor||x.type}</b>
        {x.type&&<p>{x.source} → {x.target}</p>}
        {x.verdict&&<p>{x.verdict} · {x.rationale}</p>}
        {x.passage_id&&<Cited state={s} id={x.passage_id}/>}
        <Raw title={x.locator||'Record details'} value={x}/>
      </div>):<Raw value={value} title="Payload details"/>}
    </>}
  </>
}
export function Audit({state:s,act,id}:{state:State,act:Act,id:string}){
  const output=s.results[id]
  if(!output)return null
  return <div className="stack">
    {output.audits?.map((a:any)=>a.quarantined?.length?<p key={a.auditor}>{a.auditor} · {a.quarantined.length} malformed findings excluded. Review valid findings and rerun before signing.</p>:null)}
    {output.blockers.map((v:string,i:number)=><p className="error" key={i}>{v}</p>)}
    {output.findings.map((f:any)=><div key={f.id} className="rn-tile stack">
      <b>{f.category} · {f.severity}</b><p>{f.rationale}</p>
      {f.passage_id&&<Cited state={s} id={f.passage_id}/>}
      {f.repair&&<><del>{f.repair.before}</del><ins>{f.repair.after||'Remove this span'}</ins></>}
      {s.dispositions[f.id]?<p>Reviewed · {s.dispositions[f.id].reason}</p>:
      <form className="stack" onSubmit={e=>{const {reason}=fields(e); const choice=((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement).value
        void act('dispose',{id,finding:f.id,choice,reason})}}>
        <label>Disposition reason<input required name="reason"/></label>
        <div className="row">
          <button disabled={s.role!=='reviewer'} value="reject">Reject edit</button>
          {f.repair&&<button className="primary" disabled={s.role!=='reviewer'} value="accept">Accept and recheck</button>}
        </div>
      </form>}
    </div>)}
  </div>
}
export function Inspector({section,selected,...p}:Inspect){
  const {state:s,act,busy}=p
  if(section==='Results')return <Results {...p}/>
  if(section==='Release')return <Release {...p}/>
  if(section==='Opportunities')return <Shortlist {...p}/>
  if(section==='Benchmark')return <Benchmark {...p}/>
  const edge=s.edges.find((x:any)=>x.id===selected)
  const node=s.nodes.find((x:any)=>x.id===(edge?edge.source:selected))
  if(!node)return <div className="rn-inspect stack"><h2>Project settings</h2><b>{s.name}</b>
    <p className="rn-status">{s.private?'Private · local only':'Public project'} · revision {s.revision}</p>
    <p>Alex · Author<br/>Sam · Reviewer</p>
    <small>{s.id}</small><Corpus {...p}/><Raw value={s.limits} title="Constraints and search history"/></div>
  const id=node.id,kind:Kind=node.kind
  const history=s.attempts.filter((a:any)=>a.node===id), receipts=s.receipts.filter((r:any)=>r.node===id)
  const reviews=s.comments.filter((c:any)=>c.id===selected)
  const isGate=kind.startsWith('gate')
  return <div className="rn-inspect stack">
    <Assisted key={id} stage={id} state={s} act={act} busy={busy}/>
    <div className="rn-node-head">
      <div className="rn-heading"><span className="eyebrow">{edge?'Edge artifact':isGate?'Human review':'Operation'}</span><span className="badge">{node.status}</span></div>
      <h2>{label(kind)}{edge?' → '+label(s.nodes.find((n:any)=>n.id===edge.target).kind):''}</h2>
      {edge&&<small>Output of {id} · {node.schema} · r{s.revision}</small>}
    </div>
    <ReviewRounds key={id} {...p} id={id} open={p.openNode||(()=>{})}/>
    {s.errors[id]&&<p className="error">{s.errors[id]}</p>}
    {p.onTrace&&((['matrix','graph'].includes(kind)&&s.results[id])||(id==='gateB'&&s.reconciliation))&&
      <button onClick={()=>p.onTrace?.({view:kind==='graph'?'graph':'matrix',branch:id==='gateB'?undefined:id})}>
        {kind==='graph'?'Explore knowledge graph':'Compare evidence'} <ArrowUpRight/></button>}
    {edge&&kind==='gateB'&&s.results[edge.target]&&<details><summary>Inputs used for this section</summary>
      <Raw title="Selected branches" value={s.results[id].primary}/>
      {s.results[edge.target].retrieval.map((item:any)=><Cited key={item.id} state={s} id={item.id}/>)}
      <Raw title="Matrix passages outside the selection" value={s.results[id].matrix[0].rows.filter((r:any)=>!s.results[edge.target].retrieval.some((p:any)=>p.id===r.passage_id)).map((r:any)=>r.passage_id)}/>
    </details>}
    {edge?<Artifact s={s} id={id} act={act}/>:isGate?<Gate id={id} {...p}/>:kind==="experiment"?<Experiment key={id} s={s} id={id} act={act} busy={p.busy}/>:<>
      {kind==='ingest'&&<Corpus {...p}/>}
      {kind==='ingest'&&s.id==='demo'&&s.results[id]&&s.mode==='preview'&&<button onClick={()=>act('mode',{mode:'preview'})}>Reset preview</button>}
      <div className="group">
        <RouteEvidence state={s} node={node}/>
        <label>Model route<select value={node.route} disabled={busy} onChange={e=>act('route',{id,route:e.target.value})}>
          {Object.keys(s.models).map(k=><option key={k} value={k} disabled={(s.private||s.offline)&&k!=='local'}>{k[0].toUpperCase()+k.slice(1)} · {s.models[k]}</option>)}
        </select></label>
        {node.route==="local"&&s.mode==="live"&&<LocalPicker label="Local operation model" model={node.local_model||""} base={s.models.local} disabled={busy||s.running} select={model=>act("route",{id,route:"local",local_model:model||null})}/>}
        <small>{s.mode==='preview'?'Preview uses fixtures. You can explicitly ask the local model for guidance.':node.route!=='local'&&!s.hosted?'Hosted route disabled. Select local or configure access.':'Live via LiteLLM · '+(node.local_model||s.models[node.route])}</small>
        {s.budget_summary && !s.offline && !s.private && node.route!=="local"&&<small>
          Hosted budget · ${s.budget_summary.remaining.toFixed(2)} available of ${s.budget_summary.limit} · ${s.budget_summary.reserved.toFixed(2)} reserved
        </small>}
        {kind==='audit'&&<small>Three independent prompts share this route and provider. Graph checks run locally.</small>}
        <details><summary>Task and schema</summary><p>{node.task} · template {node.template} · {node.schema}</p><Raw value={node}/></details>
      </div>
      {kind!=='ingest'&&<Artifact s={s} id={id} act={act}/>}
      {kind==='ingest'&&s.approvals.gateA&&<SearchPanel {...p}/>}
      {kind==='audit'&&<Audit state={s} act={act} id={id}/>}
      {(s.results[id]||s.errors[id])&&<button disabled={s.running||busy} onClick={()=>act('retry',{id})}>{s.errors[id]?'Retry operation':'Rerun from here'}</button>}
      {!!history.length&&<Raw title={'Attempts · '+history.length} value={history}/>}
      {!!receipts.length&&<Raw title={'Model receipts · '+receipts.length} value={receipts}/>}
    </>}
    <div className="group">
      <div className="row"><MessageSquare size={15}/><b>Review notes</b><small>{reviews.length}</small></div>
      {reviews.map((c:any,i:number)=><div key={i} className="rn-tile"><small>{c.actor} · revision {c.revision}</small><p>{c.text}</p></div>)}
      <form className="rn-note" onSubmit={async e=>{const form=e.currentTarget;if(await act('comment',{id:selected,...fields(e)}))form.reset()}}>
        <input name="text" aria-label="Note" placeholder="Add a note…" required/><button disabled={busy}>Post</button>
      </form>
    </div>
  </div>
}
