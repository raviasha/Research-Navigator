import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test, vi } from 'vitest'
import Benchmark from './Benchmark'
import { Release, Results } from './Results'
import rehearsal from '../../../docs/verification/checks.json'

// The browser session and download transport are absent in a static render.
vi.mock('./api', () => ({ download: vi.fn() }))

function synthesisResults(project:string, linked:boolean){
  const claim={id:"c1",text:"Source finding",source_id:"s1",passage_id:"p1",locator:"page 2"}
  const state={
    id:project, approvals:{}, nodes:[{id:"draft",kind:"synthesis"}],
    sources:[{id:"s1",title:"Teaching study",passages:[{id:"p1",text:"Mentoring",locator:claim.locator}]}],
    results:{draft:{claims:[claim],retrieval:[]}},
    decisions:{attempts:[],bundle:{reviewed:false,ranking:[
      {id:"H1",rank:1,title:"Date filtering example",score:53.75,binding:null},
      {id:"H2",rank:2,title:"Prior comparison",score:50,binding:{profile:{}}},
      {id:"H3",rank:3,title:"Mentoring comparison",score:41,binding:linked?{claim}:null},
    ]}},
  }
  return renderToStaticMarkup(<Results state={state} act={async()=>null} busy={false} onTrace={vi.fn()}/>)
}

test('M13 · show only source-linked priorities after a partial binding and retain evidence navigation',()=>{
  const html=synthesisResults('teaching',true)
  expect(html).toContain('Mentoring comparison')
  expect(html).not.toContain('Date filtering example')
  expect(html).not.toContain('Prior comparison')
  expect(html).not.toContain('3. H3')
  expect(html).toContain('Trace evidence')
  expect(html).toContain('Show cited passage')
})

test('M13 · a stale profile alone is not a source binding outside the worked example',()=>{
  expect(synthesisResults('teaching',false)).not.toContain('Investigation priorities')
  const demo=synthesisResults('demo',false)
  expect(demo).toContain('1. H1 · Date filtering example')
  expect(demo).toContain('3. H3 · Mentoring comparison')
})

test('M8 · show stale pass blockers without counting older approvals toward readiness', () => {
  const state = {
    checks: {
      'P1-03': { status: 'blocked', previous_status: 'passed', blocker: 'The DOI evidence changed' },
      'P1-04': { status: 'passed' },
    },
    check_history: [{ check: 'P1-03', status: 'passed', run_id: 'previous-run' }],
    approvals: {}, decisions: { attempts: [] }, budget: 0, attempts: [], nodes: [],
    receipts: [], run_history: [], role: 'reviewer',
  }
  const html = renderToStaticMarkup(<Release state={state} act={async()=>null} busy={false}/>)
  expect(html).toContain('1 of 6 passed')
  expect(html).toContain('previous-run')
  expect(html).toContain('>The DOI evidence changed</p>')
})

test('M8 · display dated rehearsal evidence separately from project reviews', () => {
  const state = {
    checks:{}, approvals:{}, decisions:{attempts:[]}, budget:0, attempts:[], nodes:[],
    receipts:[], run_history:[], role:'author',
  }
  const html=renderToStaticMarkup(<Release state={state} act={async()=>null} busy={false}/>)
  expect(html).toContain('Seismic deliverables')
  expect(html).toContain('Post-hackathon validation')
  expect(html).toContain('Internal assurance register')
  expect(html).toContain('Build rehearsal')
  expect(html).toContain('Evidence reviewed at build')
  expect(html).toContain('0 of 6 passed')
  expect(html).not.toContain('OpenAI authentication returned')
  expect(html).toContain('Current project · 0 of 6 passed')
  expect(html).toContain(`${rehearsal.filter(row=>row.status==='passed').length} of 6 exercises passed`)
  for(const record of rehearsal){
    expect(html).toContain(record.blocker || record.reason)
  }
  expect(html).toContain('rehearsal does not grant project approval')
  expect(html.match(/Unassessed/g)).toHaveLength(6)
})

test('M7 · separate elapsed assessment timers from evidence of human effort', () => {
  const state = {
    approvals: {}, benchmark: {
      id: 'demo', report: { challenge: {}, pairs: [], review_seconds: 345, complete_live: true },
    },
  }
  const html = renderToStaticMarkup(<Benchmark state={state} act={async()=>null} busy={false}/>)
  expect(html).toContain('Assessment timers · 345 s')
  expect(html).toContain('idle time and automation')
  expect(html).toContain('independent human review')
})

test('T26 · release shows the sponsor map separately from internal checks',()=>{
  const state={checks:{},approvals:{},decisions:{attempts:[]},budget:0,attempts:[],nodes:[],receipts:[],run_history:[],role:"author"}
  const html=renderToStaticMarkup(<Release state={state} act={async()=>null} busy={false}/>)
  expect(html.includes("Requirements traceability")).toBe(true)
  expect(html).toContain("8 sponsor obligations")
  expect(html).toContain("26 requirements and checks")
  expect(html).toContain("npm run check:seismic")
  expect(html).toContain("graph topology judges")
})

test("M15 · separate section approval, linked gap, route evidence and reviewed wording",()=>{
  const state={id:"x",approvals:{gateC:{scope:"section",actor:"Sam"}},
    nodes:[{id:"draft",kind:"synthesis",route:"frontier"}],
    sources:[{id:"s",title:"Paper",passages:[{id:"p",text:"Text"}]}],
    results:{gateB:{graph:[{nodes:[{id:"c",type:"claim",label:"Initial wording"}],edges:[]}]},
      draft:{claims:[{id:"c",text:"Revised wording",passage_id:"p",source_id:"s"}],
      gaps:["What about latency?"],gap_evidence:[{scope:"Two sources",support:["p"],against:[],missing:"Latency measurement"}]}},
    receipts:[{node:"draft",task:"synthesis",status:"complete",model:"observed-model",cost:.2,live:true}],
    decisions:{bundle:{ranking:[]}}}
  const html=renderToStaticMarkup(<Results state={state} act={async()=>null} busy={false}/>)
  for(const text of ["Section only","Latency measurement","Two sources","Initial wording","Actual model","observed-model"])expect(html).toContain(text)
})
