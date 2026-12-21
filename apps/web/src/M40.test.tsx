import {renderToStaticMarkup} from "react-dom/server"
import {test,expect} from "vitest"
import FundingBenchmark from "./FundingBenchmark"

test("A pending trial never implies a funding preference",()=>{
 const html=renderToStaticMarkup(<FundingBenchmark result={null}/>)
 expect(html).toContain("Awaiting live results")
 expect(html).not.toContain("wins")
})
