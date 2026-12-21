import {renderToStaticMarkup} from "react-dom/server"
import {expect,test} from "vitest"
import {ResponseReview} from "./ResponseReview"

test("Open criticisms cannot be marked addressed without a verified excerpt",()=>{
 const review={rows:{rival:{choice:"unresolved",reason:"Missing",criticism:"Which rival?"}},pending:["rival"],losses:[]}
 const html=renderToStaticMarkup(<ResponseReview report={review} editable/>)
 expect(html).toContain("Which rival?")
 expect(html).toContain("Leave unresolved")
 expect(html).not.toContain('value="incorporated"')
})
