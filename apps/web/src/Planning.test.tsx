import {it,expect} from 'vitest'
import {renderToStaticMarkup} from 'react-dom/server'
import {Planning} from './Planning'
it('distinguishes planning approval and live release',()=>{
 const state={role:'reviewer',planning_status:'signed',planning:[{options:[{id:'H1',status:'provisional',hypothesis:'Lead'},{id:'H2',status:'open',hypothesis:'Alternative'}],attempts:[],reviews:{},signature:{actor:'Sam',dispositions:{},hash:'abc'}}]}
 const html=renderToStaticMarkup(<Planning state={state} act={async()=>({})} busy={false}/>)
 for(const label of ['Planning signed','Alternative','No study or release','abc'])expect(html).toContain(label)
 expect(html).not.toContain("Sign planning decision")
})
