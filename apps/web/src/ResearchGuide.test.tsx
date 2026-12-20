import {renderToStaticMarkup} from "react-dom/server"
import {expect,test,vi} from "vitest"
import {Budget,estimate,Hypothesis,Outcome} from "./ResearchGuide"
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
