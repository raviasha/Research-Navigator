import saved from "./m37.json"

const labels={A:"Mini · single prompt",B:"Mini · mini reviewer",C:"Mini · Astra reviewer",D:"Astra · single prompt"}
type Arm=keyof typeof labels
const arms=Object.keys(labels) as Arm[]
type Result={
 means:Record<Arm,number>
 pairs:Record<string,{difference:number,low:number,high:number,wins:number,ties:number,losses:number}>
 dimensions:Record<Arm,Record<string,number>>
 topics:{question:string,scores:Record<Arm,number>,retrieved?:{key:string,title:string,url:string,locator:string,matched_queries:string[]}[],unmatched?:string[],reviews:{label:string,status:string,anchors:number,changed:string[],actions?:string[],pending?:number}[]}[]
 roles:{arm:string,model:string,task:string,count:number}[]
 calls:number
 usd:number
}
export default function ResearcherBenchmark({result=saved.result,adaptive=false}:{result?:Result|null,adaptive?:boolean}){
 const pair=result?.pairs.CB
 return <section className="stack">
  <div className="eyebrow">{adaptive?"M39":result?.topics[0]?.reviews[0]?.actions?"M38":"M37"} · Research simulation · 10 ICML topics</div>
  <h3>Does a different reviewer improve the hypothesis?</h3>
  <p>B and C start with the same GPT-4o mini draft. Mini answers five questions and revises the proposal. Only C uses Astra 6.3 to question the writer.</p>
  {adaptive&&<article><strong>Same evidence, separate evaluator</strong><p>Earlier objections guide passage selection before generation. Each approach receives identical evidence. GPT-4.1 assesses edits and grades proposals without seeing the arm labels. Human assessment remains separate.</p></article>}
  {pair?<article><strong>{pair.difference.toFixed(2)} points · Astra review minus mini review</strong>
    <p>{pair.wins} wins · {pair.ties} ties · {pair.losses} losses. Paired 95% bootstrap interval [{pair.low}, {pair.high}]. These provisional model grades cover ten reused topics.</p></article>:<strong>Awaiting live results</strong>}
  <div className="bn-scroll"><table><caption>Frozen rubric · points out of 100</caption>
   <thead><tr><th>Measure</th>{arms.map(k=><th key={k}>{k} · {labels[k]}</th>)}</tr></thead>
   <tbody>{result&&Object.keys(result.dimensions.A).map(key=><tr key={key}><td>{key.replace("_"," ")}</td>{arms.map(k=><td key={k}>{result.dimensions[k][key]}</td>)}</tr>)}
   <tr><th>Overall</th>{arms.map(k=><td key={k}>{result?.means[k]??"—"}</td>)}</tr></tbody>
  </table></div>
  {result?.topics[0]?.reviews[0]?.actions&&<article className="stack"><strong>What happened to the 100 objections?</strong>
   <div className="bn-scroll"><table><thead><tr><th>Reviewer</th><th>Revised</th><th>Defended</th><th>Literature needed</th><th>Human decision</th></tr></thead>
   <tbody>{[0,1].map(i=><tr key={i}><td>{i?"Astra":"Mini"}</td>{["revise","defend","literature","human"].map(action=><td key={action}>{result.topics.flatMap(t=>t.reviews[i].actions||[]).filter(x=>x===action).length}</td>)}</tr>)}</tbody></table></div>
   <small>Five objections per topic per reviewer. A separate {adaptive?"GPT-4.1":"mini"} call checks each proposed revision or defense. Literature requests and human decisions remain open. No human approvals were simulated.</small>
  </article>}
  {result&&result.topics.length>0&&<article><strong>Did the writer revise the draft?</strong>
   {[0,1].map(i=><p key={i}>{result.topics[0].reviews[i].label} · {result.topics.filter(t=>t.reviews[i].changed.length===0).length}/10 unchanged · {result.topics.filter(t=>t.reviews[i].status!=="resolved").length}/10 with outstanding concerns</p>)}
   <small>Identical proposals within a topic share the same two grades. A change in wording alone does not establish improvement.</small>
  </article>}
  {result&&<details><summary>Inspect model assignments · {result.calls} calls</summary>
   <p>Astra reviews in C and writes the separate baseline in D. Mini writes both revisions. {adaptive?"GPT-4.1 grades all arms against the same expanded evidence.":"Mini grades all arms. Each topic has two fixed abstracts. No search tools were enabled."}</p>
   <div className="bn-scroll"><table><thead><tr><th>Arm</th><th>Returned model</th><th>Task</th><th>Calls</th></tr></thead>
    <tbody>{result.roles.map(r=><tr key={r.arm+r.model+r.task}><td>{r.arm}</td><td>{r.model}</td>
     <td>{r.task==="m34_write"?(["A","D"].includes(r.arm)?"Single prompt":"Revision"):({objection_plan:"Decision plan",response_patch:"Targeted edit",response_verify:"Fresh assessment",m37_question:"Challenge",m37_answer:"Answer",m37_close:"Closing review",m34_grade:"Blind rating"} as Record<string,string>)[r.task]}</td><td>{r.count}</td></tr>)}</tbody>
   </table></div>
  </details>}
  <details><summary>How review works</summary>
   <p>Each reviewer challenges scope, assumptions, reasoning links, test design and synthesis. Mini answers with a source excerpt or records missing support. The reviewer checks the revision. No simulated reviewer can sign a human gate.</p>
   <p>Both single prompts use identical instructions. Each proposal receives two blind {adaptive?"GPT-4.1":"GPT-4o mini"} grades in separate calls. Shared model preferences can bias these ratings. Independent human scoring remains open.</p>
   {result&&Object.entries(result.pairs).map(([key,x])=><p key={key}>{key[0]} minus {key[1]} · {x.difference} points [{x.low}, {x.high}] · {x.wins} wins, {x.ties} ties, {x.losses} losses</p>)}
  </details>
  {result&&<><h4>Inspect the ten comparisons</h4>{result.topics.map(t=><details key={t.question}>
   <summary>{t.question}</summary><p>{arms.map(k=>k+" · "+t.scores[k]).join("  /  ")}</p>
   {t.retrieved?.map(p=><article key={p.key}><b>{p.key} · {p.title}</b><p>{p.locator} · Matched questions {p.matched_queries.join(", ")}</p><small>{p.url}</small></article>)}
   {t.unmatched&&<small>Questions without a selected match · {t.unmatched.join(", ")||"None"}</small>}
   {t.reviews.map(x=><p key={x.label}>{x.label} · {x.status} · {x.changed.length?'Changed '+x.changed.join(', '):'Draft unchanged'} · {x.anchors}/5 answers with matching excerpts{x.actions&&<><br/>Open · {x.pending}/5 · {x.actions.map((action,i)=>"Q"+(i+1)+" "+action).join(" / ")}</>}</p>)}
  </details>)}<small>{result.calls} calls · USD {result.usd.toFixed(4)} estimated · An excerpt match checks wording only.</small></>}
 </section>
}
