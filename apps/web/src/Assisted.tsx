import {useState} from 'react'
import type {Act,State} from './api'

function Copy({value}:{value:string}){
  const [note,set]=useState('')
  return <><textarea aria-label="Public prompt" readOnly rows={5} value={value} onFocus={e=>e.target.select()}/>
    <button type="button" onClick={async()=>{try{await navigator.clipboard.writeText(value);set('Copied')}catch{set('Select the text and copy manually')}}}>{note||'Copy prompt'}</button></>
}

export function Assisted({state:s,stage,act,busy}:{state:State,stage:string,act:Act,busy:boolean}){
  const rows=(s.assisted||[]).filter((r:any)=>r.stage===stage)
  const r=rows.at(-1)
  const [task,update]=useState('')
  const [fresh,start]=useState(false)
  const [model,setModel]=useState('Account default')
  const [direct,setDirect]=useState(stage.startsWith('gate'))
  if(s.private)return null
  const send=(op:string,data:any)=>act('assisted',{op,stage,brief:r?.brief,...data})
  const pending=r?.advice&&!r.stale&&!r.choice
  return <details className="card" key={stage+(r?.brief||'')+!!pending} open={!!pending}>
    <summary>{pending?'Suggested next step · '+r.advice.route:'ChatGPT account · Suggested next steps'}</summary>
    <p>Select the strongest model you can access in ChatGPT, including the default on a free account. No API key or automatic transfer. Account limits apply. Copy only public material. Pasted answers remain unverified and never sign a gate.</p>
    <small>Manual exchange · $0 API use. The optional API key stays separate. {s.offline?"API disabled offline.":"API use requires a separate live route and available budget."} Model names are self-reported.</small>
    {rows.length>0&&<details><summary>Exchange history ({rows.length})</summary>{[...rows].reverse().map((x:any)=><details key={x.brief}><summary>{x.at} · {x.stale?'Earlier version':x.choice?.route||'Advisory'}</summary>
      <p>{x.model}</p><p>{x.prompt}</p><p>{x.reply}</p><p>{x.advice?.critique}</p><p>{x.advice?.route} · {x.advice?.prompt}</p><p>{x.choice?.prompt}</p></details>)}</details>}
    {s.role!=='reviewer'?<p>Switch to Sam to record the review.</p>:<fieldset className="stack" disabled={busy||s.running}>
      {!r||fresh||r.stale||r.choice?<form className="stack" onSubmit={async e=>{e.preventDefault();const result=await send(direct?'direct':'start',{task,model});if(result){start(false);update('')}}}>
        {r?.stale&&<small>The research changed. Start a fresh exchange.</small>}
        {r?.choice&&<><p>Researcher chose {r.choice.route}</p>{r.choice.prompt&&<Copy value={r.choice.prompt}/>}</>}
        <label>Reviewer available on your account<input list="account-options" maxLength={80} required value={model} onChange={e=>setModel(e.target.value)}/></label>
        <datalist id="account-options"><option value="Account default"/><option value="GPT-6.3 Astra"/><option value="GPT-6 Luna"/></datalist>
        <label>Workflow<select value={direct?'direct':'start'} onChange={e=>setDirect(e.target.value==='direct')}><option value="direct">Review existing work at this step</option><option value="start">Research first, then request review</option></select></label>
        <label>{direct?'Current proposal, evidence and questions for review':'Research task and permitted evidence'}<textarea required rows={5} maxLength={40000} value={task} onChange={e=>update(e.target.value)}/></label>
        <button>{direct?'Create review prompt':'Create research prompt'}</button>
      </form>:<>
        {!r.advice&&<form className="stack" key={r.brief+!!r.reply} onSubmit={e=>{e.preventDefault();const data=new FormData(e.currentTarget);void send(r.review_prompt?'advice':'reply',{reply:data.get('reply'),permission:data.has('permission')})}}>
          <b>{r.review_prompt?'Review in a fresh ChatGPT chat · '+r.model:'Ask your research model in ChatGPT'}</b>
          <Copy value={r.review_prompt||r.prompt}/>
          <a href="https://chatgpt.com/" target="_blank" rel="noreferrer">Open ChatGPT</a>
          <label>{r.review_prompt?'Paste review JSON without code fences':'Paste answer with brief ID on line one'}<textarea name="reply" rows={5} required maxLength={40000}/></label>
          <label><input type="checkbox" required name="permission"/> I may import this public text for review.</label>
          <button>Import for review</button>
        </form>}
        {(r.reply||r.advice)&&<><details><summary>{r.direct?'Submitted material':'Research reply · unverified'}</summary><p style={{whiteSpace:'pre-wrap'}}>{r.reply||r.prompt}</p></details>
          {r.advice&&<><b>{r.model||"Account reviewer"} suggests {r.advice.route}</b><p>{r.advice.critique}</p><Copy value={r.advice.prompt}/></>}
          <form key={r.brief+!!r.advice} className="stack" onSubmit={async e=>{e.preventDefault();const data=new FormData(e.currentTarget);const next=await send('choose',{route:data.get('route'),prompt:data.get('prompt')});if(next)update(next.assisted.filter((x:any)=>x.stage===stage).at(-1).choice.prompt)}}>
            <label>Your next step · accept or override<select name="route" defaultValue={r.advice?.route||'ask'}>{['continue','ask','search','deep research','revise','stop'].map(k=><option key={k}>{k}</option>)}</select></label>
            <label>Your prompt (unused for continue or stop)<textarea name="prompt" rows={5} defaultValue={r.advice?.prompt}/></label>
            <button>Record my choice only</button>
          </form></>}
        <button type="button" onClick={()=>start(true)}>Start a different brief</button>
      </>}
    </fieldset>}
  </details>
}
