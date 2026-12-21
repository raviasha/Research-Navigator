import d from "./m35.json"
const names:Record<string,string>={"RA-023":"Rival explanation","RA-024":"Confounding and control","RA-025":"Minimal discriminating experiment"}
const delta=(n:number)=>n>0?"+"+n:String(n)

export default function UncertaintyBenchmark(){
 const m=d.paired.CA
 return <section className="stack">
  <div className="eyebrow">M35 · Same ten questions · Provisional model ratings</div>
  <h3>Did challenging the explanation improve the hypothesis?</h3>
  <p>M35 scored <b>{d.scores.C}/100</b> against <b>{d.scores.A}/100</b> for the single prompt. It led on {m.wins} topics, tied on {m.ties} and trailed on {m.losses}.</p>
  <p>The mean difference was {delta(m.difference)} points. The descriptive 95% interval spans {delta(m.low)} to {delta(m.high)}. Adding the uncertainty review to the M34 workflow changed the overall grade by {delta(d.paired.CB.difference)} points.</p>
  <div className="bn-scroll"><table><caption>Frozen rubric · scores out of 100</caption><thead><tr><th>Criterion</th><th>Weight</th><th>A · One prompt</th><th>B · M34 rerun</th><th>C · M35</th></tr></thead>
  <tbody>{(Object.keys(d.weights) as (keyof typeof d.weights)[]).map(k=><tr key={k}><td>{k.replace("_"," ")}</td><td>{d.weights[k]}%</td><td>{d.dimensions.A[k]}</td><td>{d.dimensions.B[k]}</td><td>{d.dimensions.C[k]}</td></tr>)}
  <tr><th>Overall</th><td>100%</td><td>{d.scores.A}</td><td>{d.scores.B}</td><td>{d.scores.C}</td></tr></tbody></table></div>
  <article><b>Where the review lost information</b>
   <p>On causal discovery, the critic warned that hidden variables could make a relationship look stronger or weaker. The final proposal kept a general caveat about whether the method would work. Check whether the proposed control addresses that specific risk.</p>
   <p>Topic 8 still has an unmatched quotation. Its high grade cannot resolve the source check.</p>
  </article>
  <details><summary>Withhold one review note</summary>
   <p>Each difference compares the full review with the same draft revised without that note. Positive values favor including the note. The remaining notes may still mention a related idea.</p>
   {Object.entries(d.effects).map(([id,x])=><article key={id}><b>{id} · {names[id]}</b><p>{delta(x.difference)} points · {x.wins} wins · {x.ties} ties · {x.losses} losses</p></article>)}
  </details>
  <details><summary>Inspect all ten topic scores and remaining flags</summary>
  {d.topics.map(t=><article key={t.question}><b>{t.question}</b><p>A {t.scores.A} · B {t.scores.B} · C {t.scores.C}</p><p>Remaining draft checks · {t.final.join(", ")||"No flag"}</p>{t.urls.map(u=><small key={u}>{u}<br/></small>)}</article>)}
  </details>
  <small>GPT-4o mini wrote and graded the answers. Each distinct proposal received two ratings with its workflow identity hidden. This repeats the M34 abstract pairs. Human assessment remains open. The proposed experiments have not run.</small>
  <small>{d.calls} calls including {d.grades} ratings · USD {d.cost.toFixed(6)} · The benchmark tests a staged review without production sign-off.</small>
 </section>
}
