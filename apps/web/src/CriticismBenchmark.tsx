import d from "./m36.json"

export default function CriticismBenchmark(){
 const m=d.paired.CA
 const pending=d.topics.reduce((n,t)=>n+t.pending.length,0)
 const total=d.topics.reduce((n,t)=>n+t.issues.length,0)
 return <section className="stack">
  <div className="eyebrow">M36 · Fresh ICML topics · Provisional model grades</div>
  <h3>The single prompt scored higher</h3>
  <p>One prompt scored <b>{d.scores.A}/100</b>. Navigator scored <b>{d.scores.C}/100</b> after correcting the verifier. It won {m.wins} comparisons, tied {m.ties} and lost {m.losses}. The mean difference was {m.difference} points, with a descriptive 95% interval from {m.low} to {m.high}.</p>
  <article><strong>{pending} of {total} criticisms remain open</strong><p>These are grades for proposals. The reviewers still need to check the original evidence. No topic received research sign-off.</p></article>
  <div className="bn-scroll"><table><caption>Frozen rubric · two ratings per distinct answer</caption>
   <thead><tr><th>Dimension</th><th>Weight</th><th>A · Single</th><th>B · M35</th><th>C · M36 corrected</th></tr></thead>
   <tbody>{(Object.keys(d.weights) as (keyof typeof d.weights)[]).map(k=><tr key={k}><td>{k.replace("_"," ")}</td><td>{d.weights[k]}%</td><td>{d.dimensions.A[k]}</td><td>{d.dimensions.B[k]}</td><td>{d.dimensions.C[k]}</td></tr>)}
   <tr><th>Overall</th><td>100%</td><td>{d.scores.A}</td><td>{d.scores.B}</td><td>{d.scores.C}</td></tr></tbody></table></div>
  <details><summary>Original run and verifier correction</summary>
   <p>The original M36 run scored {d.first.scores.C}. The model reported lost qualifications even in identical fields. The server now records these false alarms separately. The corrected replay kept the original prompts and receipts and added two new grades for each of four changed proposals.</p>
   <p>Only the rare-category topic changed score. The falsifier changed while the research gap stayed identical, yet its novelty grade fell. Treat the result as sensitive to model judgement.</p>
   <small>{d.first.calls} original calls · {d.calls-d.first.calls} additional grades · USD {d.cost.toFixed(6)} total</small>
  </details>
  <h4>Inspect decisions by topic</h4>
  {d.topics.map((t,i)=><details key={t.question}><summary>{i+1}. {t.question}<small>Single {t.scores.A} · M35 {t.scores.B} · M36 {t.scores.C} · {t.pending.length} open</small></summary>
    <p>{t.selection==="merge"?"Retained selected edits to "+t.changed.join(", "):"Kept the prior proposal after rechecking."}</p>
    <p>Open checks · {t.pending.join(", ")}</p>
    {t.urls.map(u=><p key={u}>{u}</p>)}
  </details>)}
  <small>GPT-4o mini generated, checked and rated answers in separate calls. The grader could not see the workflow identity. Independent human review remains open. These results cover abstract pairs and ten questions.</small>
 </section>
}
