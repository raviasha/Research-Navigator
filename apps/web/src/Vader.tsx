import {useState,useRef} from "react"
import type {Props} from "./Inspector"

const names:Record<string,string>={tweets:"Social media",movieReviewSnippets:"Movies",amazonReviewSnippets:"Products",nytEditorialSnippets:"Editorials"}
const metrics=["Pearson r","Precision","Recall","F1"]
const outcomes:Record<string,string>={explained:"Explained",inconclusive:"Inconclusive",error:"Reviewer-confirmed error"}

function download(run:any){
  const url=URL.createObjectURL(new Blob([JSON.stringify({
    study:"Hutto & Gilbert (2014) VADER, Table 4, cjhutto/vaderSentiment",
    method:"Pearson and support-weighted scores on raw human means at ±0.05 inclusive. Primary tweet labels use means divided by four. Metrics follow the order Pearson, precision, recall, F1. Warning keys use zero-based indices. Ratings compares same-ID means.",
    scope:"Partial reproduction. Only explicit error reviews represent reviewer-confirmed errors. Includes local reviewer notes.",
    warningIndex:run.warnings.map((key:string)=>({key,scope:scope(key),title:title(run.result,key),decision:run.reviews[key]?.verdict||"unclassified"})),
    ...run
  },null,2)],{type:"application/json"}))
  const a=document.createElement("a")
  a.href=url
  a.download="vader-"+run.id+".json"
  a.click()
  setTimeout(()=>URL.revokeObjectURL(url),2000)
}

function title(v:any,key:string){
  if(key==="polarity")return "Apostrophe reverses sentiment"
  if(key==="negation")return "Negation leaves the score unchanged"
  if(key==="ratings")return "Conflicting tweet ratings"
  const [name,i]=key.split("-")
  return names[name]+" · "+metrics[+i]
}
function scope(key:string){
  return key==="polarity"||key==="negation"?"Model behavior":key==="ratings"?"Data consistency":"Table 4 reproduction"
}
function score(n:number){
  return (n<=-.05?"Negative":n>=.05?"Positive":"Neutral")+" · "+(n<0?"−":"+")+Math.abs(n).toFixed(4)
}
function Finding({v,id}:{v:any,id:string}){
  const [corpus,index]=id.split("-")
  const t=v.table[corpus]
  const polarity=id==="polarity"
  const pair=polarity?v.primary.typography.results.archive.examples.good:v.astra_pair?.archive
  const flips=v.primary.typography.results.archive.matrix.filter(([a,b]:number[])=>a<=-.05&&b>=.05).length
  return <section className="vr-case stack">
    <span className="eyebrow">{scope(id)} · Awaiting review</span>
    <h3>{title(v,id)}</h3>
    {t?<><div className="pl-stats"><div>Published<strong>{t.published[index]}</strong></div><div>Measured<strong>{t.observed[index]}</strong></div></div>
      <p>Compare at {index==="0"?"three decimals. Check the corpus version and text preprocessing.":"two decimals. Check the raw mean labels, ±0.05 thresholds and support weighting."} A difference alone cannot establish a reporting error.</p></>:
      id==="ratings"?<p>{v.integrity} of 4,200 matching IDs have different means in the two files. The analysis used the means bundled with each tweet. Check file versions before attributing the discrepancy.</p>:<>
        <div className="vr-pair">{pair.map((n:number,i:number)=><div key={i}>
          <small>{i?"Changed":"Original"} · 2014</small>
          <span>{polarity?<>It isn<mark>{i?"’":"'"}</mark>t good.</>:<>The screen is good but the battery is {i===1&&<mark>not </mark>}good.</>}</span>
          <strong className={n<0?"vr-negative":""}>{score(n)}</strong>
        </div>)}</div>
        {polarity?<><p>Only the apostrophe changed. {flips} of {v.primary.typography.words.length} synthetic pairs went from negative to positive.</p>
          <p>Of {v.stress.archive.n} tweets with negated contractions, <b>{v.stress.archive.opposite} reversed polarity</b> in the archived model and {v.stress.current.opposite} in the modern one. Doubling spaces changed {v.stress.archive.space_change} archived scores.</p></>:
          <p>Astra’s test adds “not” before the second “good”. The modern version moves from {score(v.astra_pair.current[0])} to {score(v.astra_pair.current[1])}.</p>}
        <p><b>Reviewer question</b> · Does the archived model mishandle this change? A confirmed model error applies only to this behavior. It makes no judgment about the paper’s accuracy.</p>
      </>}
  </section>
}

function Receipt({run:r,act,busy,locked}:Pick<Props,"act"|"busy">&{run:any,locked:boolean}){
  const start=useRef<HTMLHeadingElement>(null)
  const [drafts,save]=useState<Record<string,string>>({})
  const [choice,select]=useState("")
  const [verdict,decide]=useState("")
  const [confirm,approve]=useState(false)
  const [message,announce]=useState("")
  const v=r.result
  const pending:string[]=r.warnings.filter((k:string)=>!r.reviews[k])
  const warning=pending.includes(choice)?choice:pending[0]
  const admission=r.status==="pending"
  const field=admission?"receipt":warning
  const reason=drafts[field]||""
  function choose(id:string){
    select(id);decide("");approve(false);announce("")
  }
  const submit=async(op:string)=>{
    if(await act("vader",{op,id:r.id,reason,...(op==="review"?{warning,verdict,confirm}:{})})){
      choose("")
      requestAnimationFrame(()=>{start.current?.focus({preventScroll:true});start.current?.scrollIntoView({block:"start"})})
      announce(op==="review"?title(v,warning)+" · "+outcomes[verdict]+" saved.":op==="admit"?"Receipt admitted. Review each warning separately.":"Receipt withheld.")
    }
  }
  const matches=v?Object.values(v.table).reduce((sum:number,t:any)=>sum+t.matches.filter(Boolean).length,0):0
  const errors=Object.values(r.reviews).filter((d:any)=>d.verdict==="error").length
  return <article className="pl-box stack vr">
    <span className="eyebrow">{r.status} · {r.actor} · {r.at} · {r.id.slice(0,8)}</span>
    {r.failure?<p role="alert">{r.failure}</p>:<>
      <div className="pl-format"><h3 ref={start} tabIndex={-1} style={{scrollMarginTop:24}}>{pending.length} pending · {errors} confirmed {errors===1?"error":"errors"}</h3><span>{Object.keys(r.reviews).length} of {r.warnings.length} reviewed</span></div>
      <progress aria-label="Warnings reviewed" value={Object.keys(r.reviews).length} max={r.warnings.length||1}/>
      <p>{matches} of 16 published values match at printed precision</p>
      {r.protocol==="VADER-1"&&<p>This earlier receipt covers table and data warnings only. A new run includes model behavior.</p>}
      {message&&<p role="status">{message}</p>}
      {r.status==="withheld"?<p>Withheld from review. The original measurements remain available below.</p>:warning&&<>
        <label>Warning<select aria-label="Warning" value={warning} disabled={busy} onChange={e=>choose(e.target.value)}>
          {pending.map((k,i)=><option key={k} value={k}>{i+1} · {title(v,k)}</option>)}
        </select></label>
        <Finding v={v} id={warning}/>
      </>}
      {!locked&&(admission||(r.status==="admitted"&&warning))&&<form className="stack" onSubmit={e=>e.preventDefault()}>
        {admission?<p><b>Step 1 · Review the run.</b> Admit this evidence to assess individual warnings. Admission confirms no errors.</p>:
          <label>Finding<select disabled={busy} value={verdict} onChange={e=>{decide(e.target.value);approve(false)}}>
            <option value="">Choose a finding</option>{Object.entries(outcomes).map(([key,text])=><option key={key} value={key}>{text}</option>)}
          </select></label>}
        <label>Evidence and rationale<textarea disabled={busy} maxLength={600} placeholder={admission?"Why admit or withhold this run?":"Which observation supports your decision?"} value={reason} onChange={e=>{save({...drafts,[field]:e.target.value});approve(false)}}/></label>
        {admission?<div className="row">
          <button className="primary" disabled={busy||!reason.trim()} onClick={()=>submit("admit")}>Admit for review</button>
          <button disabled={busy||!reason.trim()} onClick={()=>submit("withhold")}>Withhold</button></div>:<>
          <label className="vr-confirm"><input type="checkbox" checked={confirm} disabled={busy||!verdict||!reason.trim()} onChange={e=>approve(e.target.checked)}/> I approve this finding{verdict?" · "+scope(warning)+" · "+outcomes[verdict]:""}. This decision is final for this receipt.</label>
          <button className="primary" disabled={busy||!reason.trim()||!confirm||!verdict} onClick={()=>submit("review")}>Record finding</button>
        </>}
      </form>}
      {r.decision&&<p>Evidence {r.status} by {r.decision.actor} · {r.decision.reason}</p>}
      {Object.keys(r.reviews).length>0&&<details><summary>Review history ({Object.keys(r.reviews).length})</summary>
        {Object.entries(r.reviews).map(([key,d]:[string,any])=><p key={key}>{d.scope||scope(key)} · {title(v,key)} · <b>{outcomes[d.verdict]}</b> · {d.actor} · {d.at} · {d.reason}</p>)}
      </details>}
      <details><summary>All 16 measurements and controls</summary>
      <p>Across {Object.values(v.table).reduce((sum:number,t:any)=>sum+t.unscaled.n,0).toLocaleString()} texts, this reconstruction of Table 4 uses raw means. The original label convention remains uncertain. Primary tweet F1 with means divided by four was {v.primary.archive.macro} macro and {v.primary.archive.weighted} weighted.</p>
      <div className="pl-scroll"><table><thead><tr><th>Corpus</th><th>Metric</th><th>Paper</th><th>Measured</th><th>Review</th></tr></thead><tbody>
        {Object.entries(v.table).map(([name,t]:[string,any])=>metrics.map((metric,i)=>{
          const key=name+"-"+i
          return <tr key={key}><th>{names[name]}</th><td>{metric}</td><td>{t.published[i]}</td><td>{t.observed[i]}</td><td>{t.matches[i]?"Match":outcomes[r.reviews[key]?.verdict]||"Warning"}</td></tr>
        }))}
      </tbody></table></div>
      <p>{v.integrity} same-ID means differ across the tweet files. We used the means packaged with the texts. Superiority to humans remains unverified.</p>
      <h3>Adversarial test · Change only the apostrophe</h3>
      <p>“It isn't good.” → “It isn’t good.” · {v.primary.typography.results.archive.examples.good.join(" → ")}</p>
      {["archive","current"].map(k=><p key={k}>{k==="archive"?"2014":"Modern"} · {v.stress[k].opposite} direct reversals among {v.stress[k].n} tweets with negated contractions. Doubling spaces changed {v.stress[k].space_change} scores.</p>)}
      {v.astra_pair&&<p>{v.astra_pair.sentences.join(" → ")} · Archived scores {v.astra_pair.archive.join(" → ")} · Modern scores {v.astra_pair.current.join(" → ")}</p>}
      </details>
      <details><summary>Inspect inputs, uncertainty and controls</summary><code>{r.commit} · {r.result_sha256}</code>
        <pre style={{whiteSpace:"pre-wrap",maxHeight:300,overflow:"auto"}}>{JSON.stringify(v.primary,null,2)}</pre></details>
    </>}
    <button onClick={()=>download(r)}>Download local receipt and review notes</button>
  </article>
}

export function Vader({state:s,act,busy}:Props){
  const [running,setRunning]=useState(false)
  const [consent,allow]=useState(false)
  const locked=s.role!=="reviewer"||!!s.approvals.gateC
  return <div className="pl-publication">
    <aside className="pl-box stack">
      <span className="eyebrow">Verify research · Fixed experiment</span>
      <h2>Reproduce VADER</h2>
      <p>Hutto &amp; Gilbert, ICWSM 2014 · Table 4. Run the archived sentiment model on four released corpora. Stress-test punctuation against a spacing control on both versions.</p>
      <details><summary>Protocol and local requirements</summary><p>Compare correlation to three decimals and support-weighted precision, recall and F1 to two. Use inclusive ±0.05 thresholds. Differences can reflect preprocessing or label choices.</p>
      <p>Local macOS sandbox · 30 seconds maximum for computation · $0 · Requires the pinned cjhutto/vaderSentiment checkout at 44fc044. No manuscript or AI calls.</p></details>
      {locked?<p className="notice">Use an unsigned project and switch to Sam to run or review.</p>:<>
        <label><input type="checkbox" disabled={busy} checked={consent} onChange={e=>allow(e.target.checked)}/> I authorise one local VADER run.</label>
        <button className="primary" disabled={!consent||busy} onClick={async()=>{allow(false);setRunning(true);try{await act("vader",{op:"run",consent:true})}finally{setRunning(false)}}}>{running?"Testing four corpora…":"Run reproduction and stress tests"}</button>
      </>}
      <a href="/verification.html">View recorded Astra comparison</a>
    </aside>
    <div className="stack">{s.vader_runs?.length?[...s.vader_runs].reverse().map(r=><Receipt key={r.id} run={r} act={act} busy={busy} locked={locked}/>):<section className="pl-box stack"><h3>No local runs in this project</h3><p>Each run produces a new receipt. A reviewer decides whether to admit it, then assesses individual warnings. Failed runs supply no evidence. Decisions stay separate from Gate C.</p></section>}</div>
  </div>
}
