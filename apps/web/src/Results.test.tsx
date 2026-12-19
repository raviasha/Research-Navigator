import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test, vi } from 'vitest'
import Benchmark from './Benchmark'
import { Release } from './Results'
import rehearsal from '../../../docs/verification/checks.json'

// The browser session and download transport are absent in a static render.
vi.mock('./api', () => ({ download: vi.fn() }))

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
