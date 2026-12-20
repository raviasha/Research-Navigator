import {renderToStaticMarkup} from "react-dom/server"
import {expect,test} from "vitest"
import {Evidence, fieldState} from "./Evidence"

test("M14 · compare recorded field values without inferring a contradiction",()=>{
  expect(fieldState(["Speed"," speed "])).toBe("Same wording")
  expect(fieldState(["Speed","Accuracy"])).toBe("Different wording")
  expect(fieldState(["Speed","unknown"])).toBe("Missing detail")
  expect(fieldState(["unknown","Unknown"])).toBe("Missing detail")
})

test("M14 · a real project never displays example evidence as its sources",()=>{
  const state={nodes:[{kind:"matrix",id:"branch"}],results:{branch:{rows:[{source_id:"s",passage_id:"p",claim_id:"c",claim:"Real finding",locator:"p. 4",theory:"Transfer"}]}},approvals:{},sources:[{id:"s",title:"My paper",passages:[{id:"p",text:"Excerpt",locator:"p. 4"}]}]}
  const html=renderToStaticMarkup(<Evidence state={state} busy={false} act={async()=>null} openNode={()=>{}}/>)
  expect(html).toContain("Real finding")
  expect(html).toContain("My paper")
  expect(html).toContain("Transfer")
  expect(html).not.toContain("mentoring")
})

test("M14 · paper links with several claims never silently select the first row",()=>{
  const rows=[1,2].map(i=>({source_id:"s",passage_id:"p"+i,claim_id:"c"+i,claim:"Finding "+i,locator:"p. "+i}))
  const state={nodes:[{kind:"matrix",id:"m"},{kind:"graph",id:"g"}],results:{m:{rows},g:{nodes:[{id:"s",type:"paper",label:"One paper"}],edges:[]}},approvals:{},sources:[]}
  const html=renderToStaticMarkup(<Evidence state={state} busy={false} act={async()=>null} openNode={()=>{}} initial={{view:"graph",claim:"s"}}/>)
  expect(html).not.toContain("Compare linked claim in matrix")
  expect(html).toContain("2 linked claims")
})

test("M14 · use the selected Gate B branch and keep signed evidence read only",()=>{
  const row={source_id:"a",passage_id:"p",claim_id:"c",claim:"Approved formulation",locator:"Page 4"}
  const state={nodes:[{kind:"matrix",id:"other"},{kind:"matrix",id:"selected"},{kind:"graph",id:"g"}],
    results:{gateB:{primary:{matrix:"selected",graph:"g"}},selected:{rows:[row]},
      other:{rows:[{...row,claim:"Alternative formulation"}]},g:{nodes:[
        {id:"c",type:"claim",label:row.claim},{id:"q",type:"passage",label:"Other source"}],edges:[]}},
    approvals:{gateB:{},gateC:{}},sources:[{id:"a",title:"Study",passages:[
      {id:"p",source_id:"a",locator:row.locator,text:"Selected original"},
      {id:"q",source_id:"a",locator:"Page 5",claim_id:"d",text:"Other evidence"}]}]}
  const show=(view:"matrix"|"graph",branch?:string)=>renderToStaticMarkup(
    <Evidence state={state} busy={false} act={async()=>null} openNode={()=>{}} initial={{view,branch}}/>)
  const html=show("matrix")
  expect(html).toContain("Approved formulation")
  expect(html).toContain("Selected original")
  expect(html).not.toContain("Alternative formulation")
  expect(show("matrix","other")).toContain("Alternative formulation")
  expect(html).not.toContain("Edit selected row")
  expect(show("graph")).not.toContain("Link another passage")
})
