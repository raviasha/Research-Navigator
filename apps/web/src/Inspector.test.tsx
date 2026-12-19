import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test, vi } from 'vitest'
import { Inspector } from './Inspector'

vi.mock('./api', () => ({download:vi.fn()}))

function review(status:string, logic:any=null){
  const state={
    id:'public', mode:'live', role:'reviewer', running:false, logic,
    approvals:{gateA:{}}, attempts:[], receipts:[], comments:[], errors:{}, edges:[],
    nodes:[{id:'gateB',kind:'gateB',status},{id:'matrix',kind:'matrix'},{id:'graph',kind:'graph'}],
    results:{matrix:{rows:[{}]},graph:{rules:[]}}, reconciliation:{blockers:[],warnings:[]},
  }
  return renderToStaticMarkup(<Inspector section="Canvas" selected="gateB" state={state} act={async()=>null} busy={false}/>)
}

test('M4 · after an evidence edit point the reviewer to the empty rule list',()=>{
  const html=review('stale')
  expect(html).not.toContain('Run and review all preceding steps first')
  expect(html).toContain('No numerical rules were proposed')
  expect(html).toContain('Approve rules and solve')
})

test('M4 · evidence acceptance waits for an explicit rule decision with no blockers',()=>{
  for(const html of [review('review'),review('review',{rules:[],result:{status:'unknown',blockers:['Clarify cap']}})]){
    expect(html).toMatch(/<button class="primary" disabled=""/)
  }
  expect(review('review',{rules:[],result:{status:'no applicable rules',blockers:[]}})).not.toMatch(/<button class="primary" disabled=""/)
})
