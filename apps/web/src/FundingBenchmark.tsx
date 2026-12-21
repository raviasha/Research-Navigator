import saved from "./m40.json"

type Scores=Record<"A"|"N",number>
type Result={
 means:Scores
 paired:{difference:number,low:number,high:number,wins:number,ties:number,losses:number}
 votes:Record<string,number>
 dimensions:Record<"A"|"N",Record<string,number>>
 topics:{question:string,scores:Scores,preference:string,changed:string[],pending:number,status:string,follow:boolean,anchors:number}[]
 costs:Record<string,number>
 calls:number
 usd:number
}
const labels:Record<string,string>={A:"Single prompt",N:"Navigator",tie:"Tied",split:"Order disagreement",neither:"Neither",identical:"Identical text",invalid:"Incomplete"}
export default function FundingBenchmark({result=saved.result}:{result?:Result|null}){
 const p=result?.paired
 return <section className="stack">
  <div className="eyebrow">M40 · Same writer · Ten matched topics</div>
  <h3>Would the reviewer fund the revised proposal?</h3>
  <p>GPT-4o mini writes the single response and revises it after Astra’s questions. Fresh Astra calls score anonymized proposals and compare them in both orders.</p>
  {!result||!p?<strong>Awaiting live results</strong>:<>
   <article><strong>Single prompt {result.means.A} · Navigator {result.means.N} / 100</strong>
    <p>Navigator minus single prompt · {p.difference} points · 95% paired interval [{p.low}, {p.high}]. {p.wins} wins, {p.ties} ties, {p.losses} losses.</p>
   </article>
   <div className="bn-scroll"><table><caption>Advisory funding decisions · 10 pairs</caption><thead><tr>{Object.keys(result.votes).map(k=><th key={k}>{labels[k]}</th>)}</tr></thead>
   <tbody><tr>{Object.entries(result.votes).map(([k,n])=><td key={k}>{n}</td>)}</tr></tbody></table></div>
   <details><summary>Frozen rubric and costs</summary>
    {Object.keys(result.dimensions.A).map(k=><p key={k}>{k.replace("_"," ")} · Single {result.dimensions.A[k]} · Navigator {result.dimensions.N[k]}</p>)}
    <p>Estimated USD · shared draft {result.costs.shared.toFixed(5)} · additional mini work {result.costs.workflow.toFixed(5)} · simulated researcher {result.costs.researcher.toFixed(5)} · independent scoring and comparisons {result.costs.evaluation.toFixed(5)}</p>
    <small>{result.calls} successful calls · USD {result.usd.toFixed(5)}. Each draft is billed once.</small>
   </details>
   {result.topics.map(t=><details key={t.question}><summary>{t.question} · {labels[t.preference]}</summary>
    <p>Single {t.scores.A} · Navigator {t.scores.N}. Changed fields · {t.changed.join(", ")||"None"}.</p>
    <p>Matched excerpts · {t.anchors}/3. Follow-up · {t.follow?"Yes":"No"}. Open items · {t.pending}. Closing opinion · {t.status}.</p>
   </details>)}
  </>}
  <details><summary>How the comparison works</summary>
   <p>Both proposals use the same two abstracts and three extracts per topic. Mini checks each extract, answers five questions and handles corrections. Remaining concerns trigger one follow-up.</p>
   <p>Each distinct valid proposal receives two grades. The funding comparison is separate. A stable choice must survive reversing the order. Identical proposals share scores. An order disagreement counts as a split.</p>
   <p>Astra plays both researcher and evaluator in separate contexts. Shared model preferences can influence the outcome. Human sign-off stays separate.</p>
  </details>
 </section>
}
