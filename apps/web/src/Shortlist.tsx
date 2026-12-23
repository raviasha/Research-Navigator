import {Planning} from "./Planning"
import {Assisted} from "./Assisted";
import { useState } from "react";
import { ArrowRight, Check, ChevronRight, Download, FlaskConical, History, SlidersHorizontal } from "lucide-react";
import type { Act, State } from "./api";
import "./decisions.css";

type Send = (op: string, data?: Record<string, unknown>) => Promise<State>;
type Props = { state: State; act: Act; busy: boolean };
const names: Record<string, string> = {
  novelty: "Novelty", significance: "Significance", unresolved: "Unresolved evidence",
  benchmark: "Benchmark suitability", feasibility: "Execution feasibility", contribution: "Contribution",
};
const grades: Record<string, string[]> = {
  novelty: ["Direct prior test", "Changed context", "No close test after review"],
  significance: ["No decision", "Decision identified", "Measured consequence"],
  unresolved: ["Settled in scope", "Size or transfer uncertain", "Competing explanations"],
  benchmark: ["No suitable data", "Needs conversion", "Directly documented"],
  feasibility: ["Over cap", "Little reserve", "Agreed reserve"],
  contribution: ["Cannot isolate effect", "Replication", "Controlled comparison"],
};
const format = (n: number) => n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 8 });
const signed = (n: number) => (n > 0 ? "+" : "") + format(n);
const date = (s: string) => new Date(s).toLocaleString();

function GradeForm({ row, criterion, send, done }: { row: any; criterion: string; send: Send; done: () => void }) {
  const term = row.terms[criterion];
  const locked = row.id === "H2" && !row.custom && criterion === "feasibility";
  const [rating, setRating] = useState(locked ? "0" : String(term.rating ?? ""));
  return <form className="rn-revise stack" onSubmit={async e => {
    e.preventDefault();
    const fields = new FormData(e.currentTarget);
    const ok = await send("grade", {
      candidate: row.id, criterion, rating: rating === "" ? null : Number(rating),
      factor: locked ? 1 : rating === "" ? 0 : Number(fields.get("factor")),
      evidence: fields.get("evidence"), reason: fields.get("reason"),
    });
    if (ok) done();
  }}>
    <strong>{row.id} · {names[criterion]}</strong>
    {locked ? <p>Only an admitted timing can earn H2 feasibility points. Record a verified hard failure here to place H2 on hold.</p> :
      <div className="rn-fields">
        <label>Rating<select value={rating} onChange={e => setRating(e.target.value)}>
          <option value="">Unknown</option>
          {grades[criterion].map((g, i) => <option key={i} value={i}>{i} · {g}</option>)}
        </select></label>
        <label>Evidence<select name="factor" disabled={!rating} defaultValue={term.factor || .5}>
          <option value={.5}>Indirect · 0.5</option><option value={1}>Direct · 1</option>
        </select></label>
      </div>}
    <label>Source locator or missing evidence<input name="evidence" defaultValue={locked ? "" : term.evidence} required maxLength={1000} /></label>
    <label>Why change this grade?<textarea required name="reason" maxLength={1000} /></label>
    <div className="row"><button className="primary">Save grade</button><button type="button" onClick={done}>Cancel</button></div>
  </form>;
}

function Candidate({ row, rubric, editable, send }: {row: any; rubric: any; editable: boolean; send: Send}) {
  const [edit, select] = useState("");
  return <article className="card stack rn-inspect">
    <div className="eyebrow">{row.id} · {row.population} · {row.outcome}</div>
    <h3>{row.hypothesis}</h3>
    <p><b>{row.anchor}</b> · {row.support} {row.contrary}</p>
    <div className="rn-table"><table>
      <thead><tr><th>Criterion</th><th>Weight</th><th>Rating</th><th>Factor</th><th>Points</th>{editable && <th />}</tr></thead>
      <tbody>{Object.keys(names).map(c => {
        const t = row.terms[c];
        return <tr key={c}>
          <td><details><summary>{names[c]}</summary>
            <p>{t.reason}</p><small>{t.evidence}</small>
          </details></td>
          <td>{rubric[c]}</td><td>{t.rating ?? "Unknown"}</td><td>{t.factor}</td>
          <td><b>{format(t.points)}</b></td>
          {editable && <td><button aria-label={"Edit " + names[c]} onClick={() => select(edit === c ? "" : c)}>Edit</button></td>}
        </tr>;
      })}</tbody>
    </table></div>
    {editable && edit && <GradeForm key={edit} criterion={edit} row={row} send={send} done={() => select("")} />}
    <small>Open a criterion for its source and rationale. Points equal weight × rating ÷ 2 × evidence factor.</small>
    {row.sensitivity.length > 0 && <details>
      <summary>Sensitive to a one-step change</summary>
      {row.sensitivity.map((s: any) => <p key={s.criterion+s.reverses}>{names[s.criterion]} at {s.rating} would give {format(s.score)} and reverse the order with {s.reverses}.</p>)}
    </details>}
    <p><b>Open question</b> · {row.question}</p><p><b>Assumption</b> · {row.assumption}</p>
    {row.held.length > 0 && <div className="error">On hold · {row.held.map((c: string) => names[c]).join(", ")}</div>}
    {row.pending.length > 0 && <small>Unresolved prerequisites · {row.pending.map((c: string) => names[c]).join(", ")}</small>}
  </article>;
}

function Rubric({ rubric, send, locked }: { rubric: any; send: Send; locked: boolean }) {
  return <details className="card">
    <summary><SlidersHorizontal size={15} /> Scoring policy</summary>
    <p>Direct evidence counts fully, indirect evidence counts half and missing evidence earns zero. Each comparison uses one saved policy. Weights must sum to 100.</p>
    <form className="stack" onSubmit={e => {
      e.preventDefault();
      const data = new FormData(e.currentTarget);
      void send("rubric", {rubric: Object.fromEntries(Object.keys(names).map(c => [c, Number(data.get(c))])), reason: data.get("reason")});
    }}>
      <div className="rn-fields">{Object.keys(names).map(c =>
        <label key={c}>{names[c]}<input name={c} type="number" min="0" max="100" step="0.000001"
           defaultValue={rubric[c]} disabled={locked} required /></label>)}</div>
      {!locked && <>
        <label>Reason for new weights<input name="reason" required maxLength={1000} /></label>
        <button>Save new policy</button>
      </>}
    </form>
  </details>;
}

function exportReceipt(receipt: any) {
  const link = document.createElement("a");
  link.download = "RN-H2-" + receipt.id + ".json";
  link.href = URL.createObjectURL(new Blob([JSON.stringify(receipt, null, 2)], { type: "application/json" }));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function Measurement({ attempt }: {attempt: any}) {
  const r = attempt.receipt, x = r?.result;
  if (!x) return <p className="error">{attempt.error} No score change. Check coverage and tool availability before a reasoned retry.</p>;
  return <div className="stack">
    <div className="rn-hits">
      <div>User only<strong>{x.A} / {x.n}</strong></div><ArrowRight size={18}/>
      <div>Mixed<strong>{x.B} / {x.n}</strong></div>
      <div>Change<strong>{x.delta > 0 ? "+" : ""}{x.delta} pp</strong></div>
    </div>
    <p>{x.better} improved · {x.worse} declined · {x.same} unchanged. Exploratory session Recall@5 on the same 20 questions. Direction earns no points.</p>
    <p><b>{format(x.low)}–{format(x.high)} ms</b> projected per paired pass. This is a planning range. The 27 reserved questions stayed sealed.</p>
    <details><summary>Five timings and paired ranks</summary>
      <p>{r.runtime} · {r.platform} {r.arch} · {x.tokenCount.toLocaleString()} words per arm</p>
      <p>Measured ms · {x.times.map(format).join(" / ")}</p>
      <p>Projected ms · {x.projected.map(format).join(" / ")}</p>
      <div className="rn-table"><table><thead><tr><th>Question</th><th>Words</th><th>User</th><th>Mix</th></tr></thead>
        <tbody>{x.cases.map((c: any) => <tr key={c.question}><td>{c.question}</td><td>{c.words}</td><td>{c.rankA}</td><td>{c.rankB}</td></tr>)}</tbody>
      </table></div>
      <small>Rank ≤ 5 counts as a hit. The receipt includes both top-five lists and the scoring reference.</small>
    </details>
    <button onClick={() => exportReceipt(r)}><Download size={15}/> Save receipt</button>
  </div>;
}

function Pilot({ data, send, locked }: {data: any; send: Send; locked: boolean}) {
  const [reason, note] = useState("");
  const [cap, choose] = useState(128);
  const [budget, change] = useState(10000);
  const a = data.attempts.find((item: any) => data.pending.includes(item.id));
  const proposal = data.proposal, details = proposal?.config;
  const duplicate = data.attempts.some((r: any) => r.config?.baseline === data.baseline &&
    r.config.cap === cap && r.config.budget_ms === budget && r.status !== "replay");
  const observed = data.attempts.filter((t: any) => t.receipt && !["replay", "quarantined"].includes(t.status));
  const reversed = observed.some((t: any) => t.receipt.result.delta > 0) && observed.some((t: any) => t.receipt.result.delta < 0);
  return <section className="card stack rn-pilot">
    <div className="row"><FlaskConical size={19}/><h3>H2 retrieval pilot</h3></div>
    <p>Test whether replacing some user words with replies changes retrieval. Only timing can affect feasibility.</p>
    <details>
      <summary>Protocol, coverage and exclusions</summary>
      <p>RN-BM25-1.0 · Node 24 · local CPU · no model calls. The supplied LongMemEval-S cleaned manifest reports 56 assistant questions among 500. It excludes one repeated ID and eight incomplete speaker histories.</p>
      <p>20 development questions · 979 sessions. Check both roles, valid references and equal word counts per session. Score the top five after ranking. The 27 reserved questions remain outside this sample.</p>
      <p>Use the first available user words up to the cap. Replace at most half with replies. Regex words approximate a storage budget. Model-token counts may differ.</p>
      <p>Alternate arms over five passes. Scale each elapsed time by 2,278 / 979. Exclude download, preparation and review. The whole worker stops at 10 seconds, independently of the scoring budget.</p>
      <p>At or below 80% of budget across the range earns an indirect 2. Entirely above 80% and within budget earns an indirect 1. Otherwise feasibility stays unknown pending review.</p>
    </details>
    {reversed && <p className="notice">Direction reverses across caps. Retain both outcomes and compare caps on fresh, paired cases before generalising.</p>}
    {data.running ? <p role="status">Measuring five paired passes…</p> : a ?
      <>
        <div className="eyebrow">{a.config.cap} words · budget {a.config.budget_ms} ms · pending review</div>
        <Measurement attempt={a}/>
        <div className="notice"><b>Proposed H2 score {format(a.proposal.score)} · rank {a.proposal.rank}</b>
          <p>{a.proposal.reason} Feasibility would contribute {format(a.proposal.points)} points in total.</p>
        </div>
        {!locked && <>
          <label>Admissibility rationale<textarea value={reason} onChange={e => note(e.target.value)} maxLength={1000} /></label>
          <div className="row">
            <button className="primary" disabled={!reason.trim()} onClick={() => send("admit",{attempt:a.id,reason})}>Admit timing</button>
            <button disabled={!reason.trim()} onClick={() => send("withhold",{attempt:a.id,reason})}>Withhold</button>
          </div>
          <small>Admitting timing creates a new recommendation requiring fresh audits. Withholding preserves earlier scores.</small>
        </>}
      </> : proposal ?
      <>
        <div className="notice"><strong>One local run · {details.cap} words</strong>
          <p>Five paired passes on 20 cases · 10 s safety stop. Allowance {details.budget_ms} ms, including a 20% reserve. No score changes until a second decision.</p>
        </div>
        {proposal.replication && <p>Replication · {proposal.replication}</p>}
        <details><summary>Frozen configuration</summary><pre>{JSON.stringify(proposal,null,2)}</pre></details>
        <div className="row">
          <button className="primary" disabled={locked} onClick={() => send("authorise",{proposal:proposal.id})}>Authorise one run</button>
          <button disabled={locked} onClick={() => send("cancel")}>Cancel</button>
        </div>
      </> : !data.bundle.reviewed ?
      <div className="notice">Review the shortlist before proposing a run.</div> :
      <>
        <form className="stack" onSubmit={e => {
          e.preventDefault();
          const fields = new FormData(e.currentTarget);
          void send("propose",{cap,budget_ms:budget,replication:fields.get("replication") || ""});
        }}>
          <div className="rn-fields">
            <label>Words per session<select value={cap} onChange={e => choose(+e.target.value)} disabled={locked}>
              <option value="128">128 · primary</option><option value="64">64</option><option value="256">256</option>
            </select></label>
            <label>Allowance (ms)<input type="number" min="1" max="60000" value={budget} onChange={e => change(+e.target.value)} disabled={locked} required /></label>
          </div>
          {duplicate && <label>Reason to repeat this run<input name="replication" maxLength={1000} disabled={locked} required /></label>}
          <button className="primary" disabled={locked}>Review proposal <ArrowRight size={16}/></button>
        </form>
        {!locked && !data.resolution && <details>
          <summary>Decline the pilot</summary>
          <label>Reason and alternative<input value={reason} maxLength={1000} onChange={e => note(e.target.value)} /></label>
          <button disabled={!reason.trim()} onClick={() => send("decline",{reason})}>Save decision</button>
        </details>}
      </>}
    {data.resolution && <small>Last decision · {data.resolution.action} · {data.resolution.reason}</small>}
  </section>;
}

function SourceLink({ draft, row, send, editable }: { draft: any; row: any; send: Send; editable: boolean }) {
  const [custom, choose] = useState(Boolean(row.custom));
  const [claim, select] = useState(draft?.claims?.[0]?.id || "");
  const current = draft?.claims?.find((c:any) => c.id === claim);
  const linked = row.binding?.claim;
  return <details className="card" open={!linked && !!draft?.claims?.length}>
    <summary>{row.id} · {linked ? "Reviewed source" : "Link a source for Gate C"}</summary>
    {linked && <><blockquote>{linked.text}</blockquote>
      <p>{linked.source_id} · {linked.locator} · {linked.passage_id}</p>
      <p>{row.binding.actor} · {row.binding.reason}</p></>}
    {!draft?.claims?.length && <p>Complete synthesis with supported claims to link this priority to the project.</p>}
    {editable && draft?.claims?.length > 0 && <form className="stack" onSubmit={e => {
      e.preventDefault();
      const fields: any = Object.fromEntries(new FormData(e.currentTarget));
      if (custom) fields.index = Number(fields.index);
      void send(custom ? "bind" : "link", {...fields, candidate: row.id});
    }}>
      {!row.custom && draft.hypotheses?.length > 0 && <label>
        <input type="checkbox" checked={custom} onChange={e => choose(e.target.checked)}/> Replace the example with a draft hypothesis
      </label>}
      {custom && <>
        <p className="notice">Changing the hypothesis resets all six grades to unknown. {row.id === "H2" && "This also disables the fixed H2 pilot."}</p>
        <label>Draft hypothesis<select name="index" required>
          {draft.hypotheses.map((h:string,i:number) => <option key={i} value={i}>{h}</option>)}
        </select></label>
        <div className="rn-fields">{Object.entries({title:"Short title",population:"Condition",outcome:"Outcome",contrary:"Contrary evidence or limits",
          question:"Unresolved question",assumption:"Limiting assumption",next:"Next check",yes:"If favourable",no:"If unfavourable"}).map(([k,v]) =>
          <label key={k}>{v}<input name={k} defaultValue={row.custom ? row[k] : ""} required maxLength={1000}/></label>)}</div>
      </>}
      <label>Synthesis claim<select name="claim" value={claim} onChange={e => select(e.target.value)}>
        {draft.claims.map((c:any) => <option key={c.id} value={c.id}>{c.id} · {c.locator}</option>)}
      </select></label>
      <blockquote>{current?.text}</blockquote>
      <small>{current?.quote} · {current?.passage_id}</small>
      <label>How does this source support the comparison?<input name="reason" required maxLength={1000}/></label>
      <button>{custom ? "Replace hypothesis" : "Confirm source link"}</button>
    </form>}
  </details>;
}

function RunHistory({ data, send, locked }: {data: any; send: Send; locked: boolean}) {
  const [error, setError] = useState("");
  return <section className="card stack">
    <h3><History size={16}/> Decision history</h3>
    {data.attempts.length === 0 && <p className="muted">No pilot attempts yet.</p>}
    {[...data.attempts].reverse().map((r:any) => {
      const verdict = data.decisions.find((v:any) => v.attempt === r.id);
      const status = verdict?.action === "admit" ? "admitted" : verdict?.action === "withhold" ? "withheld" : r.status;
      return <details key={r.id}>
        <summary>{r.config.cap} words · {status} · {r.id.slice(0,8)}</summary>
        <p>{date(r.at)} · {r.actor} · {r.config.budget_ms} ms allowance</p>
        {r.replication && <p>Replication · {r.replication}</p>}
        {verdict && <p>{verdict.actor} · {verdict.reason}</p>}
        {r.status === "replay" && <div className="notice">Imported for inspection only. Cannot be scored.</div>}
        {r.status === "quarantined" && <div className="error">{r.error}</div>}
        <Measurement attempt={r}/>
      </details>;
    })}
    <details><summary>Earlier rankings · {data.history.length}</summary>
      {[...data.history].reverse().map((b:any) => <details key={b.id}>
        <summary>{date(b.at)} · {b.actor}</summary>
        <p>{b.reason}</p>{b.ranking.map((c:any) => <p key={c.id}>{c.rank} · {c.id} · {format(c.score)}</p>)}
        <pre>{JSON.stringify(b,null,2)}</pre>
      </details>)}
    </details>
    {!locked && <label>Import receipt for replay
      <input type="file" accept=".json" onChange={async e => {
        const input = e.target, file = input.files?.[0];
        if (!file) return;
        input.value = ""; setError("");
        if (file.size > 100_000) return setError("Select a single pilot receipt under 100 KB.");
        try { await send("import",{receipt:JSON.parse(await file.text())}); }
        catch { setError("Select a valid JSON receipt."); }
      }}/>
    </label>}
    {error && <p role="alert" className="error">{error}</p>}
  </section>;
}

export default function Shortlist({state, act, busy}: Props) {
  const data = state.decisions, b = data.bundle;
  const [selected, pick] = useState("");
  const reviewer = state.role === "reviewer";
  const locked = busy || !reviewer || state.running;
  const editable = !locked && !data.running && !data.pending.length && !data.proposal;
  const send: Send = (op, props = {}) => act("decisions",{op,...props});
  const row = b.ranking.find((r:any) => r.id === selected) || b.ranking[0];
  const draft = state.results[state.nodes.find((n:any) => n.kind === "synthesis")?.id];
  const links = b.ranking.filter((r:any) => r.binding?.claim).length;
  const h2 = b.ranking.find((r:any) => r.id === "H2");
  return <div className="rn-shortlist stack">
    <header className="spread">
      <div><div className="eyebrow">Research opportunities</div><h2>Hypothesis shortlist</h2></div>
      <div className="row"><span className="badge">{links}/3 project sources linked</span><span className="badge">{b.reviewed ? "Grades reviewed" : "Awaiting review"}</span></div>
    </header>
    <p className="muted">{links < 3 && "Unlinked rows are provisional. The worked example is limited to Wu and Hu. "}Scores rank investigation priorities. {reviewer ? "Review grades and link sources before sign-off." : "Sam can review grades and authorise the pilot."}</p>
    {state.planning?.length>0&&<Planning state={state} busy={busy} act={act}/>}
    <Assisted stage="gateC" state={state} act={act} busy={busy}/>
    <div className="rn-layout">
      <section className="stack">
        <div className="card stack">
          <div className="spread"><h3>Research Opportunity Score</h3><small>Out of 100</small></div>
          {b.ranking.map((c:any) => <button key={c.id} className="rn-rank" aria-pressed={c.id === row.id} onClick={() => pick(c.id)}>
            <span className="rn-index">{c.rank}</span>
            <span><span>{c.id} · {c.title}</span><small>{c.status} · {c.binding?.claim ? "Source linked" : c.custom ? "Review source" : "Example"}
              {b.ranking.filter((r:any) => r.rank===c.rank).length > 1 && " · Tied"}</small></span>
            <span className="rn-track" aria-hidden="true"><span style={{width:c.score+"%"}}/></span>
            <span className="rn-score">{format(c.score)}<small>{c.delta ? signed(c.delta) : c.previous_rank ? "No change" : "Baseline"}</small></span>
            <ChevronRight size={16}/>
          </button>)}
        </div>
        <Candidate key={b.id+row.id} row={row} rubric={b.rubric} editable={editable} send={send}/>
        <SourceLink key={row.id+b.id+(draft?.claims?.length || 0)} draft={draft} row={row} send={send} editable={editable}/>
        <Rubric key={b.id} rubric={b.rubric} send={send} locked={!editable}/>
        <article className="card stack">
          <h3>Conditional roadmap</h3>
          <p className="muted">Ordered by potential to change the lead and estimated cost. Ranges vary one criterion at a time.</p>
          {b.roadmap.map((r:any) => <div className="group" key={r.id}>
            <strong>{r.id} · {r.check}</strong>
            <small>{names[r.criterion]} · {format(r.low)}–{format(r.high)} · {format(r.gap)} behind · {r.impact}</small>
            <span>{r.readiness} · {r.cost}</span>
            <div><b>If feasible</b> · {r.yes}</div><div><b>Otherwise</b> · {r.no}</div>
          </div>)}
        </article>
      </section>
      <aside className="stack">
        {!b.reviewed && <section className="card stack">
          <h3>Review the shortlist</h3>
          <p>Inspect the evidence behind all six grades for each hypothesis. A later change requires new checks.</p>
          {reviewer && <form key={b.id} className="stack" onSubmit={e => {
            e.preventDefault(); void send("review",{reason:new FormData(e.currentTarget).get("reason")});
          }}>
            <label>Review rationale<textarea required name="reason" maxLength={1000}/></label>
            <button className="primary" disabled={!editable}><Check size={16}/> Approve grades</button>
          </form>}
        </section>}
        {(h2.custom || state.discovery_origin) ? <div className="card stack"><h3>Pilot unavailable</h3>
          <p>The fixed BM25 pilot only tests the original H2 comparison. Use Discovery for a local sample check. Document any remaining uncertainty.</p>
          {editable && b.reviewed && <form className="stack" onSubmit={e => {
            e.preventDefault(); void send("decline",{reason:new FormData(e.currentTarget).get("reason")});
          }}><label>Alternative<input required name="reason" maxLength={1000}/></label><button>Record decision</button></form>}
        </div> :
          <Pilot key={data.pending[0] || data.proposal?.id || b.id} data={data} send={send} locked={locked}/>}
        {!!state.rehearsals?.length && <section className="card stack">
          <div className="spread"><h3>H2 device measurements</h3><span className="badge">Replay</span></div>
          <p className="muted">Session Recall@5 on 20 development questions. Each row compares user-only to mixed indexing at equal word counts.</p>
          {state.rehearsals.map((r:any) => <details key={r.id}>
            <summary className="spread"><strong>{r.cap} words</strong>
              <span>{r.A}/{r.n} → {r.B}/{r.n}</span>
              <strong>{r.delta > 0 ? "+" : ""}{r.delta} pp</strong>
            </summary>
            <p>{r.passes} paired passes · {r.low.toFixed(2)}–{r.high.toFixed(2)} ms projected per pass</p>
            <small>{r.at} · {r.id}</small>
          </details>)}
          <small>Separate demonstration runs. Timing has no score credit. A project measurement needs its own authorisation and evidence review.</small>
        </section>}
        <RunHistory data={data} send={send} locked={!editable}/>
      </aside>
    </div>
  </div>;
}
