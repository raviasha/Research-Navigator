import guided from "./m46.json"
import individual from "./m45.json"
import newest from "./m44.json"
import ProposalReview from "./ProposalReview"
import latest from "./m43.json"
import {useState} from "react"
import current from "./m41.json"
import saved from "./m40.json"

type Scores=Record<"A"|"N",number>
type Result={
 means:Scores
 paired:{difference:number,low:number,high:number,wins:number,ties:number,losses:number}
 votes:Record<string,number>
 dimensions:Record<"A"|"N",Record<string,number>>
 topics:{question:string,decisions?:string[],clarifications?:number,withheld?:boolean,versions?:number,blocked?:number,skipped?:number,scores:Scores,preference:string,changed:string[],rounds?:{versions:number,open:number,changed:boolean}[],flagged?:number,attempts?:number,pending:number,status:string,follow:boolean,anchors:number}[]
 costs:Record<string,number>
 calls:number
 usd:number
}
const labels:Record<string,string>={A:"Single prompt",N:"Navigator",tie:"Tied",split:"Order disagreement",neither:"Neither",identical:"Identical text",invalid:"Incomplete"}
export default function FundingBenchmark({result:provided}:{result?:Result|null}){
 const [run,setRun]=useState("M46")
 const result:Result|null=provided===undefined?(run==="M46"?guided.result:run==="M45"?individual.result:run==="M44"?newest.result:run==="M43"?latest.result:run==="M41"?current.result:saved.result):provided
 const p=result?.paired
 return <section className="stack">
  <label>Comparison run <select value={run} onChange={e=>setRun(e.target.value)}>
    <option value="M46">M46 · Guided decisions</option><option value="M45">M45 · Individual scoring</option><option value="M44">M44 · Claim review</option><option value="M43">M43 · Competing hypotheses</option><option value="M41">M41 · Targeted repairs</option><option value="M40">M40 · Original review</option>
  </select></label>
  <div className="eyebrow">{run} · Same writer · Ten matched topics</div>
  <h3>Would the reviewer fund the revised proposal?</h3>
  <p>GPT-4o mini writes the single response and revises it after Astra’s questions. Fresh Astra calls score anonymized proposals and compare them in both orders.</p>
  {run==="M46"&&<p>Mini identifies the comparator, direction, outcome and refutation in each proposal. It selects missing quotations from the supplied sources and must locate evidence for full marks. Astra scores the final text separately. Use the local packet below to compare alternatives.</p>}
  {(run==="M45"||run==="M46")&&<p>Mini grades each eligible draft separately twice. A replacement must gain on at least one dimension without losing on another. Ties and tradeoffs go to the researcher. Astra grades the frozen outputs separately.</p>}
  {run==="M44"&&<p>A grounded contradiction blocks a draft. Missing support prompts a request for evidence. A prediction may remain open for testing.</p>}
  {!result||!p?<strong>Awaiting live results</strong>:<>
   {(run==="M43"||run==="M44"||run==="M45"||run==="M46")&&result.topics.every(t=>t.withheld)&&<article role="status">
    <strong>All recommendations withheld · improvement could not be measured</strong>
    <p>No proposed revision passed all checks. Both columns show the starting drafts. The ten ties describe identical text, and no funding votes were cast.</p>
   </article>}
   <article><strong>Single prompt {result.means.A} · Navigator {result.means.N} / 100</strong>
    <p>Navigator minus single prompt · {p.difference} points · 95% paired interval [{p.low}, {p.high}]. {p.wins} wins, {p.ties} ties, {p.losses} losses.</p>
   </article>
   {(run==="M43"||run==="M44"||run==="M45"||run==="M46")&&<article>
    <strong>{result.topics.filter(t=>t.changed.includes("hypothesis")).length}/10 hypotheses revised</strong>
    <p>{result.topics.filter(t=>t.withheld).length} withheld. When no option qualifies, the baseline remains in the score denominator for transparency. {run!=="M45"&&run!=="M46"&&"Mini compares options in both orders only when two or more qualify."} A withheld pair with identical text shares one set of grades and cannot demonstrate improvement.</p>
   </article>}
   {run==="M41"&&<article>
     <strong>{result.topics.filter(t=>t.changed.includes("hypothesis")).length}/10 hypotheses revised</strong>
     <p>{result.topics.filter(t=>t.changed.length).length} proposals changed. {result.topics.reduce((n,t)=>n+t.pending,0)} questions remain open. Each disputed field gets at most one repair per round. A change alone does not establish improvement.</p>
   </article>}
   <div className="bn-scroll"><table><caption>Advisory funding decisions · 10 pairs</caption><thead><tr>{Object.keys(result.votes).map(k=><th key={k}>{labels[k]}</th>)}</tr></thead>
   <tbody><tr>{Object.entries(result.votes).map(([k,n])=><td key={k}>{n}</td>)}</tr></tbody></table></div>
   <details><summary>Frozen rubric and costs</summary>
    {Object.keys(result.dimensions.A).map(k=><p key={k}>{k.replace("_"," ")} · Single {result.dimensions.A[k]} · Navigator {result.dimensions.N[k]}</p>)}
    <p>Estimated USD · shared draft {result.costs.shared.toFixed(5)} · additional mini work {result.costs.workflow.toFixed(5)} · simulated researcher {result.costs.researcher.toFixed(5)} · independent scoring and comparisons {result.costs.evaluation.toFixed(5)}</p>
    <small>{result.calls} successful calls · USD {result.usd.toFixed(5)}. Each draft is billed once.</small>
   </details>
   {result.topics.map(t=><details key={t.question}><summary>{t.question} · {labels[t.preference]}</summary>
    <p>Single {t.scores.A} · Navigator {t.scores.N}. Changed fields · {t.changed.join(", ")||"None"}.</p>
    <p>Matched excerpts · {t.anchors}/3. Follow-up · {t.follow?"Yes":"No"}. Open items · {t.pending}. Closing opinion · {t.status}. {t.attempts&&<>Versions checked · {t.attempts}.</>}</p>
    {(run==="M43"||run==="M44"||run==="M45"||run==="M46")&&<p>{t.versions} versions across rounds · {t.blocked} blocked · {t.skipped} repeats skipped · {t.withheld?"Withheld":"Provisional"}</p>}
    {t.decisions&&<p>Round decisions · {t.decisions.join(" → ")}</p>}
    {t.clarifications!==undefined&&<p>{t.clarifications} clarification requests across all versions. These are separate from researcher questions.</p>}
    {t.rounds?.map((round,i)=><p key={i}>Round {i+1} · {round.versions} versions checked · {round.changed?"Revision":"Original retained"} · {round.open} pending before combined review.</p>)}
    {t.flagged!==undefined&&<small>{t.flagged} possible losses flagged across round versions. Repeated warnings can refer to the same detail.</small>}
   </details>)}
  </>}
  {(run==="M43"||run==="M44"||run==="M45"||run==="M46")&&<ProposalReview key={run}/>}
  <details><summary>How the comparison works</summary>
   <p>Both proposals use the same two abstracts and three extracts per topic. Mini checks each extract, answers five questions and handles corrections. Remaining concerns trigger one follow-up.</p>
   <p>Each distinct valid proposal receives two grades. The funding comparison is separate. A stable choice must survive reversing the order. Identical proposals share scores. An order disagreement counts as a split.</p>
   <p>Astra plays both researcher and evaluator in separate contexts. Shared model preferences can influence the outcome. Human sign-off stays separate.</p>
  </details>
 </section>
}
