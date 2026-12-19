import {renderToStaticMarkup} from 'react-dom/server'
import {expect, test, vi} from 'vitest'
import {Manuscript} from './Manuscript'

vi.mock('./api', () => ({ download: vi.fn() }))

test('M11 · V01 separates a manuscript from supporting sources', () => {
  const html = renderToStaticMarkup(<Manuscript
    state={{approvals:{}, sources:[]}} act={async()=>null} busy={false}/>)
  expect(html).toContain('Manuscript text')
  expect(html).toContain('Review section')
  expect(html).toContain('Open source library')
})
test('M11 · V03 preserves literal text and keeps review separate from a signature', () => {
  const m={title:'Review',version:'abc',original:'<img src=x>',text:'<img src=x>',claims:[
    {text:'<img src=x>',id:'m-1',citations:[]}], links:{}, repositories:[], attempts:[],changes:[],
    report:'No linked passage', findings:[]}
  const html = renderToStaticMarkup(<Manuscript
    state={{manuscript:m,approvals:{},sources:[],role:'author'}} act={async()=>null} busy={false}/>)
  expect(html).toContain('Verification report')
  expect(html).toContain('No linked passage')
  expect(html).not.toContain('<img src=x>')
  expect(html).not.toContain('Sign recommendation')
})

test('M11 · only the safe summary can be saved and a publication needs explicit scope',()=>{
  const manuscript={title:'Review',version:'abc',original:'Study',text:'Study',claims:[
    {text:'Study',id:'m-1',citations:[]}],links:{},repositories:[],attempts:[],changes:[],
    report:'No linked passage',findings:[],download:'Summary',publication:{
      receipt:{id:'receipt',result:{verdict:'partial',metric:'50 of 65'}}
    }}
  const html=renderToStaticMarkup(<Manuscript state={{manuscript,role:'reviewer',approvals:{},sources:[]}} busy={false} act={async()=>null}/>)
  expect(html).toContain('Save redacted summary')
  expect(html).toContain('Attach Figure 6 receipt')
  expect(html).toContain('Scope of this comparison')
})
