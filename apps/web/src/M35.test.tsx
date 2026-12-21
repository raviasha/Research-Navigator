import {renderToStaticMarkup} from "react-dom/server"
import {expect,test} from "vitest"
import {Uncertainty,UncertaintyDecision} from "./Uncertainty"

test("Contrasting predictions and a hold are legible before endorsement",()=>{
 const notes={primary_prediction:"Error falls",rival_prediction:"Error stays unchanged",decision:"Wide interval remains unresolved"}
 const issues={"RA-024":"Clarify the bias"}
 const html=renderToStaticMarkup(<><Uncertainty notes={notes} issues={issues}/><UncertaintyDecision issues={issues}/></>)
 for(const phrase of [...Object.values(notes),"Clarify the bias","No experiment has run","unresolved"])expect(html).toContain(phrase)
 expect(html).toMatch(/<option value="propose" disabled/)
})
