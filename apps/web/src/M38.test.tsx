import {renderToStaticMarkup} from "react-dom/server"
import {expect,test} from "vitest"
import {ResponseReview} from "./ResponseReview"

test("A literature request stays visible without a false acceptance option",()=>{
 const report={pending:["q"],losses:[],rows:{q:{choice:"unresolved",action:"literature",request:"Find paired outcomes",criticism:"Matched?"}}}
 const html=renderToStaticMarkup(<ResponseReview report={report} editable/>)
 expect(html).toContain("Find paired outcomes")
 expect(html).toContain('value="human"')
 expect(html).not.toContain('value="incorporated"')
})
