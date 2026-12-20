import {Prompt} from "./ResearchGuide"
import { useState, useEffect, type FormEvent } from "react"
import { ArrowRight, ArrowLeft, BookOpen, Check, Clipboard, Download, FlaskConical, LockKeyhole, FileSearch, Library, PanelRightOpen, Upload, ListFilter, PenLine } from "lucide-react"
import type { Act, State } from "./api"
import { OpportunityBoard } from "./OpportunityBoard"
import { PilotLab } from "./PilotLab"
import "./discovery.css"

type Props = {state: State, act: Act, busy: boolean, projects: ()=>void, workflow: ()=>void}
type Send = (op:string, payload?:Record<string,unknown>)=>Promise<State>
const steps=["Your idea","Research report","Evidence & data","Refinement"]
const statuses:Record<string,string>={hold:"Data blocker",unverified:"Data unverified",screened:"Sample checked",pending:"Review required"}
const types:Record<string,string>={supports:"Supports",contradicts:"Contradicts",mixed:"Mixed",related:"Related"}
const labels:Record<string,string>={terms:"Search terms",sources:"Sources searched",dates:"Search dates",criteria:"Selection criteria",inaccessible:"Inaccessible studies"}
function save(name:string,value:string){
  const link=document.createElement("a")
  link.href=URL.createObjectURL(new Blob([value],{type:"text/plain;charset=utf-8"}))
  link.download=name
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
async function readFile(file:File){
  if(file.size>1000000)throw Error("Choose a file up to 1 MB.")
  try{return new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer())}
  catch{throw Error("Use a UTF-8 text file.")}
}

function Idea({s,send,busy,go}:{s:State,send:Send,busy:boolean,go:(n:number)=>void}){
  const d=s.discovery
  const [idea,set]=useState<string>(d?.idea||"")
  const [replace,confirm]=useState(false)
  async function start(e:FormEvent){
    e.preventDefault()
    if(d && idea.trim()===d.idea)return go(1)
    if(await send("brief",{idea,replace}))go(1)
  }
  return <div className="dc-grid">
    <form className="dc-paper stack" onSubmit={start}>
      <h3>What would you like to investigate?</h3>
      <p>A rough paragraph is enough. Describe the problem, who it affects and what you want to change.</p>
      <label>Research idea
        <textarea value={idea} onChange={e=>set(e.target.value)} maxLength={4000} required rows={6}
          placeholder="We want to help first-time visitors find books in a library catalog. Could suggested subjects improve the chance of finding the right book?"/>
      </label>
      <div className="spread muted"><small>{s.private?"Private · the prompt omits your idea":"Use only material you can share with your chosen research tool."}</small><small>{idea.length}/4000</small></div>
      {d && d.idea!==idea.trim() && <label><input type="checkbox" required checked={replace} onChange={e=>confirm(e.target.checked)}/> Start a new brief. Earlier reports and decisions remain in History.</label>}
      <div className="spread">
        {!d && <button type="button" disabled={busy} onClick={async()=>{if(await send("example"))go(2)}}>Try a fictional example</button>}
        <button className="primary" disabled={busy||!idea.trim()}>{d?.idea===idea.trim()?"Open prompt":"Generate prompt"} <ArrowRight/></button>
      </div>
    </form>
    <aside className="dc-note stack">
      <div className="eyebrow">How it works</div>
      <div><FileSearch/><h3>Search in your preferred tool</h3><p>{s.private?"Keep this project local. Use only approved local materials and tools.":"Take the prompt to ChatGPT Deep Research, Claude Research or Perplexity. Return with the structured report."}</p></div>
      <div><Library/><h3>Compare research gaps</h3><p>Review a shortlist ranked by the literature. Check the original papers in the workflow.</p></div>
      <div><FlaskConical/><h3>Check technical feasibility</h3><p>Compare resource needs, check sample quality and run small pilots. See which hypotheses move up or down.</p></div>
    </aside>
  </div>
}

function Transfer({s,send,go,busy}:{s:State,send:Send,go:(i:number)=>void,busy:boolean}){
  const d=s.discovery
  const [copied,message]=useState("")
  const [raw,setRaw]=useState("")
  const [error,report]=useState("")
  const [reading,read]=useState(false)
  async function copy(){
    try{await navigator.clipboard.writeText(d.prompt);message("Prompt copied.")}
    catch{const t=document.getElementById("discovery-prompt") as HTMLTextAreaElement;t.focus();t.select();message("Prompt selected. Use your browser’s Copy command.")}
  }
  async function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    const f=new FormData(e.currentTarget)
    if(await send("import",{provider:f.get("provider"),raw,permitted:f.has("permitted"),replace:f.has("replace")})) go(2)
  }
  return <div className="dc-grid dc-equal">
    <section className="dc-paper stack">
      <div className="spread"><h3>Take this prompt</h3><span className="badge">RN-DISCOVERY-2</span></div>
      <p>{s.private?"Use a local tool. The prompt contains a placeholder for the private idea. Keep project material on this device.":"Paste into ChatGPT, Claude or Perplexity with research enabled. Ask for the JSON file or copy the entire JSON block."}</p>
      <label>Research prompt<textarea id="discovery-prompt" readOnly value={d.prompt} rows={9} spellCheck={false} /></label>
      <small>Brief ID · <code data-testid="brief-id">{d.id}</code></small>
      <div className="row">
        <button className="primary" onClick={copy}><Clipboard/>Copy prompt</button>
        <button onClick={()=>save("Research-prompt.txt", d.prompt)}><Download/>Save prompt</button>
      </div>
      <small role="status">{copied}</small>
    </section>
    <form className="dc-paper stack" onSubmit={submit}>
      <h3>Bring back the report</h3>
      <p>Keep the brief ID unchanged. Use JSON or a Markdown report containing one JSON block. Up to 1 MB. Earlier RN-DISCOVERY-1 reports remain usable for a single proposal.</p>
      <label>Research tool<select name="provider" defaultValue={s.private?"Other":"ChatGPT"}>
        {["ChatGPT","Claude","Perplexity","Other"].map(x=><option value={x} key={x}>{x==="Other"?"Other or local":x}</option>)}
      </select></label>
      <label>Report file<input type="file" disabled={reading} accept=".txt,.json,.md" onChange={async e=>{
        const file=e.target.files?.[0];if(!file)return
        setRaw("");report("");read(true)
        try{setRaw(await readFile(file))}catch(err){report((err as Error).message)}finally{read(false)}
      }}/></label>
      <label>Or paste the report<textarea value={raw} required disabled={reading} rows={4} spellCheck={false} placeholder='{"schema":"RN-DISCOVERY-2", …}'
        onChange={e=>{report("");setRaw(e.target.value)}}/></label>
      {error&&<p className="error" role="alert">{error}</p>}
      <label><input type="checkbox" required name="permitted"/>I have permission to use this report in this {s.private?"private":"public"} project.</label>
      {d.report&&<label><input type="checkbox" required name="replace"/>Replace this report and start a new assessment. Earlier results remain in History.</label>}
      <div className="row"><button className="primary" disabled={busy||reading||!raw.trim()}><Upload/> Import report</button>
        {d.report && <button type="button" onClick={()=>go(2)}>Keep current report</button>}</div>
    </form>
  </div>
}

function CitationState({analysis,id}:{analysis:State,id:string}){
  if(Object.hasOwn(analysis.matched,id))return <small>Reference matched at Gate A · {analysis.matched[id].title}</small>
  if(Object.hasOwn(analysis.library||{},id))return <small className="dc-source">In source library · Crossref {analysis.library[id].registry} · Gate A pending</small>
  return <small>No admitted paper matched</small>
}

function Literature({s,workflow}:{s:State,workflow:()=>void}){
  const r=s.discovery.report,a=s.discovery_analysis
  const [filter,set]=useState("all")
  return <section className="dc-paper stack">
    <div className="spread"><h3><BookOpen/> Literature survey</h3><span className="badge">{r.studies.length} reported</span></div>
    <div className="dc-gap stack"><b>Reported gap</b><p>{r.gap}</p></div>
    <p>These are leads from the report. Verify each claim in the original paper. Reference matches show identity only.</p>
    <details><summary>Search scope and missing studies</summary>
      {Object.keys(labels).map(k=><div key={k}><b>{labels[k]}</b><p>{r.search[k]}</p></div>)}
    </details>
    <div className="row dc-filters"><ListFilter/>
      {["all",...Object.keys(types)].map(k=><button key={k} type="button" aria-pressed={filter===k} onClick={()=>set(k)}>
        {types[k]||"All"} {k==="all"?r.studies.length:a.counts[k]||0}</button>)}
    </div>
    <div className="dc-studies">
      {r.studies.filter((i:any)=>filter==="all"||i.relation===filter).map((i:any)=><article className="stack" key={i.id}>
        <div className="spread"><small>{i.id} · {i.year}</small><span className={"badge dc-"+i.relation}>{types[i.relation]}</span></div>
        <b>{i.title}</b><p>{i.finding}</p><small>Limit · {i.limitation}</small>
        <code>{i.reference} · {i.locator}</code>
        <CitationState analysis={a} id={i.id}/>
      </article>)}
      {filter!=="all"&&!a.counts[filter]&&<p>No studies in this group.</p>}
    </div>
    <button onClick={workflow}><PanelRightOpen/>Open source library</button>
  </section>
}

async function imagePayload(files:File[]){
  if(!files.length||files.length>80||files.some(f=>!f.size||f.size>1_000_000)||files.reduce((n,f)=>n+f.size,0)>10_000_000)
    throw Error("Select 1–80 images, up to 1 MB each and 10 MB in total.")
  return Promise.all(files.map(file=>new Promise<string>((resolve,reject)=>{
    const reader=new FileReader()
    reader.onerror=()=>reject(Error("Could not read this sample. Select the files again."))
    reader.onload=()=>resolve(String(reader.result).split(",")[1])
    reader.readAsDataURL(file)
  })))
}

function Pilot({s,send,busy,go}:{s:State,send:Send,busy:boolean,go:(i:number)=>void}){
  const d=s.discovery, r=d.report, a=s.discovery_analysis
  const linked:number[]=a.proposal.dataset_indices
  const [index,set]=useState<number>(linked.find(i=>r.datasets[i].access!=="unavailable" &&
    (r.datasets[i].fields.length||a.image_datasets.includes(i)))??linked[0]??-1)
  const [error,report]=useState("")
  const [reading,read]=useState(false)
  const [reason,why]=useState("")
  const reviewer=s.role==="reviewer"
  const selected=r.datasets[index]
  const images=a.image_datasets?.includes(index)??false
  const last=a.attempts.at(-1)
  const imageResult=last?.result.kind==="geotiff"
  const pending=a.status==="pending"
  async function check(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    const f=new FormData(e.currentTarget)
    const files=f.getAll("sample").filter((value):value is File=>value instanceof File)
    if(!files.length)return
    read(true);report("")
    try {
      const content=images?await imagePayload(files):await readFile(files[0])
      await send(images?"images":"pilot",{content,minimum:Number(f.get("minimum")),dataset:index,confirm:f.has("approval"),permitted:f.has("approval")})
      why("")
    }catch(err){report((err as Error).message)}finally{read(false)}
  }
  return <div className="stack">
    <section className="dc-paper stack">
      <div className="spread"><h3><FlaskConical/> Data readiness</h3><span className="badge">{a.resource_hold?"Feasibility hold":statuses[a.status]}</span></div>
      <details><summary>Resources, costs and study constraints</summary><p>{r.constraints}</p></details>
      {selected && !pending && <>
        <label>Reported dataset<select value={index} disabled={reading||busy} onChange={e=>{set(Number(e.target.value));report("")}}>{linked.map(i=><option value={i} key={i}>{r.datasets[i].name} · {r.datasets[i].access}</option>)}</select></label>
        <code>{selected.reference}</code>
        <p>{selected.limitations}</p>
        <div className="row">{selected.fields.map((name:string)=><code className="badge" key={name}>{name}</code>)}</div>
      </>}
      {last && <div className="dc-result stack">
        <small>{r.datasets[last.dataset].name} · {last.decision?.action==="admit"?"Admitted":last.decision?"Withheld":"Pending review"}</small>
        <b>{last.result.complete} of {last.result.rows} {imageResult?"usable images":"complete rows"}</b>
        <span>Minimum {last.result.minimum} · {last.result.outcome.replaceAll("_"," ")}</span>
        {imageResult&&<>
          {Object.entries(last.result.issues).map(([label,n])=><p key={label}>{label} · {String(n)}</p>)}
          <p>Checked 64 × 64 pixels, 13 bands, spatial metadata, usable colour channels and duplicate pixels. Class labels, geographic independence and accuracy remain untested.</p>
        </>}
        {!imageResult&&last.result.missing.length>0&&<p className="notice">Missing columns · {last.result.missing.join(", ")}</p>}
        <details><summary>{imageResult?"Image check receipt":"Column counts and receipt"}</summary>
          {!imageResult&&Object.entries(last.result.empty).map(([name,count])=><p key={name}>{name} · {String(count)} missing</p>)}
          <code>SHA-256 · {last.result.sha256}</code>
          {last.decision&&<p>{last.decision.reason}</p>}
        </details>
      </div>}
      {a.attempts.length>1&&<details><summary>All {a.attempts.length} sample checks</summary>
        {a.attempts.map((t:any)=><p key={t.id}>{t.at} · {r.datasets[t.dataset].name} · {t.result.complete}/{t.result.rows} complete · minimum {t.result.minimum} · {t.decision?.action||"pending"} {t.decision?.reason}</p>)}
      </details>}
      <p className={a.status==="hold"?"notice":"muted"}>{a.finding}</p>
      {!reviewer&&<p className="notice">Switch to Sam to authorise a local sample check, review its result or use the question.</p>}
      {pending && reviewer && <form className="stack" onSubmit={async e=>{
        e.preventDefault()
        const op=(e.nativeEvent as SubmitEvent).submitter?.getAttribute("value")
        if(op && await send(op,{attempt:last.id,reason}))why("")
      }}>
        <label>Decision reason<textarea required value={reason} onChange={e=>why(e.target.value)} placeholder="What does the sample show, and what remains uncertain?"/></label>
        <div className="row"><button type="submit" className="primary" value="admit" disabled={!reason.trim()||busy}>Admit result</button>
          <button type="submit" value="withhold" disabled={!reason.trim()||busy}>Withhold result</button></div>
        <small>Admission updates the data assessment only. Withholding keeps the last admitted result.</small>
      </form>}
      {!pending && selected && (selected.access==="unavailable"||(!images&&!selected.fields.length) ?
        <p className="notice">No supported sample check for this entry. Choose the image dataset for GeoTIFFs or a table with documented fields for CSV.</p> :
        <details key={index} open={!last}><summary>{images?"Local GeoTIFF pilot":"Local CSV pilot"}</summary>
          {images?
          <p>EuroSAT multispectral profile · 64 × 64 pixels, 13 bands, georeferencing and varied positive RGB values. Select up to 80 training files, 1 MB each and 10 MB total. Duplicate pixel arrays count once. Only a receipt and aggregate counts are kept.</p>:
          <p>Check required columns and complete rows. Up to 1 MB, 5,000 rows and 100 columns. No sample rows are saved. This does not test the research effect.</p>}
          {d.example&&<button onClick={()=>save("fictional-catalog.csv","query,subject,found\nriver,geography,yes\nplant,botany,no\ndesign,,yes\n")}><Download/>Example CSV</button>}
          {reviewer&&<form key={index} className="stack" onSubmit={check}>
            {images?<><label>Minimum usable images<input name="minimum" required type="number" min={1} max={80} defaultValue={10}/></label>
              <label>GeoTIFF sample<input type="file" name="sample" required multiple accept=".tif,.tiff,image/tiff"/></label></>:<>
            <label>Minimum complete rows<input name="minimum" required type="number" min={1} max={5000} defaultValue={d.example?2:10}/></label>
            <label>CSV sample<input type="file" name="sample" required accept=".csv,text/csv"/></label></>}
            <label><input type="checkbox" name="approval" required/>I have permission to use this sample from the selected dataset and authorise this local check.</label>
            {error&&<p className="error" role="alert">{error}</p>}
            <button className="primary" disabled={busy||reading}>{images?"Run image check":"Run sample check"}</button>
          </form>}
        </details>)}
      <button className="primary" onClick={()=>go(3)}>View refinement <ArrowRight/></button>
    </section>
  </div>
}

function Refine({s,send,busy,workflow,go}:{s:State,send:Send,busy:boolean,workflow:()=>void,go:(n:number)=>void}){
  const d=s.discovery,a=s.discovery_analysis,r=d.report,p=a.proposal
  const [question,edit]=useState<string>(a.question)
  const last=a.attempts.at(-1)
  const locked=a.status==="pending"||a.status==="hold"||d.example
  const score=a.ranking.find((row:any)=>row.id===a.selected)
  const limits=Object.values(a.workflow_limits).join(" · ")
  const available=p.study_ids.filter((k:string)=>Object.hasOwn(a.library||{},k))
  const matched=p.study_ids.filter((k:string)=>Object.hasOwn(a.matched,k))
  return <div className="dc-grid">
    <section className="dc-paper stack">
      <div className="spread"><h3>Proposed hypothesis</h3><span className="badge">{a.resource_hold?"Feasibility hold":statuses[a.status]}</span></div>
      <div className="dc-gap"><small>Original idea</small><p>{d.idea}</p></div>
      {r.hypotheses && <div className="stack">
        <b>{p.id} · {p.title}</b>
        <span>Literature rank {score.literature_rank} → {score.rank?"Provisional rank "+score.rank:"On hold"}</span>
        <small>Opportunity {score.opportunity} · Feasibility {score.feasibility===null?"pending":score.feasibility===score.feasibility_upper?score.feasibility:score.feasibility+"–"+score.feasibility_upper} · Pilot promise {score.promise??"pending"}</small>
      </div>}
      <p className="dc-hypothesis">{a.status==="hold"?a.hypothesis:(a.draft?.question||a.hypothesis)}</p>
      {a.draft&&a.status!=="hold"&&<small>Draft saved by {a.draft.actor}</small>}
      <details><summary>Full proposal from the report</summary>
        <p><b>Population</b> · {p.population}</p>
        <p><b>Intervention</b> · {p.intervention}</p>
        <p><b>Comparator</b> · {p.comparator}</p>
        <p><b>Outcome</b> · {p.outcome}</p>
        <p><b>Conditions</b> · {p.condition}</p>
      </details>
      <b>Why narrow the question?</b>
      <p>{p.rationale}</p>
      <p><b>Reported gap</b> · {p.gap}</p>
      <p><b>Research basis</b> · {available.length} of {p.study_ids.length} cited studies are in the source library. {matched.length} match Gate A papers. Check the passages before drawing conclusions.</p>
      {r.studies.filter((x:any)=>p.study_ids.includes(x.id)||a.opposing.includes(x.id)).map((x:any)=>
        <details key={x.id}><summary>{x.id} · {types[x.relation]} · {x.title}</summary>
          <CitationState analysis={a} id={x.id}/>
          <p>{x.finding}</p><p>Limit · {x.limitation}</p><small>{x.reference} · {x.locator}</small>
        </details>)}
      <button onClick={()=>go(2)}><ArrowLeft/> Review evidence and data</button>
    </section>
    <section className="dc-paper stack">
      <h3>What to test next</h3>
      {last&&<div className="dc-gap">
        <b>Latest sample · {last.result.complete} of {last.result.rows} {last.result.kind==="geotiff"?"usable images":"complete rows"}</b>
        <p>{last.decision?.action==="admit"?"Admitted for readiness only":last.decision?"Withheld from readiness":"Pending a separate reviewer decision"}</p>
      </div>}
      {a.status==="pending"&&<button onClick={()=>go(2)}>Review sample result</button>}
      <p className={a.status==="screened"?"success":"notice"}>{a.finding} {a.next_step}</p>
      <details><summary>Suggested pilot from the report</summary><p>{p.next_test}</p>{p.effect_test&&<p>{p.effect_test}</p>}</details>
      <small>Sample checks cover only the supplied files. Verify permissions, representativeness and costs separately. The working hypothesis remains unproven.</small>
      {a.adopted ? <><p className="success">Question saved to the workflow.</p><p>{s.question}</p><button onClick={workflow}>Open workflow <ArrowRight/></button></> :
        <form className="stack" onSubmit={async e=>{
          e.preventDefault()
          const data=new FormData(e.currentTarget)
          if(await send("use",{question,confirm:data.has("confirm"),fingerprint:a.fingerprint}))workflow()
        }}>
          <label>Workflow question<textarea readOnly={locked} value={question} rows={5} onChange={e=>edit(e.target.value)} required/></label>
          <small>{question.length}/1000 characters {question.length>1000&&"· Please shorten the question before continuing."}</small>
          {!locked && <div className="row">
            <button type="button" disabled={busy||!question.trim()||question.length>1000||question.trim()===a.question}
              onClick={()=>send("draft",{question,fingerprint:a.fingerprint})}>Save draft</button>
            <small>Preserves the report and leaves the workflow unchanged.</small>
          </div>}
          {locked ? <p className="notice">{d.example?"Fictional exercises stay outside the paper workflow. Start your own brief to continue.":"Resolve outstanding prerequisites before adopting this question."}</p> :
            s.role!=="reviewer" ? <p className="notice">Switch to Sam to use this question.</p> :
            <>
              <details><summary>Study limits and search log to transfer</summary>
                <p>{p.intervention} versus {p.comparator}</p><p>{p.outcome} · {p.condition}</p>
                {Object.keys(labels).map(k=><p key={k}>{labels[k]} · {r.search[k]}</p>)}
              </details>
              <p className="muted">{limits?"These reviewed resource limits replace corresponding workflow values. Other limits carry over.":"Existing effect, tool, time and cost limits will carry over."}</p>
              {limits&&<b>{limits}</b>}
              <label><input required type="checkbox" name="confirm"/>I have reviewed the question, constraints and search log. Replace the workflow question, comparison, setting, outcome and search log. Clear dependent outputs and approvals.</label>
              <button className="primary" disabled={busy||!question.trim()||question.length>1000}>Use in workflow <ArrowRight/></button>
              <small>Attach the original papers for review. This action runs no models and approves no gates.</small>
            </>}
        </form>}
    </section>
  </div>
}

export function Discovery({state:s,act,busy,projects,workflow}:Props){
  const d=s.discovery
  const a=s.discovery_analysis
  const max=d?.report?(a?.proposal?3:2):d?1:0
  const [page,step]=useState(d?.report?2:max)
  const n=Math.min(max,page)
  const pending=s.discovery_analysis?.status==="pending"
  const go=(index:number)=>step(index)
  useEffect(()=>{document.querySelector("main.workspace")?.scrollTo(0,0)},[n])
  const send:Send=(op,payload={})=>act("discovery",{op,...payload})
  if(s.approvals.gateC)return <div className="dc-wrap">
    <div className="dc-paper stack"><LockKeyhole/><h2>Preserve this signed recommendation</h2>
      <p>Start a separate discovery project to explore a new research question. This project keeps its evidence and signature.</p>
      <button onClick={projects} className="primary">Choose or create a project <ArrowRight/></button></div>
  </div>
  return <div className="dc-wrap stack">
    <div className="spread dc-head">
      <div><div className="eyebrow">Phase 2 · Discovery</div><h2>From an idea to a testable hypothesis</h2></div>
      <div className="row"><span className="badge">{s.private?"Private project":"Public project"}</span>
        {d?.report&&<span className="badge">{d.provider}</span>}</div>
    </div>
    {d&&<small className="muted">{s.name} · Brief {d.id.slice(0,8)} · {d.report?"Report imported":"Awaiting report"}</small>}
    <div className="dc-steps">{steps.map((name,i)=><button key={name} aria-current={i===n?"step":undefined} onClick={()=>go(i)}
      disabled={i>max || (pending&&i<2) || (d?.example&&i===1)}>
      <span>{(i<2&&max>i)&&i!==n?<Check/>:i+1}</span>{name}</button>)}</div>
    <Prompt key={n} text={["What do I want to change, for whom, compared with what? What outcome would matter?", "Find the closest prior study and the strongest contrary result. List queries, exclusions and overlooked terminology.", "Which original passages substantiate or weaken this gap? Is the necessary data accessible?", "What remains unresolved within these sources? Propose a directional prediction, a matched test and a result that would refute it."][n]}/>
    {d?.example&&<div className="notice">Fictional library example · No external search or real study. Return to Your idea to create a new brief.</div>}
    {s.discovery_origin && !s.discovery_analysis?.adopted&&<p className="notice">The workflow retains an earlier question. Reviewing a new report does not automatically replace it.</p>}
    {n===0&&<Idea s={s} send={send} go={go} busy={busy}/>}
    {n===1&&<Transfer key={d.id} s={s} send={send} go={go} busy={busy}/>}
    {n===2&&<>
      {d.report.hypotheses&&<OpportunityBoard state={s} send={send} busy={busy}/>}
      <div key={d.hash} className={a.proposal?"dc-grid":""}>
        <Literature s={s} workflow={workflow}/>
        {a.proposal&&<Pilot key={a.selected} s={s} send={send} go={go} busy={busy}/>}
      </div>
      {!d.report.hypotheses&&<OpportunityBoard state={s} send={send} busy={busy}/>}
      {a.proposal&&<section className="dc-paper stack">
        <div className="eyebrow">{a.selected} · {a.proposal.title}</div>
        <p>Match the pilot to this hypothesis, outcome and dataset. If neither method fits, leave promise pending and document what is missing.</p>
        <PilotLab key={a.selected} state={s} act={act} busy={busy} scope="discovery" target={a.selected}/>
        <div className="spread">
          <button onClick={()=>document.querySelector(".dc-priority")?.scrollIntoView()}>Compare scores</button>
          <button className="primary" onClick={()=>go(3)}>Review {a.selected} <ArrowRight/></button>
        </div>
      </section>}
    </>}
    {n===3&&<Refine key={s.discovery_analysis.fingerprint} s={s} send={send} go={go} busy={busy} workflow={workflow}/>}
    <small className="dc-foot"><PenLine/> Changes are versioned. Research tools run separately. Imported findings remain unverified until you review the original sources.</small>
  </div>
}
