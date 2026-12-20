import {renderToStaticMarkup} from "react-dom/server"
import {expect,test,vi} from "vitest"
import {Budget,estimate,Hypothesis,Outcome,Correction} from "./ResearchGuide"
vi.mock("./api",()=>({download:vi.fn()}))
const s={nodes:[{kind:"synthesis",route:"specialist"}],sources:[{},{}],model_rates:{frontier:[2.5,15],specialist:[2,8]}}
test("Guide and operations have separate costs and local stays local",()=>{
 const r=estimate(s,"frontier","specialist",true,false)
 expect(r.counts).toEqual({specialist:14,frontier:2})
 expect(r.dollars).toBeCloseTo(.2456)
 expect(estimate({...s,private:true},"frontier","specialist",true,false).dollars).toBe(0)
 expect(renderToStaticMarkup(<Budget s={s} guide="frontier" review="" correct={false} coverage/>)).toContain("External surveys")
})
test("Review can withhold a hypothesis",()=>{
 expect(renderToStaticMarkup(<Hypothesis d={{hypotheses:["Prediction"]}}/>)).toContain("Prediction")
 expect(renderToStaticMarkup(<Outcome s={{results:{gateC:{refinements:{x:{status:"withheld"}}}}}} id="x"/>)).toContain("Hypothesis withheld")
})
test("Guide comparison adds one call and shows the evidence and challenge",async()=>{
 const {Correction}=await import("./ResearchGuide")
 expect(estimate(s,"frontier","specialist",true,false,true).counts.frontier).toBe(3)
 const meaning={preserved:false,rows:[{status:"lost",kind:"limitations",before:"Adults only",quote:"Excluding children.",reason:"Scope changed"}],gains:[],question:"What age group?"}
 const html=renderToStaticMarkup(<Correction record={{decision:{choice:"retain"},meaning}}/>)
 for(const t of ["Adults only","Excluding children.","What age group?"])expect(html).toContain(t)
})
test("Targeted merge budgets six more calls and displays three candidates",async()=>{
 const {Correction}=await import("./ResearchGuide")
 expect(estimate(s,"frontier","specialist",true,false,true,true).counts).toEqual({specialist:19,frontier:4})
 const r={decision:{choice:"retain"},original:{text:"Original copy"},first_pass:{proposal:{text:"First attempt"}},merge:{risks:[{issue:"first person",text:"We found a change."}],proposal:{text:"Combined copy"},decision:{choice:"retain",reason:"Check failed"}}}
 const view=renderToStaticMarkup(<Correction record={r}/>)
 for(const text of ["Original copy","First attempt","Combined copy","Check failed","Attribution warning"])expect(view).toContain(text)
})
test("Recovery reserves an evaluator, three auditors and the guide",()=>{
 expect(estimate(s,"frontier","specialist",true,false,true,true,true).counts).toEqual({specialist:23,frontier:5})
})
test("A source correction shows the exact change and leaves approval pending",async()=>{
 const {Correction}=await import("./ResearchGuide")
 const row={kind:"claims",status:"corrected",unsupported:"fully valid",replacement:"approximately valid",evidence:"approximately valid intervals",quote:"The algorithm produces approximately valid intervals.",reason:"The original claimed certainty."}
 const meaning={preserved:false,corrections_verified:true,rows:[row],gains:[],question:"Which guarantee applies?"}
 const render=()=>renderToStaticMarkup(<Correction record={{decision:{choice:"retain"},meaning}}/>)
 for(const t of ["Source correction proposed","fully valid","approximately valid intervals","Confirm the correction"])expect(render()).toContain(t)
 expect(render()).not.toContain("Missing matching improvement")
 expect(render()).toContain("Correction checked separately")
 Object.assign(row,{status:"preserved",hold:"Check missing source qualification"})
 meaning.corrections_verified=false
 expect(render()).toContain("Check missing source qualification")
})
test("The direction check includes changed tests even for a held draft",async()=>{
 const {Correction}=await import("./ResearchGuide")
 const original={hypotheses:["A beats B"],tests:["Compare A and B."]}
 const proposal={...original,tests:["Failure if B does not beat A."]}
 const html=renderToStaticMarkup(<Correction record={{original,proposal,decision:{choice:"retain"}}}/>)
 expect(html).toContain("Which result would refute the prediction?")
 expect(html.split("First correction ·")[0]).toContain("Failure if B does not beat A.")
})
test("Guided research asks for the missing comparison and opposite outcome",()=>{
 const html=renderToStaticMarkup(<Hypothesis d={{hypotheses:["A beats B"]}}/>)
 for(const field of ["Refuting relation","What does this literature establish?","Missing evidence only","Shared controls","Measured endpoint"])expect(html).toContain(field)
})
test("T41 shows proposed and held edits while the original remains current",()=>{
 const record={decision:{choice:"retain",reason:"Needs independent review"},original:{claims:[{id:"a",text:"First draft"},{id:"b",text:"Second draft"}]},patches:[
  {claim:"a",reason:"Proposed",applied:true,edit:{replacement:"Supported change"},quote:"Source wording"},
  {claim:"b",reason:"Wrong sentence",applied:false,edit:{replacement:"Held change"}}
 ]}
 const html=renderToStaticMarkup(<Correction record={record}/>)
 for(const phrase of ["original draft","First draft","Supported change","Source wording","Wrong sentence","Needs independent review"])expect(html).toContain(phrase)
})
