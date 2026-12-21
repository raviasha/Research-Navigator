import d from "./m34.json"

const names:Record<string,string>={"RA-012":"Measurements","RA-013":"Novelty","RA-014":"Citations","RA-018":"Plan clarification","RA-019":"Statement and conclusion","RA-022":"Prediction and falsifier"}
export default function HypothesisQuality(){
 const p=d.paired.CA
 return <section className="stack">
 <div className="eyebrow">M34 · Published abstracts · Provisional model ratings</div>
 <h3>Which workflow refined the hypothesis?</h3>
 <p>Navigator averaged <b>{d.scores.C}/100</b> against <b>{d.scores.A}/100</b> for one prompt. It led on {p.wins} topics, tied on {p.ties} and trailed on {p.losses}. The paired difference was {p.difference} points. The descriptive 95% interval spans {p.low} to {p.high} points across ten topics.</p>
 <p>GPT-4o mini generated and scored the proposals. Each distinct answer received two fresh ratings with the workflow identity hidden. The same model can repeat its own preferences. Independent review is pending.</p>
 <div className="bn-scroll"><table><caption>Quality by dimension · scores out of 100</caption><thead><tr><th>Dimension</th><th>Weight</th><th>A · Single</th><th>B · Staged</th><th>C · Staged + checks</th></tr></thead>
 <tbody>{(Object.keys(d.weights) as (keyof typeof d.weights)[]).map(k=><tr key={k}><td>{k.replace("_"," ")}</td><td>{d.weights[k]}%</td><td>{d.dimensions.A[k]}</td><td>{d.dimensions.B[k]}</td><td>{d.dimensions.C[k]}</td></tr>)}
 <tr><th>Overall</th><td>100%</td><td>{d.scores.A}</td><td>{d.scores.B}</td><td>{d.scores.C}</td></tr></tbody></table></div>
 <p>Evidence support showed the largest gain. All approaches scored 50 on uncertainty. Review the strongest rival explanation and ask what result would distinguish it.</p>
 <details><summary>What changed when each safeguard was removed?</summary>
 <p>Each comparison held the starting draft fixed. Eight drafts triggered no checks and reused the same revision. Two received feedback but the revised text was identical with or without it. An inactive check tells us nothing about its usefulness elsewhere.</p>
 {Object.entries(d.effects).map(([key,v])=><p key={key}><b>{key} · {names[key]}</b> · {v.triggered}/{d.n} triggered · {v.difference} points added</p>)}
 <p>Grading and paired measurement are fixed in every comparison. Production gates stay intact.</p></details>
 <h4>Inspect each research question</h4>
 {d.topics.map((t,i)=><details key={t.question}><summary>{i+1}. {t.question}<small>A {t.scores.A} · B {t.scores.B} · C {t.scores.C} {t.final.length>0?" · Review needed":""}</small></summary>
 {t.final.includes("RA-014")&&<p>Check the original wording. The revised comparison named FedBaF and FedAWARE, but one quoted sentence did not exactly match its abstract. The model score does not clear the citation.</p>}
 {t.final.includes("RA-022")&&<p>The proposal targets both local and global fairness. Specify a tolerable accuracy loss and a measurable fairness threshold before accepting the prediction.</p>}
 <p>Draft flags · {t.flags.join(", ")||"None"}<br/>Remaining flags · {t.final.join(", ")||"None"}</p>
 {t.urls.map((u,j)=><p key={u}>S{j+1} · {u}</p>)}</details>)}
 <small>{d.calls} calls including {d.grades} ratings · USD {d.cost.toFixed(6)} · two AISTATS abstracts per topic. This benchmark evaluates a planning and revision workflow. It cannot establish worldwide novelty or sign a recommendation.</small>
 </section>
}
