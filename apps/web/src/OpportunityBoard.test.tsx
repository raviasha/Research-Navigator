import { renderToStaticMarkup } from "react-dom/server"
import { expect, test } from "vitest"
import { OpportunityBoard } from "./OpportunityBoard"

const hypothesis = {
  id:"H1", title:"A matched comparison", gap:"Missing comparisons", status:"open",
  study_ids:["S1"], supporting_ids:[], contrary_ids:["S1"], rationale:"Mixed results",
  next_test:"Check for usable data", effect_test:"Compare scores"
}

function render(ranking:any[]){
  const state = {discovery:{report:{hypotheses:[hypothesis]}}, discovery_analysis:{
    selected:ranking.length?"H1":null, proposal:ranking.length?hypothesis:null,
    ranking, hypothesis:"A hypothesis"
  }}
  return renderToStaticMarkup(<OpportunityBoard state={state} send={async()=>null} busy={false}/>)
}

test("M10 T17 separates a real zero from unavailable evidence and explains a provisional rank",()=>{
  const html=render([{id:"H1", rank:1, opportunity:86, literature_rank:1, feasibility:null,
    feasibility_upper:100, promise:0, priority:34.4, upper:69.4, results:[], checks:[], blocked:[]}])
  expect(html).toContain("Pilot promise")
  expect(html).toContain(">0<")
  expect(html).toContain("Pending")
  expect(html).toContain("Mixed results")
  expect(html).toContain("Available compute")
})

test("M10 T17 displays the no-open-gap survey without a handoff",()=>{
  const html=render([])
  expect(html).toContain("No open hypothesis")
  expect(html).not.toContain("Apply resources")
})
