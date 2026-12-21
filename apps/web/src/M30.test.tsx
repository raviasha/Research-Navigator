import {renderToStaticMarkup} from "react-dom/server"
import {expect,test,vi} from "vitest"
import {Logic} from "./Inspector"
import {Correction} from "./ResearchGuide"
vi.mock("./api",()=>({download:vi.fn()}))
test("A held estimate stays outside Rule JSON and requires an explicit exclusion",()=>{
 const h={id:"one",rule:{metric:"Error",locator:"page 2",left:"7",right:"8",op:">",value:1,passage_id:"p"},reason:"Use named methods"}
 const state:any={mode:"live",role:"reviewer",nodes:[{id:"g",kind:"graph"}],results:{g:{held_rules:[h],rules:[]}},sources:[{title:"Study",passages:[{id:"p",text:"Original source"}]}]}
 const html=renderToStaticMarkup(<Logic state={state} busy={false} act={vi.fn()}/>)
 for(const item of ["1 numerical comparison held","Original source","Use named methods","Exclude comparison 1","Reason to exclude","[]</textarea>"]) expect(html).toContain(item)
 expect(html).not.toContain("No numerical rules were proposed")
})
test("Review shows a source-specific question even for an unchanged claim",()=>{
 const record={decision:{choice:"retain"},original:{claims:[{id:"c",text:"Original"}]},requests:[{claim_id:"c",question:"What improved by 7%?",quote:"Accuracy rose",action:"Check scope"}],patches:[{claim:"c",reason:"No change requested",rationale:"Different group"}]}
 const html=renderToStaticMarkup(<Correction record={record}/>)
 for(const text of ["What improved by 7%?","Accuracy rose","Different group","Original wording"])expect(html).toContain(text)
})
