import {useState, type FormEvent} from "react";
import {FlaskConical, ArrowRight, LockKeyhole, ExternalLink, Download} from "lucide-react";
import type {Props} from "./Inspector";
import "./pilotLab.css";

type LabProps=Props & {scope:"discovery"|"publication"|"manuscript",target:string}
const labels:Record<string,string>={admitted:"Admitted",withheld:"Withheld",pending:"Awaiting review",failed:"Failed"}
const metricNames: Record<string,string> = {mean_x:"X mean",mean_y:"Y mean",sd_x:"X SD",sd_y:"Y SD",pearson_r:"Pearson r"}
const shown=(x:number)=>Number(x.toPrecision(5)).toString()
function csvTemplate(classify:boolean){
  return classify ? "unit,label,x,y\na,A,2,3\nb,A,3,2\nc,B,8,5\nd,B,7,8\ne,A,1,3\nf,B,7,6\n"
    : "unit,baseline,variant\na,3,5\nb,4,6\nc,3,3\nd,2,1\ne,2,3\nf,4,5\n"
}
function download(data:string,name:string){
  const url=URL.createObjectURL(new Blob([data],{type:"text/plain;charset=utf-8"}))
  const a=document.createElement("a");a.href=url;a.download=name;a.click()
  setTimeout(()=>URL.revokeObjectURL(url),1500)
}
function PublicationResults({run:r}:{run:any}){
  const v=r.result,meta=r.config.publication
  if(r.kind==="grid")return <>
    <h4>{v.above} of {v.n} distances reached {v.threshold}</h4>
    <div className="pl-bars">{v.rows.map((d:any)=><div key={d.dataset}>
      <span>{d.dataset.replaceAll("_"," ")}</span><meter min={0} max={1} value={d.distance}/><b>{d.distance.toFixed(3)}</b></div>)}</div>
  </>
  return <>
    <div className="pl-stats">{[[v.matched,"Match the caption"],[v.equal_to_seed,"Match the seed"],[v.truncated_matches,"Match after truncation"]].map(([n,title])=>
      <div key={title}><strong>{n} / {v.comparisons}</strong><small>{title}</small></div>)}</div>
    <details><summary>Inspect all five statistics for each dataset</summary>
      <p className="muted">Each cell shows the measured value followed by its two-decimal floor. A star marks a difference from the caption.</p>
      <div className="pl-scroll"><table><thead><tr><th>Dataset</th>{Object.values(metricNames).map(label=><th key={label}>{label}</th>)}</tr></thead>
      <tbody><tr><th>Published</th>{Object.keys(metricNames).map(k=><td key={k}>{meta.expected[k]}</td>)}</tr>
        {v.rows.map((d:any)=><tr key={d.dataset}><th>{d.dataset}</th>{Object.keys(metricNames).map(k=><td key={k}>
          {d.observed[k].toFixed(5)}<br/><b>{d.floor[k]} {d.floor[k]!==meta.expected[k]?"*":""}</b></td>)}</tr>)}
      </tbody></table></div></details>
  </>
}

function Measurement({run:r,act,disabled,active}:{run:any,act:Props["act"],disabled:boolean,active:boolean}){
  const v=r.result
  const count=(n:number,w:string)=>n+" "+w+(n===1?"":w.endsWith("s")?"es":"s")
  return <article className="pl-receipt stack">
    <div className="spread"><h4>{r.title}</h4><span className="badge">{labels[r.status]}</span></div>
    {!active&&<p className="notice">Earlier inputs · archived for comparison</p>}
    {r.kind==="grid"&&<p>Independent question · How far does each shape lie from Dino on the fixed spatial grid? The receipt references the parent publication. Only spatial separation is assessed here.</p>}
    {v?.folds&&<small>{v.folds} stratified folds · Each unit held out once</small>}
    <small>{r.config.source || r.config.publication?.id} · {new Date(r.at).toLocaleString()} · {shown(r.elapsed_ms)} ms</small>
    {r.error&&<p className="error">{r.error}</p>}
    {v&&<>
      <b>{v.metric} · {v.verdict}</b>
      {r.scope==="publication"?<PublicationResults run={r}/>:<>
        <p>{v.complete} of {v.n} usable units · {v.excluded} excluded · minimum {r.config.minimum}</p>
        {v.score!=null&&<>
          <div className="pl-stats">{[[shown(v.baseline),"Baseline"],[shown(v.variant),"Variant"],[shown(v.delta),"Mean change"],[v.score+" / 100","Pilot promise"]].map(([n,title])=>
            <div key={title}><strong>{n}</strong><small>{title}</small></div>)}</div>
          <b>{count(v.wins,"win")} · {count(v.losses,"loss")} · {count(v.ties,"tie")}</b>
        </>}
      </>}
      {r.kind==="challenge"&&<div className="pl-guide stack">
        <b>{r.config.scenario}</b><p>{r.config.criterion==="every"?"Every pair":"Mean gain"} must exceed {r.config.margin} · {r.config.direction} is better</p>
        {v.worst!=null&&<p>{v.below} pairs at or below threshold. Worst gain {shown(v.worst)} at usable pair {v.witness_row}. Mean gain {shown(v.mean_gain)}. Without the strongest pair {shown(v.stress_mean)}.</p>}
      </div>}
      <p>{v.interpretation}</p>{v.limitation&&<p className="muted">{v.limitation}</p>}
    </>}
    <details><summary>Protocol and measurement receipt</summary><pre>{JSON.stringify(r,null,2)}</pre>
      {r.scope==="publication"&&<button onClick={()=>download(JSON.stringify(r,null,2),"published-"+r.id+".json")}><Download/> Save local receipt</button>}
    </details>
    {r.ranking_change&&<details>
      <summary>How this decision changed the shortlist</summary>
      {Object.keys(r.ranking_change.before).map(id=>{
        const {before,after}=r.ranking_change
        const position=(row:any)=>row.rank?"#"+row.rank+" · "+row.priority+(row.upper===row.priority?"":"–"+row.upper):"On hold"
        return <div className="spread" key={id}><b>{id}</b>
          <span>{position(before[id])} → {position(after[id])}</span></div>
      })}
      <small>Literature scores are unchanged. Admission updates the measured readiness and promise for {r.target}.</small>
    </details>}
    {r.decision&&<p>{r.decision.actor} · {r.decision.reason}</p>}
    {active&&r.status==="pending"&&<form className="stack" onSubmit={e=>{
      e.preventDefault()
      const op=((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement).value
      void act("pilot_lab",{op,id:r.id,reason:new FormData(e.currentTarget).get("reason")})
    }}>
      <p>{r.scope==="discovery"?"Admitting a measurement can update provisional priorities. The latest admitted result per method replaces earlier credit.":"This decision records evidence for this check only. It cannot approve research."}</p>
      <label>Evidence decision reason<input name="reason" maxLength={600} required disabled={disabled}/></label>
      <div className="row pl-actions"><button value="withhold" disabled={disabled}>Withhold measurement</button>
        <button className="primary" value="admit" disabled={disabled}>Admit measurement</button></div>
    </form>}
  </article>
}

function Trial({state:s,act,busy,scope,target,kind,existing}:LabProps & {kind:string,existing:boolean}){
  const [error,setError]=useState("")
  const [reading,setReading]=useState(false)
  const [confirmed,confirm]=useState(false)
  const published=scope==="publication",classify=kind==="classify"
  const challenge=kind==="challenge"
  const statement=s.manuscript?.claims.find((c:any)=>c.id===target)?.text||""
  const absolute=/\b(always|every|all|never|each|consistently)\b/i.test(statement)
  const stress=/\b(latency|time|faster|speed)\b/i.test(statement)?"Compare matched requests under peak load with the same cache policy.":/\b(retrieval|recall|ranking)\b/i.test(statement)?"Include long queries with plausible distractors and keep the retrieval cutoff fixed.":/\b(classification|accuracy|precision|F1)\b/i.test(statement)?"Include rare classes and difficult examples using the same held-out labels.":"Include difficult cases near the edge of the stated population. Hold the comparator and measurement procedure fixed."
  const meta=s.lab.publication
  const design=scope==="discovery"?s.lab.plans?.[target]:null
  async function submit(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    const d=new FormData(e.currentTarget)
    const payload:any={op:"run",scope,target,kind,confirm:confirmed,permitted:confirmed}
    if(challenge)Object.assign(payload,{scenario:d.get("scenario"),criterion:d.get("criterion")})
    if(d.get("repeat"))payload.repeat_reason=d.get("repeat")
    setError("")
    if(published)payload.protocol=s.lab.hash
    else{
      const file=d.get("file") as File
      if(!file?.size||file.size>500000)return setError("Choose a UTF-8 CSV file up to 500,000 bytes.")
      setReading(true)
      try{
        payload.content=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer())
      }catch{return setError("Use a UTF-8 CSV file.")}finally{setReading(false)}
      Object.assign(payload,{source:d.get("source"),minimum:Number(d.get("minimum")),
        metric:classify?"Accuracy":d.get("metric"),direction:classify?"higher":d.get("direction"),
        margin:classify?0:Number(d.get("margin"))})
    }
    const result=await act("pilot_lab",payload)
    if(result)confirm(false)
  }
  const disabled=busy||reading||s.role!=="reviewer"||!!s.approvals.gateC||s.manuscript?.running||s.running
  return <form className="stack" onSubmit={submit} onChange={e=>{if(e.target.name!=="confirm")confirm(false)}}>
    {published?<>
      {kind==="grid"?<>
        <b>Can a spatial grid distinguish the shapes?</b>
        <p>Compare each of 12 patterns with the dinosaur. Count points in a fixed 10 × 10 grid from 0 to 100 on both axes, clipping overflow to edge bins. Measure half the absolute differences in bin proportions summed over the grid.</p>
        <p>Report how many distances reach 0.25. This exploratory threshold was chosen for Navigator. It has no role in the authors’ test.</p>
      </>:<>
        <p>{meta.method}</p><p>{meta.threshold}</p>
        <div className="pl-stats">{Object.entries(metricNames).map(([k,label])=><div key={k}><strong>{meta.expected[k]}</strong><small>{label}</small></div>)}</div>
      </>}
      <small>{meta.limits}</small>
    </>:<>
      {challenge&&<div className="pl-guide stack">
        <h4>What would break this claim?</h4>
        <p>{stress}</p>
        <label>Stress condition and scope<textarea name="scenario" required maxLength={600} rows={3} defaultValue={stress}/></label>
        <label>Claim to challenge<select name="criterion" defaultValue={absolute?"every":"mean"}>
          <option value="every">Every unit improves beyond the threshold</option>
          <option value="mean">Mean improvement exceeds the threshold</option>
        </select></label>
        <p>For every-unit claims, a tie or loss can be a counterexample. For averages, remove the strongest pair and check whether the conclusion changes.</p>
        <small>Confirm the scope before choosing observations. Supply matched measurements collected under these conditions. The app tests the data you supply and cannot verify how they were collected.</small>
      </div>}
      {design&&<div className="pl-guide stack">
        <b>Suggested design for {target}</b>
        {classify?<p>Use labelled observations from {design.unit}. Test whether local features carry more class information than a majority prediction. Count this towards the hypothesis only when classification is the proposed outcome.</p>:<>
          <p>Record <b>{design.metric}</b> for the same independent units in both conditions. Use a paired design only if each unit can be fairly measured twice.</p>
          <div>Baseline · {design.baseline}<br/>Variant · {design.variant}<br/>Population · {design.unit}</div>
        </>}
        <small>Keep these conditions fixed · {design.controls}</small>
        <small>{design.datasets.length?"Proposed data · "+design.datasets.join(", "):"No dataset identified. Review availability before you run this test."}</small>
      </div>}
      <p>{classify?"Test whether a nearest-neighbour classifier improves on training-set majority accuracy. Use 2–5 stratified folds, holding each unit out once. Use 2–20 classes with at least two rows each, independent units and 1–8 numeric features on comparable scales. Ties use the lowest feature tuple or alphabetically first majority class.":"Compare the same units under baseline and proposed conditions. Provide one matched pair per independent unit in the same measurement scale. Use up to 12 decimal places. The reported change is variant minus baseline."}</p>
      <div className="pl-format"><code>{csvTemplate(classify).split("\n")[0]}</code>
        <button type="button" onClick={()=>download(csvTemplate(classify),kind+"-example.csv")}><Download/> Fictional CSV example</button></div>
      <small>Local CPU · five-second limit · up to {classify?300:2000} rows and 500 KB. Blank measurements are excluded. Only aggregate results and a file digest are saved. Keep demonstration rows out of real assessments.</small>
      <div className="pl-fields">
        <label>Pilot data file<input name="file" type="file" accept=".csv,text/csv" required/></label>
        <label>Sample and version<input name="source" maxLength={240} required placeholder="Dataset, split and version"/></label>
        {!classify&&<>
          <label>Outcome name<input name="metric" defaultValue={design?.metric?.length<=100?design.metric:""} maxLength={100} required placeholder="e.g. Retrieval recall"/></label>
          <label>Preferred direction<select name="direction"><option value="higher">Higher is better</option><option value="lower">Lower is better</option></select></label>
          <label>{challenge?"Strict improvement threshold in outcome units":"Neutral margin in outcome units"}<input name="margin" type="number" required step="any" min={0} defaultValue={0}/></label>
        </>}
        <label>Minimum usable units<input name="minimum" type="number" min={3} max={classify?300:2000} defaultValue={5} required/></label>
      </div>
      {!challenge&&<small>Promise = 100 × (wins + half of ties) / usable units. A win must exceed the neutral margin. Below the minimum, promise stays pending. This describes the sample only.</small>}
    </>}
    {existing&&<label>Reason for replication if inputs are unchanged<input name="repeat" maxLength={300}/></label>}
    <label className="row"><input name="confirm" type="checkbox" required checked={confirmed} onChange={e=>confirm(e.target.checked)} disabled={!!disabled}/>
      I have permission to use these data and approve this protocol for one local run.</label>
    {error&&<span role="alert" className="error">{error}</span>}
    <div className="row"><button className="primary" disabled={!!disabled||!confirmed}><FlaskConical/>{kind==="reproduce"?"Run reproduction":challenge?"Run challenge":"Run independent pilot"}</button></div>
  </form>
}

export function PilotLab(props:LabProps){
  const {state:s,scope,target,act,busy}=props
  const published=scope==="publication"
  const [kind,setKind]=useState(published?"reproduce":"paired")
  const runs=(s.pilot_runs||[]).filter((r:any)=>r.scope===scope&&r.target===target).reverse()
  const eligible=(r:any)=>s.lab.active.includes(r.id)
  const matching=runs.filter((r:any)=>eligible(r)&&r.kind===kind)
  const locked=!!s.approvals.gateC
  return <div className="pl-panel stack">
    <div className="spread"><h3>{published?"Choose a check":"Independent pilots"}</h3><small><LockKeyhole/> Local only · $0 API cost</small></div>
    <div className="pl-methods">{(published?[["reproduce","Published statistics","Recompute Figure 6"],["grid","Independent pilot","Measure spatial differences"]]:
       [...(scope==="manuscript"?[["challenge","Challenge this claim","Search for counterexamples"]]:[]),["paired","Paired outcomes","Compare two measurements per unit"],["classify","Classification","Test a predictor against a baseline"]]).map(([key,name,description])=>
      <button key={key} aria-pressed={kind===key} onClick={()=>setKind(key)}><b>{name}</b><small>{description}</small></button>)}</div>
    {locked?<p className="notice">Open an unsigned project to run new experiments.</p>:s.role!=="reviewer"&&<p className="notice">Switch to Sam to authorise or review a measurement.</p>}
    {!matching.some((r:any)=>r.status==="pending")&&!locked&&<Trial {...props} kind={kind} key={kind+target+s.revision} existing={matching.length>0}/>}
    {runs.length>0&&<h4>Measurement history</h4>}
    {runs.map((r:any)=><Measurement key={r.id} run={r} act={act} disabled={locked||busy||s.role!=="reviewer"} active={eligible(r)}/>)}
  </div>
}

export function ClaimPilot(props:Props & {selected?:string}){
  const {state:s}=props
  const [id,select]=useState(props.selected||"")
  const claims=s.manuscript?.claims
  if(!claims?.length)return null
  const target=claims.find((c:any)=>c.id===id)||claims.find((c:any)=>c.testable)||claims[0]
  return <details className="pl-box"><summary>{props.selected?"Challenge this claim or run a pilot":"Test a claim independently"}</summary>
    <div className="stack">{!props.selected&&<label>Statement to test<select value={target.id} onChange={e=>select(e.target.value)}>
      {claims.map((c:any,i:number)=><option value={c.id} key={c.id}>{i+1}. {c.text.slice(0,80)}</option>)}</select></label>}
    <p>{target.text}</p>
    <p className="muted">Match the outcome, comparator and units to the statement. If neither method fits, leave the claim untested and record the missing data or method in your review.</p>
    <PilotLab {...props} scope="manuscript" target={target.id} key={target.id}/></div></details>
}

function ShapeComparison({points}:{points:Record<string,[number,number][]>}){
  const [other,select]=useState("star")
  return <div className="stack pl-graphs">
    <h3>Compare the released data</h3>
    <label>Pattern beside Dino
      <select value={other} onChange={e=>select(e.target.value)}>{Object.keys(points).filter(key=>key!=="dino").map(key=>
        <option key={key} value={key}>{key.replaceAll("_"," ")}</option>)}</select>
    </label>
    <div>{["dino",other].map(key=><figure key={key}>
      <svg viewBox="-3 -3 106 106" role="img" aria-label={key+" coordinates"}>
        {points[key]?.map(([x,y],i)=><circle key={i} cx={x} cy={100-y} r={1.35} fill="currentColor"/>)}
      </svg><figcaption>{key.replaceAll("_"," ")}</figcaption>
    </figure>)}</div>
    <small>Each dot is one observation. Both charts use the same axes, 0 to 100. Compare these patterns with the measured statistics.</small>
  </div>
}

export function Published(props:Props){
  const meta=props.state.lab.publication
  return <div className="pl-publication">
    <aside className="stack pl-box">
      <span className="eyebrow">Pinned GitHub experiment</span>
      <h2>{meta.title}</h2><p className="muted">{meta.authors}</p>
      <b>{meta.question}</b><p>{meta.scope}</p>
      <div className="pl-facts"><b>{meta.groups} patterns</b><b>{meta.n.toLocaleString()} points</b></div>
      {props.state.lab.shapes&&<ShapeComparison points={props.state.lab.shapes}/>}
      {props.state.lab.plot_error&&<p className="error">{props.state.lab.plot_error}</p>}
      <p>This example has its own evidence record. It cannot verify an unrelated manuscript or change a hypothesis score.</p>
      <details><summary>Publication and repository details</summary>
        <div className="stack"><p>{meta.license}</p>
          {[["Publication",meta.paper],["Pinned repository",meta.repository],["Original method",meta.method_url],["Source data",meta.data_url]].map(([label,url])=>
            props.state.private||props.state.offline?<div key={label}>{label}<br/><code>{url}</code></div>:
            <a key={label} href={url} target="_blank" rel="noreferrer">{label} <ExternalLink size={12}/></a>)}
          <small>Data SHA-256</small><code>{meta.data_sha256}</code>
        </div>
      </details>
    </aside>
    <section className="pl-box"><PilotLab {...props} scope="publication" target="figure6"/></section>
  </div>
}

export function Start({select,projects}:{select:(v:"Verify"|"Discovery")=>void,projects:()=>void}){
  return <div className="pl-home stack">
    <span className="eyebrow">Research Navigator</span><h2>What would you like to investigate?</h2>
    <p>Work in the selected project or <button onClick={projects}>open a new project</button> to keep studies separate.</p>
    <section className="rn-tile stack">
      <span className="eyebrow">Seismic · Collaborative literature synthesis</span>
      <h3>What does the evidence actually establish?</h3>
      <p>Trace two forecasting studies through a human review, correct a misleading statistic and identify the comparison the papers leave open.</p>
      <p><a href="/gate-c.html">Open the hackathon demo</a> · <a href="#evidence">Inspect the evidence workspace</a> · <a href="#vader">Optional VADER lab</a></p>
    </section>
    <div className="pl-methods">
      <button onClick={()=>select("Discovery")} aria-label="Create research"><FlaskConical/><b>Create research <ArrowRight/></b><span>Start with an idea, compare research gaps and run small experiments before choosing a direction.</span></button>
      <button onClick={()=>select("Verify")} aria-label="Verify research"><LockKeyhole/><b>Verify research <ArrowRight/></b><span>Upload a paper, trace its claims, challenge a result or reproduce a published measurement.</span></button>
    </div>
  </div>
}
