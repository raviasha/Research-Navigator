import {expect,it} from "vitest"
import {renderToStaticMarkup} from "react-dom/server"
import {Assisted} from "./Assisted"

function panel(state:any={}){
 return renderToStaticMarkup(<Assisted stage="gateC" state={{role:"reviewer",...state}} act={async()=>({})} busy={false}/>)
}
it("offers the account default and a direct gate review without API access",()=>{
 expect(panel()).toContain("Account default")
 expect(panel()).toContain("Review existing work")
 expect(panel({private:true})).toBe("")
})
it("shows the suggested action before the researcher chooses",()=>{
 const row={stage:"gateC",model:"Account default",direct:true,advice:{route:"revise",critique:"Control difficulty",prompt:"Find a comparator"}}
 const html=panel({assisted:[row]})
 expect(html).toContain("Suggested next step · revise")
 expect(html).toContain("Record my choice only")
 expect(html).toContain("Control difficulty")
 expect(panel({assisted:[{...row,stale:true}]})).not.toContain("Record my choice only")
})
