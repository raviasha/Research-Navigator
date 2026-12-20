/** S02–04 · M14. Two views of the same versioned evidence, separate from scheduling. */
import {useState} from "react"
import {ArrowRight, ArrowUpRight, BookOpen, GitBranch, Network, Pencil, Table2} from "lucide-react"
import type {Props} from "./Inspector"
import {EvidenceGraph} from "./EvidenceGraph"
import "./evidence.css"

const fields = {
  claim:"Claim", theory:"Theory", construct:"Construct", mechanism:"Mechanism",
  intervention:"Intervention", comparator:"Comparator", population:"Population",
  outcome:"Outcome", estimate:"Estimate", uncertainty:"Uncertainty",
  limitations:"Limitations", relation:"Relevance to the question"
}
type Field=keyof typeof fields
type Row=Record<Field,string>&{claim_id:string,source_id:string,passage_id:string,locator:string}
type View="matrix"|"graph"
export type Trace={view:View,claim?:string,branch?:string,edge?:number}
type Input=Props & {openNode:(id:string)=>void,initial?:Trace}

const keys=Object.keys(fields) as Field[]
const missing=(v:string)=>!v?.trim()||/^unknown$/i.test(v.trim())
export function fieldState(values:string[]){
  if(values.some(missing))return "Missing detail"
  if(values.length<2)return "Single claim"
  return new Set(values.map(v=>v.trim().toLowerCase())).size===1?"Same wording":"Different wording"
}

// This static example is isolated from state and never submitted or used for a decision.
const examples=[
  {title:"Workshop procedures",claim:"A checklist shortened documentation time by 12%.",text:"A checklist reduced documentation time by 12% in supervised workshops.",theory:"Procedural standardisation",construct:"Task efficiency",mechanism:"Explicit prompts reduce recall demands",population:"Supervised trainees",intervention:"Checklist",comparator:"Usual procedure",outcome:"Documentation time",estimate:"12% reduction",limitations:"Diagnostic skill was outside scope.",relation:"Documentation is a different outcome from diagnosis."},
  {title:"Learning to diagnose",claim:"Handbook-only apprentices made more errors.",text:"Handbook-only apprentices made more errors diagnosing unfamiliar faults.",theory:"Experiential learning",construct:"Transfer to new problems",mechanism:"Feedback may guide diagnosis",population:"Apprentices",intervention:"Handbook alone",comparator:"unknown",outcome:"Diagnostic errors",estimate:"unknown",limitations:"The comparator is missing.",relation:"Directly relevant, but the comparison is unclear."},
  {title:"Guided practice",claim:"Practice time differed between groups.",text:"Apprentices with mentors had twice as much guided practice as the handbook group.",theory:"Experiential learning",construct:"Practice exposure",mechanism:"Extra practice may affect performance",population:"Apprentices",intervention:"Mentoring",comparator:"Handbook alone",outcome:"Practice time",estimate:"Twice as long",limitations:"The study did not isolate the effect of mentoring.",relation:"Practice time may confound the comparison."}
]
const sampleSources=examples.map((e,i)=>({id:"s"+i,title:e.title,passages:[{id:"p"+i,claim_id:"c"+i,source_id:"s"+i,locator:"Illustration "+(i+1),text:e.text}]}))
const sampleRows=examples.map((e,i)=>({...e,uncertainty:"unknown",...sampleSources[i].passages[0],passage_id:sampleSources[i].passages[0].id}))
const sampleGraph={
  nodes:sampleRows.flatMap(r=>[{id:r.source_id,type:"paper",label:r.title},{id:r.id,type:"passage",label:r.locator},{id:r.claim_id,type:"claim",label:r.claim}]),
  edges:sampleRows.flatMap(r=>[
    {source:r.id,target:r.source_id,type:"derived-from",passage_id:r.id,locator:r.locator},
    {source:r.id,target:r.claim_id,type:"supports",passage_id:r.id,locator:r.locator}
  ]).concat([{source:"c2",target:"c1",type:"qualifies",passage_id:"p2",locator:"Illustration 3"}])
}

function RowEdit({matrixId,row,save,cancel,busy}:{matrixId:string,row:Row,save:(key:Field,text:string,reason:string)=>void,cancel:()=>void,busy:boolean}){
  const [key,setKey]=useState<Field>("claim")
  const [text,write]=useState(row.claim)
  const [reason,note]=useState("")
  return <form className="stack ev-change" onSubmit={e=>{e.preventDefault();save(key,text.trim(),reason.trim())}}>
    <input name="matrix" type="hidden" value={matrixId}/>
    <input name="claim" type="hidden" value={row.claim_id}/>
    <label>Matrix field<select name="field" value={key} onChange={e=>{const k=e.target.value as Field;setKey(k);write(row[k]);note("")}}>
      {keys.map(f=><option value={f} key={f}>{fields[f]}</option>)}
    </select></label>
    <div><small>Current value</small><p>{row[key]}</p></div>
    <label>Revised value<textarea name="value" required maxLength={8000} value={text} onChange={e=>write(e.target.value)}/></label>
    <label>Reason for change<input name="reason" maxLength={4000} required value={reason} onChange={e=>note(e.target.value)}/></label>
    <p className="notice">Gate B, synthesis, audits and Gate C will require review again. The graph stays unchanged. Check it separately if the claim changes.</p>
    <div className="row"><button className="primary" disabled={busy||!text.trim()||!reason.trim()||text.trim()===row[key]}>Save revision</button>
    <button type="button" onClick={cancel} disabled={busy}>Cancel</button></div>
  </form>
}

function SourceCard({state,row}:{state:any,row:Row}){
  const source=state.sources.find((s:any)=>s.id===row.source_id&&!s.excluded&&s.admitted!==false)
  const passage=source?.passages.find((p:any)=>p.id===row.passage_id && !p.rejected && !source.rejected?.includes(p.id) && p.locator===row.locator)
  return passage?<div className="ev-source">
    <span className="eyebrow"><BookOpen/> Exact passage</span>
    <h3>{source.title}</h3><small>{row.locator}</small><blockquote>{passage.text}</blockquote>
  </div>:<p className="error">Passage unavailable at this location.</p>
}

type LinkSource={passage_id:string,locator:string,title:string,text:string}
type Link={source:string,target:string,type:"qualifies"|"contradicts",passage_id:string,locator:string}

function LinkEdit({options,graph,graphId,target,busy,cancel,save}:{
  options:LinkSource[],graph:any,graphId:string,target:{id:string,label:string},busy:boolean,
  cancel:()=>void,save:(link:Link,reason:string)=>void
}){
  const [pid,choose]=useState(options.length===1?options[0].passage_id:"")
  const [type,change]=useState<Link["type"]>("qualifies")
  const [reason,note]=useState("")
  const source=options.find(r=>r.passage_id===pid)
  const duplicate=source&&graph.edges.some((e:Link)=>e.passage_id===pid&&e.target===target.id&&e.type===type)
  return <form className="card stack ev-link" onSubmit={event=>{
    event.preventDefault()
    if(!busy&&source&&!duplicate&&reason.trim())save({
      source:pid,passage_id:pid,locator:source.locator,type,target:target.id
    },reason.trim())
  }}>
    <input name="graph" type="hidden" value={graphId}/>
    <input name="target" type="hidden" value={target.id}/>
    <span className="eyebrow">Link evidence to this claim</span>
    <h3>{target.label}</h3>
    <label>Citing passage<select required name="passage" value={pid} onChange={e=>{choose(e.target.value);note("")}}>
      <option value="" disabled>Choose a passage</option>
      {options.map(r=><option key={r.passage_id} value={r.passage_id}>{r.title} · {r.locator} · {r.text.slice(0,80)}</option>)}
    </select></label>
    {source&&<blockquote>{source.text}</blockquote>}
    <label>How does this passage affect the claim?<select name="type" value={type} onChange={e=>{change(e.target.value as Link["type"]);note("")}}>
      <option value="qualifies">Qualifies · limits its scope</option>
      <option value="contradicts">Contradicts · reports conflicting evidence</option>
    </select></label>
    {duplicate&&<p role="alert" className="error">This relationship already exists.</p>}
    <label>Reason for relationship<textarea required name="reason" value={reason} maxLength={4000} onChange={e=>note(e.target.value)}/></label>
    <p className="notice">This creates a graph revision and reopens Gate B, synthesis, audits and Gate C. The matrix stays unchanged.</p>
    <div className="row">
      <button className="primary" disabled={busy||!source||duplicate||!reason.trim()}>Save relationship</button>
      <button type="button" disabled={busy} onClick={cancel}>Cancel</button>
    </div>
  </form>
}

function Matrix({matrixId,editing,edit,state,rows,graph,chosen,pick,trace,onSave,busy}:{
  matrixId:string,editing:boolean,edit:(editing:boolean)=>void,
  state:any,rows:Row[],graph:any,chosen:string,pick:(id:string)=>void,trace:(id:string)=>void,
  onSave?:(id:string,key:Field,text:string,reason:string)=>Promise<boolean>,busy:boolean
}){
  const [query,search]=useState("")
  const [diff,differences]=useState(false)
  const [paper,filter]=useState("")
  const title=(r:Row)=>state.sources.find((s:any)=>s.id===r.source_id)?.title||r.source_id
  const filtered=rows.filter(r=>(!paper||r.source_id===paper)&&[title(r),...keys.map(f=>r[f])].join(" ").toLowerCase().includes(query.trim().toLowerCase()))
  const active=filtered.find(r=>r.claim_id===chosen)??filtered[0]
  const number=(r:Row)=>rows.indexOf(r)+1
  const visible=keys.filter(f=>!diff||new Set(filtered.map(r=>r[f]?.trim().toLowerCase())).size>1)
  const related=graph?.edges.filter((e:any)=>e.target===active?.claim_id&&["contradicts","qualifies"].includes(e.type))||[]
  function reset(){search("");filter("");differences(false)}
  return <>
    <div className="ev-filter">
      <input type="search" disabled={editing} aria-label="Search claims and fields" placeholder="Search theories, outcomes, claims…" value={query} onChange={e=>search(e.target.value)}/>
      <select aria-label="Filter by paper" value={paper} disabled={editing} onChange={e=>filter(e.target.value)}>
        <option value="">All papers</option>
        {[...new Set(rows.map(r=>r.source_id))].map(id=><option key={id} value={id}>{title(rows.find(r=>r.source_id===id)!)}</option>)}
      </select>
      <button aria-pressed={diff} disabled={editing} onClick={()=>differences(!diff)}>Only differences</button>
      {(query||paper||diff)&&<button disabled={editing} onClick={reset}>Clear filters</button>}
    </div>
    {!active?<p className="notice">No matching claims. Clear the filters to compare all papers.</p>:
      <div className="ev-layout">
        <div className="ev-frame" role="region" aria-label="Compare matrix rows" tabIndex={0}>
          <table>
            <caption>{filtered.length} of {rows.length} claims · Differences in wording alone do not establish a contradiction.</caption>
            <thead><tr><th scope="col">Study</th>{filtered.map(r=><th key={r.claim_id} scope="col" className={active===r?"ev-active":""}>
              <button disabled={editing} aria-pressed={active===r} onClick={()=>pick(r.claim_id)}><small>Claim {number(r)}</small>{title(r)}</button>
              {graph?.nodes.some((n:any)=>n.id===r.claim_id)&&<button className="ev-trace" disabled={editing} aria-label={"Trace claim "+number(r)} onClick={()=>trace(r.claim_id)}>Trace in graph <ArrowUpRight/></button>}
            </th>)}</tr></thead>
            <tbody>{visible.map(f=>{
              const status=fieldState(filtered.map(r=>r[f]))
              return <tr key={f}><th scope="row">{fields[f]}<small>{status}</small></th>
                {filtered.map(r=><td key={r.claim_id} className={active===r?"ev-active":""}>
                  <button disabled={editing} onClick={()=>pick(r.claim_id)} aria-label={fields[f]+" for claim "+number(r)+" · "+(r[f]||"Unknown")}>
                    {missing(r[f])?<span className="ev-unknown">Unknown</span>:r[f]}
                  </button>
                </td>)}
              </tr>
            })}</tbody>
          </table>
          {!visible.length&&<p className="notice">No different fields in this selection. Compare two or more claims.</p>}
        </div>
        <aside className="ev-aside stack">
          <div className="spread"><span className="eyebrow">Selected · Claim {number(active)}</span>
            {onSave&&!editing&&<button disabled={busy} onClick={()=>edit(true)}><Pencil/> Edit selected row</button>}
          </div>
          <p>{active.claim}</p>
          {related.length>0&&<p className="notice">{related.length} contrary or qualifying link(s). Inspect the graph before approval.</p>}
          <SourceCard row={active} state={state}/>
          {onSave&&editing&&<RowEdit matrixId={matrixId} key={active.claim_id} row={active} busy={busy} cancel={()=>edit(false)} save={async(k,t,why)=>{
            if(await onSave(active.claim_id,k,t,why))edit(false)
          }}/>}
        </aside>
      </div>}
  </>
}

export function Evidence({state:s,act,busy,openNode,initial}:Input){
  const [demo,example]=useState(false)
  const [editing,edit]=useState(false)
  const [mode,switchView]=useState<View>(initial?.view||"matrix")
  const [chosen,pick]=useState(initial?.claim||"")
  const [branch,select]=useState<Partial<Record<View,string>>>(initial?.branch?{[initial.view]:initial.branch}:{})
  const [notice,notify]=useState("")
  const options=(kind:View)=>s.nodes.filter((n:any)=>n.kind===kind&&s.results[n.id])
  function selected(kind:View){
    const list=options(kind)
    return [branch[kind],s.results.gateB?.primary?.[kind],list[0]?.id].find(id=>list.some((n:any)=>n.id===id))
  }
  const matrixId=selected("matrix"),graphId=selected("graph")
  const graph=demo?sampleGraph:s.results[graphId]
  const rows:Row[]=demo?sampleRows:s.results[matrixId]?.rows||[]
  const state=demo?{sources:sampleSources}:s
  const view=mode==="graph"&&graph||!rows.length?"graph":"matrix"
  const matches=rows.filter(r=>[r.claim_id,r.source_id,r.passage_id].includes(chosen))
  const linked=matches.length===1?matches[0]:undefined
  const current=linked?.claim_id||chosen
  const locked=demo||!!s.approvals.gateC
  const target=graph?.nodes.find((n:any)=>n.type==="claim"&&(!chosen||n.id===chosen))
  const passageIds=new Set(graph?.nodes.filter((n:any)=>n.type==="passage").map((n:any)=>n.id))
  const optionsForLink:LinkSource[]=view==="graph"&&target&&!locked?state.sources.flatMap((source:any)=>
    source.excluded||source.admitted===false?[]:source.passages
      .filter((p:any)=>p.source_id===source.id&&p.claim_id!==target.id&&passageIds.has(p.id)&&
        !p.rejected&&!source.rejected?.includes(p.id))
      .map((p:any)=>({passage_id:p.id,locator:p.locator,title:source.title,text:p.text}))
  ):[]
  function show(v:View){switchView(v);notify("")}
  if(!graph&&!rows.length)return <section className="ev-empty card stack">
    <span className="eyebrow">Research evidence</span>
    <h2>Compare the papers behind a claim</h2>
    <p>Run the workflow and approve the corpus at Gate A. The two evidence branches will appear here for review before Gate B.</p>
    <div className="row"><button className="primary" onClick={()=>openNode(s.approvals.gateA?"gateB":s.results.ingest?"gateA":"ingest")}>Open workflow <ArrowRight/></button>
      <button onClick={()=>example(true)}>Explore example</button></div>
    <small>The mentoring example uses synthetic studies. It makes no calls or changes to your project.</small>
  </section>
  return <div className="ev-work stack">
    <div className="spread">
      <div><span className="eyebrow">{demo?"Synthetic example":(s.mode==="preview"?"Preview · ":"")+"Evidence · Revision "+s.revision}</span>
        <h2>{demo?"Can a manual replace mentoring?":s.question||"Review evidence"}</h2>
      </div>
      {demo?<button onClick={()=>{example(false);pick("")}}>Close example</button>:<button disabled={editing} onClick={()=>openNode("gateB")}>Open Gate B <ArrowRight/></button>}
    </div>
    <div className="spread">
      <div className="row ev-switch">
        <button aria-pressed={view==="matrix"} disabled={!rows.length||editing} onClick={()=>show("matrix")}><Table2/> Alignment matrix</button>
        <button aria-pressed={view==="graph"} disabled={!graph||editing} onClick={()=>show("graph")}><Network/> Knowledge graph</button>
      </div>
      <span className="muted">{rows.length} matrix rows · {graph?.nodes.length||0} nodes · {graph?.edges.length||0} relationships</span>
    </div>
    {demo?<p className="notice">Read-only illustration. Compare documentation speed with diagnostic skill. Open claim 2 in the graph to inspect a possible confounder.</p>:
    <>
      <div className="row">
        <span className="badge">{s.approvals.gateC?"Signed · read only":s.approvals.gateB?"Gate B approved":"Gate B pending"}</span>
        {(["matrix","graph"] as View[]).map(k=>options(k).length>1?<label key={k}>{k} branch<select disabled={editing} value={selected(k)} onChange={e=>{select({...branch,[k]:e.target.value});pick("");notify("")}}>
          {options(k).map((n:any)=><option key={n.id} value={n.id}>{n.id}{s.results.gateB?.primary?.[k]===n.id?" · used in synthesis":""}</option>)}
        </select></label>:null)}
        {s.reconciliation&&<details><summary>All branch checks · {s.reconciliation.blockers.length} blockers · {s.reconciliation.warnings.length} warnings</summary>
          {s.reconciliation.blockers.map((x:string)=><p key={x} className="error">{x}</p>)}
          {s.reconciliation.warnings.map((x:string)=><p key={x}>{x}</p>)}
        </details>}
      </div>
      {notice&&<p role="status" className="success">{notice}</p>}
    </>}
    {view==="matrix"?<Matrix key={matrixId} matrixId={matrixId} editing={editing} edit={edit} rows={rows} state={state} graph={graph} chosen={current} pick={pick}
      busy={busy||s.running} trace={id=>{pick(id);show("graph")}}
      onSave={locked?undefined:async(id,key,text,reason)=>{
        const value={...s.results[matrixId],rows:rows.map(r=>r.claim_id===id?{...r,[key]:text}:r)}
        const saved=await act("edit",{id:matrixId,value,reason})
        if(saved){pick(id);notify("Revision "+saved.revision+" saved. Recheck Gate B before synthesis.")}
        return !!saved
      }}/>:editing&&target&&!locked?<LinkEdit options={optionsForLink} graph={graph} graphId={graphId} target={target}
        busy={busy||s.running} cancel={()=>edit(false)} save={async(link,reason)=>{
          const value={...graph,edges:[...graph.edges,link]}
          const saved=await act("edit",{id:graphId,value,reason})
          if(saved){edit(false);pick(link.target);notify("Graph revision "+saved.revision+" saved. Review the new relationship at Gate B.")}
        }}/>:<>
        <EvidenceGraph key={graphId} state={state} graph={graph} selected={chosen} initialEdge={initial?.branch===graphId&&initial?.claim===chosen?initial?.edge:undefined} onSelect={pick}/>
        <div className="row">
        {target&&!locked&&<details key={target.id+s.revision} className="card"><summary>Revise claim or link a construct</summary>
          <form className="stack" onSubmit={async e=>{
            e.preventDefault()
            const form=new FormData(e.currentTarget)
            const label=String(form.get("label")).trim(), concept=String(form.get("concept")).trim()
            const nodes=graph.nodes.map((n:any)=>n.id===target.id?{...n,label}:n)
            const edges=[...graph.edges]
            if(concept){
              const source=edges.find(e=>e.type==="supports"&&e.target===target.id&&e.source===e.passage_id)
              if(!source){notify("Restore the supporting passage before linking a construct.");return}
              const existing=nodes.find((n:any)=>n.type==="construct"&&n.label===concept)
              const key=existing?.id||"concept-"+crypto.randomUUID()
              if(!existing)nodes.push({id:key,type:"construct",label:concept})
              if(!edges.some(e=>e.source===target.id&&e.target===key&&e.type==="supports"))
                edges.push({...source,source:target.id,target:key})
            }
            const saved=await act("edit",{id:graphId,value:{...graph,nodes,edges},reason:form.get("reason")})
            if(saved)notify("Graph revised. Review the changed links and claims at Gate B.")
          }}>
            <label>Graph claim<textarea name="label" required defaultValue={target.label}/></label>
            <label>Supported construct (optional)<input name="concept" list="ev-concepts" placeholder="Choose an existing construct or add one"/></label>
            <datalist id="ev-concepts">{graph.nodes.filter((n:any)=>n.type==="construct").map((n:any)=><option key={n.id} value={n.label}/>)}</datalist>
            <small>This reopens Gate B and downstream reviews. Use only the claim’s supporting passage.</small>
            <label>Reason for graph edit<input required name="reason"/></label>
            <button disabled={busy||s.running}>Save graph revision</button>
          </form>
        </details>}
        {optionsForLink.length>0&&<button disabled={busy||s.running} onClick={()=>edit(true)}><Pencil/> Link another passage</button>}
        {matches.length>1&&<details className="card"><summary>{matches.length} linked claims · Choose a matrix row</summary>
          {matches.map(r=><button key={r.claim_id} onClick={()=>{pick(r.claim_id);show("matrix")}}>{r.locator} · {r.claim}</button>)}
        </details>}
        {linked&&<button className="ev-back" onClick={()=>show("matrix")}><GitBranch/> Compare linked claim in matrix</button>}
        </div>
      </>}
  </div>
}
