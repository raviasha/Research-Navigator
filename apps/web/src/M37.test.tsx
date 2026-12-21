import {renderToStaticMarkup} from "react-dom/server"
import {expect,test} from "vitest"
import ResearcherBenchmark from "./ResearcherBenchmark"

test("A missing benchmark cannot display a win",()=>{
 const html=renderToStaticMarkup(<ResearcherBenchmark result={null}/>)
 expect(html).toContain("Awaiting live results")
 expect(html).not.toContain("wins")
})

test("Review calls are distinguished from the Astra baseline",()=>{
 const html=renderToStaticMarkup(<ResearcherBenchmark result={{
  means:{A:0,B:0,C:0,D:0},dimensions:{A:{},B:{},C:{},D:{}},pairs:{},topics:[],calls:1,usd:0,
  roles:[{arm:"C",model:"gpt-6.3-astra",task:"m37_question",count:1}]
 }}/>)
 expect(html).toContain("Inspect model assignments")
 expect(html).toContain("gpt-6.3-astra")
})
