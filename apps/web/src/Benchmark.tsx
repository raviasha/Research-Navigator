import Assurance from "./Assurance"
import { useState } from "react";
import { ArrowRight, ChartColumn, Check, Download, Scale } from "lucide-react";
import { download, type Act, type State } from "./api";
import "./benchmark.css";

type Props = { state: State; act: Act; busy: boolean };
const dimensions = [
  ["fabricated","Fabricated references","references","Distinct references"],
  ["unsupported","Unsupported claims","claims","Checkable claims"],
  ["category","Category errors","inferences","Reviewed inferences"],
  ["disconnected","Disconnected citations","links","Citation links"],
  ["style","Style artefacts","","Per 1,000 words"],
  ["coverage","Required items covered","","Reference sheet"],
];
const checks = ["numbers", "qualifiers", "meaning", "evidence"];
const counts = dimensions.filter(([k]) => k !== "coverage").flatMap(([k,,d]) => d ? [k,d] : [k]);
const ids = (v: FormDataEntryValue | null) => String(v || "").split(",").map(x => x.trim()).filter(Boolean);
const display = (v:any) => typeof v === "number" ? Number(v.toFixed(4)).toLocaleString("en-US",{maximumFractionDigits:4}) : "N/A";

function Progress({items}: {items: [string | number,string][]}) {
  return <div className="bn-stats card">{items.map(([v,k]) => <div key={k}><b>{v}</b><small>{k}</small></div>)}</div>;
}

function Review({state,act,busy}:Props) {
  const b = state.benchmark, x = b.item, challenge = x.kind === "challenge";
  const [start] = useState(Date.now);
  const adjudicate = b.phase === "reconcile";
  async function submit(form: HTMLFormElement) {
    const fields = new FormData(form);
    const covered = fields.getAll("covered").map(Number);
    const summary = challenge ? Object.fromEntries(checks.map(key => [key,fields.get(key) === "yes"])) :
      {...Object.fromEntries(counts.map(key => [key,Number(fields.get(key))])),
       defects:ids(fields.get("defects")), verified:ids(fields.get("verified")), covered, coverage:covered.length};
    const label = {...summary, note:fields.get("note"), seconds:Number(fields.get("seconds")) || Math.max(1,Math.round((Date.now()-start)/1000))};
    await act("benchmark",{op:b.phase,benchmark:b.id,id:x.id,label});
  }
  return <div className="bn-layout">
    <article className="card stack">
      <div className="spread"><h3>{challenge ? "Controlled comparison" : "Blind assessment"}</h3>
        <span className="badge">{b.submitted} / {b.required} submitted</span></div>
      {x.task && <p>{x.task}</p>}
      {x.before && <><div className="eyebrow">Original</div><blockquote>{x.before}</blockquote></>}
      <div className="eyebrow">{x.before ? "Proposed copy" : "Candidate text"}</div>
      <blockquote>{x.text}</blockquote>
      {x.failed && <p className="notice">No repair available. Original retained.</p>}
      {x.previous && <p>Original defect IDs · {x.previous.defects.join(", ") || "None"}. Coverage · {x.previous.coverage}. {x.previous.covered?.length > 0 && "Reference items "+x.previous.covered.join(", ")+"."}</p>}
      {x.required && <div><b>Reference sheet</b><ol>{x.required.map((r:string) => <li key={r}>{r}</li>)}</ol></div>}
      <h3>Evidence</h3>
      {x.passages.map((p:any,i:number) => <details key={i} open={challenge}>
        <summary>{p.id} · {p.locator}</summary><p>{p.text}</p>
      </details>)}
      {x.references && <details open><summary>References and claim dependencies</summary>
        <pre>{JSON.stringify({references:x.references,claims:x.claims},null,2)}</pre>
      </details>}
      {adjudicate && <div className="stack"><h3>Initial assessments</h3>
        {Object.entries(b.labels).map(([actor,label]) => <details key={actor} open>
          <summary>{actor}</summary><pre>{JSON.stringify(label,null,2)}</pre>
        </details>)}
      </div>}
    </article>
    <form className="card stack" onSubmit={e => { e.preventDefault(); void submit(e.currentTarget); }}>
      <h3>{adjudicate ? "Resolve the disagreement" : "Your independent judgement"}</h3>
      {challenge ? <>
        <p>Does the proposed copy preserve each property in the original, accounting for valid corrections?</p>
        {checks.map(key => <label key={key}>Preserves {key}
          <select name={key} required defaultValue=""><option value="" disabled>Choose…</option><option value="yes">Yes</option><option value="no">No</option></select>
        </label>)}
      </> : <>
        <small>Count only adjudicated errors. A failed lookup alone cannot establish fabrication. Keep registry identity separate from connectivity.</small>
        {dimensions.map(([k,title,den,caption]) => k==="coverage" ?
          <fieldset key={k} className="stack">
            <legend>{title}</legend>
            <small>Check each item addressed correctly in this copy. Leave both unchecked if neither appears.</small>
            {x.required.map((value:string,i:number) => <label key={i}><input type="checkbox" name="covered" value={i+1}/> {i+1}. {value}</label>)}
          </fieldset> :
          <div key={k} className="bn-fields">
          <label>{title}<input name={k} type="number" required min="0"/></label>
          {den ? <label>{caption}<input name={den} type="number" required min="0"/></label> :
            <small>{caption} · {x.words} words</small>}
        </div>)}
        <label>Defect IDs, separated by commas<input name="defects" placeholder="e.g. claim2-metric, link3"/></label>
        <small>One stable ID per distinct defect. Reuse the same ID when a problem persists. Leave blank for a clean copy.</small>
        {x.previous && <><label>Verified corrections from the original<input name="verified" placeholder="Original IDs only"/></label>
          <small>Warnings and deleted evidence earn no credit. Include new harm in the defect IDs above.</small></>}
      </>}
      <label>Evidence and reasoning<textarea name="note" required maxLength={2000} placeholder="Record the source, locator and rationale."/></label>
      <label>Review time in seconds<input type="number" name="seconds" min="1" max="86400" placeholder="Automatic elapsed time"/></label>
      <button className="primary" disabled={busy}><Check/>{adjudicate ? "Record adjudication" : "Submit assessment"}</button>
      <small>Submitted judgements are permanent. Identical and failed repair copies reuse the original assessment.</small>
    </form>
  </div>;
}

function Rates({base,after,delta}: {base:any;after?:any;delta?:any}) {
  const rate = (v:any) => <>{display(v.numerator)} / {display(v.denominator)} · {display(v.rate)}</>;
  return <div className="bn-scroll"><table>
    <thead><tr><th>Measure</th><th>{after ? "Baseline" : "Count / denominator · rate"}</th>
      {after && <><th>Combined</th><th>Rate change</th></>}</tr></thead>
    <tbody>{dimensions.map(([k,title]) => <tr key={k}><td>{title}</td><td>{rate(base[k])}</td>
      {after && <><td>{rate(after[k])}</td><td>{display(delta[k])}</td></>}</tr>)}</tbody>
  </table></div>;
}

function Report({ state }: {state:State}) {
  const r=state.benchmark.report, c=r.challenge;
  const [tab,setTab]=useState("Matched pairs");
  const [error,show]=useState("");
  async function save() {
    try {
      const file = await download(state,"benchmark");
      const el = document.createElement("a");
      el.download = "evaluation-"+r.id+".json";
      el.href = URL.createObjectURL(new Blob([JSON.stringify(file,null,2)],{type:"application/json"}));
      el.click(); setTimeout(() => URL.revokeObjectURL(el.href),1000);
    } catch (e) { show((e as Error).message); }
  }
  return <>
    <Progress items={[[16-r.generation_failures+" / 16","Original drafts"],[r.evaluable_pairs+" / 8","Evaluable pairs"],
      [r.evaluable_individual+" / 24","Individual comparisons"],[r.reconciled,"Reconciliations"]]}/>
    <section className="card stack">
      <div className="spread"><h3>Adjudicated results</h3>
        <button onClick={save} disabled={state.private || state.benchmark.private}><Download/> Export comparison</button></div>
      {error && <p className="error">{error}</p>}
      {!r.complete_live && <p className="notice">This run cannot close the live release check.</p>}
      <p>Four held-out prompts, two repetitions each. Read changes within these pairs. Effects of different auditors can overlap.</p>
      <div className="tabs">{["Matched pairs","Auditors","Controlled cases","Originals"].map(name =>
        <button key={name} aria-selected={tab===name} onClick={() => setTab(name)}>{name}</button>)}</div>
      {tab === "Matched pairs" && <><small>Counts / denominators · rates. Change is combined minus baseline. Style rates are spans per 1,000 words.</small>
        {r.pairs.map((p:any,i:number) => <details key={p.baseline_id} open={i===0}>
          <summary>{p.case} · repetition {p.rep} · {p.evaluable ? "Matched" : "Failed generation"}{p.repair_failed && " · Failed repair"}</summary>
          <Rates base={p.baseline} after={p.combined} delta={p.change}/>
          <h3>Single prompt</h3><blockquote>{r.originals.find((o:any) => o.id === p.baseline_id)?.text || "Generation failed"}</blockquote>
          <h3>Combined proposal</h3><blockquote>{p.combined_text || "Generation failed"}</blockquote>
          {p.conflicts?.length > 0 && <details><summary>Competing changes left unapplied</summary><pre>{JSON.stringify(p.conflicts,null,2)}</pre></details>}
        </details>)}</>}
      {tab === "Originals" && r.originals.map((o:any) => <details key={o.id}>
        <summary>{o.case} · repetition {o.rep} · {o.arm}{o.failed && " · failed"}</summary>
        <small>{o.hash} · {display(o.elapsed_ms)} ms · USD {display(o.cost)}</small>
        <blockquote>{o.text || "Generation failed"}</blockquote>
        <Rates base={o.quality}/>
      </details>)}
      {tab === "Auditors" && <><div className="bn-scroll"><table>
        <thead><tr>{["Case","Auditor","Before","Fixes","Open","New","After","Net","Δ coverage","Time (ms)","USD"].map(s => <th key={s}>{s}</th>)}</tr></thead>
        <tbody>{r.individual.map((p:any) => <tr key={p.id}><td>{p.case}.{p.rep}</td><td><b>{p.arm}</b><small>{p.reason}</small></td>
          {["before","corrections","unresolved","new","after","net","coverage_change","elapsed_ms","cost"].map(k =>
            <td key={k} className={k==="net" && p[k]<0 ? "bn-harm" : ""}>{display(p[k])}</td>)}</tr>)}</tbody>
      </table></div>
        <h3>Trace each edit</h3>
        {r.individual.map((p:any) => <details key={p.id}>
          <summary>{p.case} · repetition {p.rep} · {p.arm} · {p.reason}</summary>
          <small>Original digest · {p.original_hash}</small>
          <pre>{p.diff?.join("\n") || "No text change"}</pre>
          <p>Verified IDs · {p.fixed_ids?.join(", ") || "None"} · New IDs · {p.new_ids?.join(", ") || "None"}</p>
          {p.lost_items?.length>0 && <p className="notice">Required items lost · {p.lost_items.join(", ")}. No correction credit awarded.</p>}
          <Rates base={p.quality}/>
        </details>)}
      </>}
      {tab === "Controlled cases" && <>
        <p>True positives {c.tp} · false positives {c.fp} · false negatives {c.fn}. Precision {display(c.precision)} · recall {display(c.recall)}.</p>
        <p>Complete assessments · {display(c.assessed)} / {display(c.planned)}. Observed false alarms · {c.clean_false_alarms} across {c.clean_controls} planned controls.</p>
        <p>Fully assessed clean controls · {display(c.assessed_clean)}. False alarm rate on those controls · {display(c.clean_alarm_rate)}.</p>
        {c.rows.map((p:any) => <details key={p.id}>
          <summary>{p.id} · {p.expected?.category || "Clean control"} · {p.tp} TP · {p.fp} FP · {p.fn} FN {!p.assessed && " · incomplete"}{p.failed && " · failed"}</summary>
          <pre>{JSON.stringify(p,null,2)}</pre>
        </details>)}
      </>}
    </section>
    <section className="card stack">
      <h3>Measurement costs</h3>
      <p>{r.completed_calls} completed live calls of {r.calls} attempts · {display(r.elapsed_ms)} ms cumulative latency · {display(r.tokens)} known tokens · USD {display(r.known_cost)} known spend.</p>
      <small>{r.unknown_tokens} calls lack token counts and {r.unknown_costs} lack costs. Assessment timers · {r.review_seconds} s. These may include idle time and automation. Confirm independent human review separately. Upstream work is recorded separately.</small>
    </section>
  </>;
}

export default function Benchmark({state,act,busy}: Props) {
  const b=state.benchmark, ready=Boolean(state.approvals.gateB);
  const live=state.mode==="live", review=state.role==="reviewer";
  const [approvedRevision,confirm]=useState("");
  const scope = [state.id,state.revision,state.mode,state.actor].join("/");
  const consent = approvedRevision===scope;
  const running = Boolean(state.running || state.active || state.decisions?.running);
  const retry = b?.status==="failed";
  return <div className="bn stack">
    <header className="spread">
      <div><div className="eyebrow">System evaluation · P1-06</div><h2>Matched benchmark</h2></div>
      <span className="badge">{(b?.origin || state.mode)==="live" ? "Live" : "Controlled preview"}</span>
    </header>
    <Assurance s={state}/>
    <aside className="rn-tile">
      <h3>From a broad idea to a testable hypothesis</h3>
      <p>Question a proposed comparison, inspect the missing controls and choose what would refute the prediction.</p>
      <a href="/m29.html" target="_blank" rel="noreferrer">Inspect the claim repair benchmark</a><hr/>
      <a href="/m28.html" target="_blank" rel="noreferrer">Explore the new-paper benchmark and hypothesis exercise</a><hr/>
      <h3>Scientific quality and format compliance</h3>
      <p>See how a duplicate citation identifier affects the frozen score. Compare the original content on the nine scientific criteria, including responses that failed validation.</p>
      <a href="/m27.html" target="_blank" rel="noreferrer">Inspect the two-topic GPT-4o mini comparison</a><hr/>
      <h3>From a question to a defensible synthesis</h3><p>Inspect the two-topic model comparison and test an inference against its sources.</p>
      <a href="/gate-c.html" target="_blank" rel="noreferrer">Explore Gate C</a> · <a href="/demo.html">Explore the synthesis walkthrough</a> · <a href="/m15.json" download>Download model evidence</a><hr/>
      <b>Two papers · Corrections withheld</b>
      <p>Compare one Astra prompt, Navigator with earlier sources and Navigator with numerical challenges. A single prompt with those same sources also flagged both errors.</p>
      <a href="/verification.html" target="_blank" rel="noreferrer">Explore the three-way comparison and download evidence</a>
    </aside>
    <details className="card stack">
      <summary>Separate example · Checks with corrections available</summary>
      <p>Recorded comparison on two published papers. Both arms found both corrected issues. The same model, prompt and evidence were used for the first pass. Three extra checks recorded reasoning, style and graph verdicts.</p>
      <a href="/verification-benchmark.html" target="_blank" rel="noreferrer">Inspect both responses and the numerical challenge</a>
    </details>
    {!b?.report && <Progress items={[[16,"Original slots"],[8,"Matched pairs"],[24,"Auditor comparisons"],[18,"Controlled cases"]]}/>}
    {(!b || b.status==="failed" || b.report) && <section className="card stack">
      <div className="row"><Scale/><h3>{b ? "Start a separate batch" : "Compare the workflow with a single prompt"}</h3></div>
      <p>Freeze the same passages, synthesis model and output limits. Generate twice for each of four held-out tasks. Preserve the originals and judge each auditor’s edit against the same workflow draft.</p>
      {b?.error && <p className="error">Interrupted · {b.error}. {b.progress} of {b.total} cases completed. Prior attempts stay in history.</p>}
      {!ready && <p className="notice">Approve the corpus and combined evidence at Gates A and B before freezing a batch.</p>}
      {running && <p className="notice">Wait for the active workflow or H2 run to finish.</p>}
      {live && !review && <p className="notice">Sam, the reviewer, can authorise a live batch.</p>}
      {live ? <label><input type="checkbox" disabled={!review || running || !ready || busy} checked={consent} onChange={e => confirm(e.target.checked ? scope : "")} /> I approve up to 94 live generation and review calls for revision {state.revision} within the configured budget.</label> :
        <small>Preview uses local examples with no model calls. It cannot satisfy a live check.</small>}
      <div className="row"><button className="primary" disabled={!ready || busy || running || (live && (!review || !consent))}
        onClick={() => {confirm(""); void act("benchmark",{op:retry?"retry":"start",...(b ? {parent:b.id} : {}),...(live ? {confirmed:consent} : {})});}}>
        <ChartColumn/>{retry ? "Retry failed batch" : live ? "Start live benchmark" : "Start preview"}</button></div>
    </section>}
    {b && <section className="card stack">
      <div className="spread"><strong>Batch {b.id.slice(0,10)}</strong><span className="badge">{b.status} · {b.progress} / {b.total}</span></div>
      {b.status==="running" && <progress max={b.total} value={b.progress}/>}
      <small>Manifest · {b.manifest_hash}</small>
      {b.phase==="waiting" && <p>Assessment saved. Waiting for the other reviewer or reconciliation.</p>}
      {b.phase==="ready" && <div className="row">Both reviews are complete.
        {review ? <button className="primary" disabled={busy} onClick={() => act("benchmark",{op:"report",benchmark:b.id})}>Generate report <ArrowRight/></button> :
          <small>Sam can generate the report.</small>}</div>}
    </section>}
    {b?.item && <Review key={b.id+b.item.id+b.phase+state.actor} state={state} act={act} busy={busy}/>}
    {b?.report && <Report state={state}/>}
  </div>;
}
