import {renderToStaticMarkup} from "react-dom/server"
import {test,expect} from "vitest"
import {ResponseReview} from "./ResponseReview"

test("A retrieved passage can be inspected separately from the finding",()=>{
 const report={pending:[],losses:[],rows:{},retrieved:[{id:"p1",matched_queries:["reviewer"],terms:["coverage"],text:"Example passage"}]}
 const html=renderToStaticMarkup(<ResponseReview report={report}/>)
 expect(html).toContain("Example passage")
 expect(html).toContain("reviewer")
})
