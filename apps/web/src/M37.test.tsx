import {renderToStaticMarkup} from "react-dom/server"
import {expect,test} from "vitest"
import ResearcherBenchmark from "./ResearcherBenchmark"

test("A missing benchmark cannot display a win",()=>{
 const html=renderToStaticMarkup(<ResearcherBenchmark result={null}/>)
 expect(html).toContain("Awaiting live results")
 expect(html).not.toContain("wins")
})
