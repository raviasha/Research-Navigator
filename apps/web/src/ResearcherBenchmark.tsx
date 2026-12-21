import saved from "./m37.json"

const labels={A:"Mini · single prompt",B:"Mini · mini reviewer",C:"Mini · Astra reviewer",D:"Astra · single prompt"}
type Arm=keyof typeof labels
const arms=Object.keys(labels) as Arm[]
type Result={
 means:Record<Arm,number>
 pairs:Record<string,{difference:number,low:number,high:number,wins:number,ties:number,losses:number}>
 dimensions:Record<Arm,Record<string,number>>
 topics:{question:string,scores:Record<Arm,number>,reviews:{label:string,status:string,anchors:number,changed:string[]}[]}[]
 roles:{arm:string,model:string,task:string,count:number}[]
 calls:number
 usd:number
}
export default function ResearcherBenchmark({result=saved.result}:{result?:Result|null}){
 const pair=result?.pairs.CB
 return <section className="stack">
  <div className="eyebrow">M37 · Research simulation · 10 ICML topics</div>
  <h3>Does a different reviewer improve the hypothesis?</h3>
  <p>B and C start with the same GPT-4o mini draft. Mini answers five questions and revises the proposal. Only C uses Astra 6.3 to question the writer.</p>
  {pair?<article><strong>{pair.difference.toFixed(2)} points · Astra review minus mini review</strong>
    <p>{pair.wins} wins · {pair.ties} ties · {pair.losses} losses. Paired 95% bootstrap interval [{pair.low}, {pair.high}]. These provisional model grades cover ten reused topics.</p></article>:<strong>Awaiting live results</strong>}
  <div className="bn-scroll"><table><caption>Frozen rubric · points out of 100</caption>
   <thead><tr><th>Measure</th>{arms.map(k=><th key={k}>{k} · {labels[k]}</th>)}</tr></thead>
   <tbody>{result&&Object.keys(result.dimensions.A).map(key=><tr key={key}><td>{key.replace("_"," ")}</td>{arms.map(k=><td key={k}>{result.dimensions[k][key]}</td>)}</tr>)}
   <tr><th>Overall</th>{arms.map(k=><td key={k}>{result?.means[k]??"—"}</td>)}</tr></tbody>
  </table></div>
  {result&&result.topics.length>0&&<article><strong>Did the writer revise the draft?</strong>
   {[0,1].map(i=><p key={i}>{result.topics[0].reviews[i].label} · {result.topics.filter(t=>t.reviews[i].changed.length===0).length}/10 unchanged · {result.topics.filter(t=>t.reviews[i].status!=="resolved").length}/10 with outstanding concerns</p>)}
   <small>Identical proposals within a topic share the same two grades. A change in wording alone does not establish improvement.</small>
  </article>}
  {result&&<details><summary>Inspect model assignments · {result.calls} calls</summary>
   <p>Astra reviews in C and writes the separate baseline in D. Mini writes both revisions and grades all arms. Each topic has two fixed abstracts. No search tools were enabled.</p>
   <div className="bn-scroll"><table><thead><tr><th>Arm</th><th>Returned model</th><th>Task</th><th>Calls</th></tr></thead>
    <tbody>{result.roles.map(r=><tr key={r.arm+r.model+r.task}><td>{r.arm}</td><td>{r.model}</td>
     <td>{r.task==="m34_write"?(["A","D"].includes(r.arm)?"Single prompt":"Revision"):({m37_question:"Challenge",m37_answer:"Answer",m37_close:"Closing review",m34_grade:"Blind rating"} as Record<string,string>)[r.task]}</td><td>{r.count}</td></tr>)}</tbody>
   </table></div>
  </details>}
  <details><summary>How review works</summary>
   <p>Each reviewer challenges scope, assumptions, reasoning links, test design and synthesis. Mini answers with a source excerpt or records missing support. The reviewer checks the revision. No simulated reviewer can sign a human gate.</p>
   <p>Both single prompts use identical instructions. Each proposal receives two blind GPT-4o mini grades in separate calls. Shared model preferences can bias these ratings. Independent human scoring remains open.</p>
   {result&&Object.entries(result.pairs).map(([key,x])=><p key={key}>{key[0]} minus {key[1]} · {x.difference} points [{x.low}, {x.high}] · {x.wins} wins, {x.ties} ties, {x.losses} losses</p>)}
  </details>
  {result&&<><h4>Inspect the ten comparisons</h4>{result.topics.map(t=><details key={t.question}>
   <summary>{t.question}</summary><p>{arms.map(k=>k+" · "+t.scores[k]).join("  /  ")}</p>
   {t.reviews.map(x=><p key={x.label}>{x.label} · {x.status} · {x.changed.length?'Changed '+x.changed.join(', '):'Draft unchanged'} · {x.anchors}/5 answers with matching excerpts</p>)}
  </details>)}<small>{result.calls} calls · USD {result.usd.toFixed(4)} estimated · An excerpt match checks wording only.</small></>}
 </section>
}
