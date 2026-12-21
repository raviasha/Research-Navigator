import audit from "./m42.json"

const points=(v:number)=>Number(v.toFixed(3))
export default function RevisionAudit(){
 const p=audit.paired
 return <section className="stack">
  <div className="eyebrow">M42 · Blind revision audit</div>
  <h3>Did we discard useful revisions?</h3>
  <p>Astra rated 30 distinct drafts twice. Each call saw one anonymous proposal, its question and the same five evidence passages.</p>
  <article>
   <strong>Original {points(audit.means.original)} · Rejected {points(audit.means.rejected)} · Retained {points(audit.means.retained)} / 100</strong>
   <p>Rejected drafts averaged {points(Math.abs(p.difference))} points {p.difference<0?"below":"above"} retained drafts. The paired 95% bootstrap interval for the difference is [{points(p.low)}, {points(p.high)}].</p>
   <p>Rejected drafts scored higher on {audit.higher} topics, lower on {audit.lower} and tied on {audit.ties}.</p>
  </article>
  <div className="bn-scroll"><table><caption>Mean scores by topic · expand a question for both ratings</caption>
  <thead><tr><th>Research question</th><th>Original</th><th>Rejected mean</th><th>Retained</th><th>Difference</th></tr></thead>
  <tbody>{audit.topics.map(t=><tr key={t.question}>
   <td><details><summary>{t.question}</summary>
    {t.ratings.map(([a,b],i)=><p key={i}>{i===0?"Original":i===t.ratings.length-1?"Retained":"Rejected "+i} · {a} and {b}</p>)}
    <small>{t.repeat} identical retries excluded from scoring.</small>
   </details></td><td>{t.original}</td><td>{t.rejected}</td><td>{t.retained}</td><td>{points(t.rejected-t.retained)}</td>
  </tr>)}</tbody></table></div>
  <details><summary>Scoring and limitations</summary>
   <p>The frozen rubric covers bounded novelty, significance, testability, support, feasibility and uncertainty. We average distinct rejected drafts within each topic, then weight the ten topics equally. Identical versions share both ratings.</p>
   <p>Nine retained drafts matched their originals. These fresh ratings can differ from M41. Astra also simulated the researcher in M41. Repeated model grades cannot replace independent human review. No research approval or replacement follows from these scores.</p>
   <small>{audit.calls} calls · estimated USD {audit.usd.toFixed(4)}</small>
  </details>
 </section>
}
