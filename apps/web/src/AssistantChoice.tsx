import {useEffect,useState} from 'react'
import {installedModels} from './api'

export function LocalPicker({label,model,base,select,disabled}:{label:string,model:string,base:string,select:(value:string)=>void,disabled:boolean}){
 const [items,set]=useState<string[]>([])
 const [ready,done]=useState(false)
 useEffect(()=>{let active=true;installedModels().then(v=>{if(active)set(v)}).catch(()=>{}).finally(()=>{if(active)done(true)});return()=>{active=false}},[])
 return <>
  <label>{label}<select value={model} disabled={disabled} onChange={e=>select(e.target.value)}>
   <option value="">Default · {base}</option>
   {model&&!items.includes(model)&&<option disabled value={model}>{model} · unavailable</option>}
   {items.filter(x=>x!==base).map(x=><option key={x}>{x}</option>)}
  </select></label>
  {ready&&<small>{items.length} local model(s) detected. Install additional chat models in Ollama, then reopen the node.</small>}
 </>
}

export function AssistantChoice({s,disabled}:{s:any,disabled:boolean}){
 const [route,set]=useState("local")
 const [model,select]=useState("")
 const [confirmed,confirm]=useState(false)
 const hosted=route==="frontier"||route==="specialist"
 const available=s.hosted&&!s.private&&!s.offline&&s.mode==="live"&&s.budget_summary?.remaining>0
 return <div className="rn-evidence stack">
  <label>Question assistant<select name="assistant" value={route} disabled={disabled} onChange={e=>{set(e.target.value);confirm(false)}}>
   <option value="local">Local · Ollama</option>
   <option value="manual" disabled={s.private}>ChatGPT account · copy and paste</option>
   {["frontier","specialist"].map(r=><option key={r} value={r} disabled={!available}>OpenAI API · {s.models[r]}</option>)}
  </select></label>
  {route==="local"&&<><LocalPicker label="Local question model" base={s.models.local} model={model} select={select} disabled={disabled}/><input type="hidden" name="local_model" value={model}/></>}
  {!available&&<small>API calls require a public live project, online mode, available budget and a configured key. Use Configure OpenAI.command on the server.</small>}
  {route==="manual"&&<small>Review the prompt before sharing it. Navigator sends nothing. Paste the reply here for review. Your ChatGPT account limits apply.</small>}
  {hosted&&<label><input type="checkbox" name="confirm_hosted" checked={confirmed} onChange={e=>confirm(e.target.checked)}/> Send this question, topic, excerpts, stage context and recent discussion to OpenAI once. API charges apply. Remaining budget ${s.budget_summary.remaining.toFixed(2)}.</label>}
  {(route!=="local"||s.mode==="preview")&&<button value="assistant" disabled={disabled||(hosted&&(!available||!confirmed))}>{hosted?"Ask OpenAI once":route==="manual"?"Prepare ChatGPT prompt":"Ask local model for guidance · $0"}</button>}
  {s.mode==="preview"&&<small>The separate challenge button retrieves excerpts only.</small>}
  {s.mode==="live"&&route!=="local"&&<small>The separate challenge button still runs locally.</small>}
 </div>
}
