import {renderToStaticMarkup} from "react-dom/server"
import {expect,test,vi} from "vitest"
import EvidenceCoverage,{decisions} from "./EvidenceCoverage"
vi.mock("./api",()=>({download:vi.fn()}))
test("M21 shows missing terms and offers only valid choices",()=>{
 const row={id:"r",point:"Evidence",label:"Matrix",passage_id:"p",missing:["12%"]}
 const view=(r:any)=>renderToStaticMarkup(<EvidenceCoverage id="s" state={{coverage:{s:[r]},sources:[]}}/>)
 expect(view(row)).toContain("12%")
 expect(view(row)).not.toContain('value="included"')
 expect(view(row)).not.toContain('value="unresolved"')
 expect(view({...row,linked:true})).toContain('value="unresolved"')
 expect(view({...row,missing:[],included:true})).toContain('value="included"')
})
test("M21 serializes only current finding IDs",()=>{
 const form=new FormData()
 form.set("coverage-r","excluded")
 form.set("why-r","Different population")
 form.set("coverage-old","included")
 expect(decisions(form,[{id:"r"}])).toEqual({r:{choice:"excluded",reason:"Different population"}})
})
