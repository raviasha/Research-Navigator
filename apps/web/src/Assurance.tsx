import RevisionAudit from "./RevisionAudit"
import FundingBenchmark from "./FundingBenchmark"
import expanded from "./m39.json"
import latest from "./m38.json"
import ResearcherBenchmark from "./ResearcherBenchmark"
import CriticismBenchmark from "./CriticismBenchmark"
import UncertaintyBenchmark from "./UncertaintyBenchmark"
import HypothesisQuality from "./HypothesisQuality"
import {useState} from "react"
import {assuranceReplay} from "./api"
import "./assurance.css"

const tasks:Record<string,string>={
 "Check the evidence":"Locate passages, confirm the edition and compare measurements.",
 "Challenge the reasoning":"Inspect rival explanations, controls and citation links.",
 "Explore the research gap":"Check search limits and identify missing evidence.",
 "Improve the hypothesis":"Compare revisions and preserve important qualifications.",
 "Assess feasibility":"Check resources, experimental plans and admission decisions.",
 "Review and approve":"Inspect objections, audit status and benchmark evidence."
}

function save(name:string,data:any){
 const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}))
 const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
}

function Results({d}:{d:any}){
 const fixture=d.origin==="fixture"
 return <div className="stack">
 <div className="eyebrow">{fixture?"Controlled fault · no inference":"Recorded local run · synthetic studies"}</div>
 <h3>{fixture?"Which checks detect the planted faults?":"Three approaches tied. All missed the clean controls."}</h3>
 <p>{fixture?"All arms receive the same deliberately flawed draft. Toggle a diagnostic to see what it detects. This measures rule behavior only.":"Qwen called all 48 statements contradicted. Every answer included a matching quotation. That check alone could not establish whether the conclusion followed."}</p>
 <div className="bn-scroll"><table><thead><tr>{["Arm","Correct","Exact quotes","False alarms","Failed","Tokens","Seconds"].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>
 {["A","B","C"].map((a,i)=>{const x=d.statistics[a];return <tr key={a}><td><b>{a}</b> {["Single prompt","Staged","Staged + rules"][i]}</td><td>{x.correct}/{x.total}</td><td>{x.anchor}/{x.total}</td><td>{x.false_positives}</td><td>{x.failed}</td><td>{x.tokens.toLocaleString()}</td><td>{(x.ms/1000).toFixed(1)}</td></tr>})}
 </tbody></table></div>
 <small>{d.model} · {d.physical_calls} actual calls · US$0 · {d.repeats} repeat{d.repeats===1?"":"s"} per case. Staged arms share a plan and draft. Both include those costs in the table.</small>
 {Object.keys(d.rules).map(k=><article className="rn-tile" key={k}><b>{k} · {({"RA-012":"Measurement","RA-013":"Novelty","RA-014":"Citation"} as any)[k]}</b>
 {["checks","recheck"].map(phase=><p key={phase}>{phase==="checks"?"Before revision":"After revision"} · {Object.entries(d.rules[k][phase]).map(([v,n])=>v+" "+n).join(" · ")}</p>)}</article>)}
 {!fixture&&<>
 <details><summary>Inspect a held claim · 91% precision</summary>
 <blockquote>{d.cases[3].sources.S1}</blockquote><p>The writer labelled the original statement contradicted but repeated the wrong metric in its own claim. RA-012 caught it in both repetitions. The revision left it unchanged. These holds have no approval status.</p></details>
 <details><summary>Paired differences and limitations</summary>
 <p>B minus A measures staging. C minus B isolates three draft checks. C minus A compares the combined change. This small experiment does not cover the entire production workflow or human review.</p>
 {Object.entries(d.differences).map(([k,v]:[string,any])=><p key={k}>{k} · {(v.difference*100).toFixed(1)} percentage points · 95% interval [{(v.low*100).toFixed(1)}, {(v.high*100).toFixed(1)}]</p>)}
 <p>Eight case clusters produced identical paired scores. A zero-width interval here gives no assurance of equal performance on other tasks. {d.identical_repeats}/24 repeated outputs were identical.</p>
 <p>{d.startup}</p><p>{d.limits}</p></details>
 <details><summary>Independent scoring rubric · human review pending</summary>
 <p>{d.rubric.scale}</p>{Object.entries(d.rubric.dimensions).map(([k,v])=><p key={k}>{k.replace("_"," ")} · {String(v)}%</p>)}
 <p>Verification uses equal weights for support, uncertainty and testability. No human ratings have been supplied.</p></details>
 </>}
 <button onClick={()=>save(fixture?"controlled-checks.json":"m33-comparison.json",d)}>Download comparison JSON</button></div>
}

export default function Assurance({s}:{s:any}){
 const [tab,setTab]=useState(""),[query,setQuery]=useState("")
 const [enabled,setEnabled]=useState(["RA-012","RA-013","RA-014"])
 const [data,setData]=useState<any>(null),[error,setError]=useState(""),[waiting,setWaiting]=useState(false)
 const [role,setRole]=useState(""),[group,setGroup]=useState("")
 const [pin,pick]=useState("")
 if(!s.assurance_library)return null
 const snaps={...s.assurance_catalogues,[s.assurance_library.hash]:s.assurance_library}
 const catalogue=snaps[pin]||s.assurance_library
 const groups=Object.keys(tasks).filter(g=>catalogue.rules.some((r:any)=>r.group===g))
 const labels:Record<string,string>={Guard:"Software safeguard",Review:"Scientific review",Choice:"Researcher decision",Study:"Evaluation only",Retire:"Historical policy"}
 const overview=!!groups.length&&!role&&!group&&!query.trim()
 const matches=catalogue.rules.filter((r:any)=>(!role||role===r.role)&&(!group||group===r.group)&&JSON.stringify(r).toLowerCase().includes(query.trim().toLowerCase()))
 const traces=(s.assurance_events||[]).filter((x:any)=>!pin||x.pin===pin).slice().reverse()
 async function load(t:string){
   setTab(t);setData(null);setError("")
   if(t!=="Recorded comparison"&&t!=="Run fixture")return
   setWaiting(true)
   try{setData(t==="Recorded comparison"?await fetch("/m33.json").then(r=>r.json()):await assuranceReplay(enabled))}
   catch{setError("Could not load this comparison. Check the local service.")}
   finally{setWaiting(false)}
 }
 return <section className="card stack ra">
 <div className="spread"><div><div className="eyebrow">M31–M48 · Research assurance</div><h3>From a claim to its checks</h3></div>
 <small>{catalogue.rules.length} rules · {traces.length} events</small></div>
 <div className="row">{["Rule library","Execution trace","Revision audit","Two-way review","Adaptive evidence","Objection outcomes","Researcher benchmark","Criticism benchmark","Uncertainty benchmark","Hypothesis quality","Recorded comparison","Run fixture"].map(t=><button key={t} disabled={waiting} aria-pressed={tab===t} onClick={()=>load(tab===t?"":t)}>{t}</button>)}</div>
 {tab&&<div className="stack">
 {tab==="Revision audit"&&<RevisionAudit/>}
 {tab==="Two-way review"&&<FundingBenchmark/>}
 {tab==="Adaptive evidence"&&<ResearcherBenchmark result={expanded.result} adaptive/>}
 {tab==="Objection outcomes"&&<ResearcherBenchmark result={latest.result}/>}
 {tab==="Researcher benchmark"&&<ResearcherBenchmark/>}
 {tab==="Criticism benchmark"&&<CriticismBenchmark/>}
 {tab==="Uncertainty benchmark"&&<UncertaintyBenchmark/>}
 {tab==="Hypothesis quality"&&<HypothesisQuality/>}
 {["Rule library","Execution trace"].includes(tab)&&<>
 <label>Catalogue snapshot<select value={pin} onChange={e=>{pick(e.target.value);setRole("");setGroup("")}}><option value="">Installed catalogue · all events</option>
 {Object.keys(snaps).map(k=><option key={k} value={k}>{k.slice(0,14)} {k===s.assurance_pin?"· pinned to project":""}</option>)}</select></label>
 <label>Find a rule or stage<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Try RA-004 or coherence"/></label></>}
 {tab==="Rule library"&&<>
 <p>Software verifies records. Researchers decide which scientific questions to pursue. Mandatory gates remain in force. Experiments cannot approve research.</p>
 {!!groups.length&&<div className="row">
  <label>Research task<select value={group} onChange={e=>setGroup(e.target.value)}>
   <option value="">All tasks</option>{groups.map(g=><option key={g}>{g}</option>)}
  </select></label>
  <label>Decision authority<select value={role} onChange={e=>setRole(e.target.value)}>
   <option value="">All roles</option>{Object.entries(labels).map(([k,label])=><option key={k} value={k}>{label} ({catalogue.rules.filter((r:any)=>r.role===k).length})</option>)}
  </select></label>
  <small aria-live="polite">{matches.length} of {catalogue.rules.length} rules</small>
 </div>}
 {overview&&<div className="task-index">{groups.map(g=><button key={g} onClick={()=>setGroup(g)}><b>{g}</b><small>{tasks[g]}</small></button>)}</div>}
 {!overview&&groups.length>0&&<button onClick={()=>{setRole("");setGroup("");setQuery("")}}>Return to all tasks</button>}
 {!overview&&matches.map((r:any)=>
 <details data-rule={r.id} key={r.id}><summary><b>{r.id} · {r.name}</b><small>{r.role&&labels[r.role]+" · "}{r.kind} · {r.severity} · v{r.version}</small></summary>
 {r.role==="Retire"&&<strong>Historical comparisons only. No automatic selection authority.</strong>}
 <p>{r.rationale}</p><p><b>When</b> {r.stages.join(", ")} · {r.status}</p><p><b>Check</b> {r.evidence}</p><p><b>If unresolved</b> {r.action}</p>
 <p><b>Dependencies</b> {r.depends.join(", ")||"No prerequisite rule"}</p><code>{r.implementation}</code><p>{r.test}</p><small>{r.owner} · {r.history}</small><p>{r.evaluation}</p></details>)}
 <button onClick={()=>save("assurance-catalogue.json",catalogue)}>Download catalogue and prompt hashes</button></>}
 {tab==="Execution trace"&&<>
 {!traces.length&&<p>Run a workflow or review a manuscript to see versioned evidence here. Historical runs without a snapshot stay ungraded.</p>}
 <small>Unknown means the check lacks evidence. A skipped check is marked not applicable. Past decisions stay visible after revision. Only the workflow gates can approve research.</small>
 {traces.filter((v:any)=>JSON.stringify([v.node,v.stage,v.results]).toLowerCase().includes(query.toLowerCase())).map((v:any,i:number)=>
 <details key={v.at+i}><summary>{v.node} · revision {v.revision} · {v.origin}<small>{v.results.map((r:any)=>r.id+" "+r.result).join(" · ")}</small></summary>
 <p>{v.actor} · {v.at} · snapshot {v.pin.slice(0,12)}</p>
 {!!v.issues?.length&&<section className="stack"><b>Objections · {v.issues.filter((x:any)=>x.pending).length} open</b>
 {v.issues.map((x:any)=><article key={x.id}><strong>{x.criticism||x.id}</strong>
 <p>{x.pending?"Open":x.choice} · {x.action||"Review"} {x.target&&" · "+x.target}</p>
 {x.excerpt&&<blockquote>{x.excerpt}</blockquote>}<p>{x.reason}</p>{x.request&&<p>{x.request}</p>}</article>)}</section>}
 {v.results.map((r:any)=><article key={r.id}><b>{r.id} v{r.version} · {r.severity} · {r.result}</b>{v.stage==="synthesis"&&r.version==="1.0.0"&&/^RA-03[3-7]$/.test(r.id)&&r.result==="fail"&&r.reason==="Validation failed. Inspect the evidence."&&<p><b>Historical reporting issue</b> · This version lacked a reporting handler. Review the underlying record before drawing a conclusion.</p>}
 <p>{r.reason}</p>{r.action!=="None"&&<p>Next · {r.action}</p>}</article>)}
 <pre>{JSON.stringify({run:v.run,input:v.input_hash,output:v.output_hash,evidence:v.evidence,calls:v.calls},null,2)}</pre></details>)}
 </>}
 {tab==="Run fixture"&&<>
 <p>Try synthetic inputs in isolation. Production rules and all research approvals remain unchanged.</p>
 {catalogue.rules.filter((r:any)=>r.stages.includes("comparison")&&r.severity==="experimental").map((r:any)=><label key={r.id}><input type="checkbox" disabled={waiting} checked={enabled.includes(r.id)} onChange={e=>{setData(null);setEnabled(e.target.checked?[...enabled,r.id]:enabled.filter(x=>x!==r.id))}}/> {r.name}</label>)}
 <button disabled={waiting} onClick={()=>load(tab)}>Recheck controlled drafts</button></>}
 {waiting&&<p>Loading comparison…</p>}{error&&<p role="alert">{error}</p>}{data&&<Results d={data}/>}
 </div>}
 </section>
}
