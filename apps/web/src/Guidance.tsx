import {useState} from "react"
import type {Props} from "./Inspector"

const options:Record<string,string>={
 chatgpt:"ChatGPT account", continue:"Use existing literature", web:"Quick web search", deep:"Deep Research",
 ask:"Ask another question", defer:"Defer this question"
}

export default function Guidance({state:s,act,busy,row,id}:Props & {row:any,id:string}){
 const [path,choose]=useState(row.assistant==="manual"?"chatgpt":"")
 const [copied,status]=useState("")
 const [note,write]=useState("")
 const [raw,paste]=useState("")
 const [permission,permit]=useState(false)
 const advice=row.advice
 const prompt=!s.private&&row.prompts?.[path]
 const selected=row.evidence?.find((e:any)=>e.id===row.passage_id)
 const reviewer=s.role==="reviewer"
 function save(action:string){
   void act("review_round",{id,version:row.version,passage_id:row.passage_id,choice:"hold",brief:row.brief,path:action,
    reason:note.trim()||options[action]||"Unverified follow-up report",
    ...(action==="reply"?{raw,permitted:permission}:action==="import"?{raw,permitted:permission}:{})})
 }
 return <section className="rn-evidence stack" aria-label="Research guidance">
   <strong>{advice?(row.actor==="OpenAI"?"OpenAI suggestion · ":"Local suggestion · ")+options[advice.recommendation]:"Choose your next step"}</strong>
   <p>{row.query}</p>
   <p>{row.reason}</p>
   {advice&&<small>Only the supplied excerpts were checked. Treat any claim about an unreported outcome as unresolved.</small>}
   {advice?<><small>Model rationale · verify against the source</small><p>{advice.why}</p></>:<small>No model recommendation available. You can still choose a path.</small>}
   {selected&&<details open><summary>{selected.title} · {selected.locator}</summary><blockquote>{selected.quote}</blockquote></details>}
   <strong>What would you like to do?</strong>
   {Object.entries(options).map(([key,label])=>
    <button key={key} type="button" aria-pressed={path===key} className={path===key?"primary":""}
     disabled={["web","deep","chatgpt"].includes(key)&&(s.private||!row.prompts?.[key])}
     onClick={()=>{choose(key);status("");permit(false);paste("")}}>{label}</button>)}
   {s.private&&<small>External prompts are disabled for private projects.</small>}
   {path==="continue"&&<p>Record your evidence choice here. Use the separate version decision below when ready.</p>}
   {path==="ask"&&<p>Enter your next question in Review response below and select a passage.</p>}
   {path==="defer"&&<p>Record the unresolved issue below. The review stays open.</p>}
   {prompt&&<>
    <small>Manual handoff · no automatic search or API charge. Check your provider quota and remove sensitive details before sharing.</small>
    <label>Manual search prompt<textarea readOnly rows={7} value={prompt} onFocus={e=>e.target.select()}/></label>
    <button type="button" onClick={async()=>{try{await navigator.clipboard.writeText(prompt);status("Copied")}catch{status("Select the prompt and copy manually")}}}>Copy prompt</button>
    <small role="status">{copied}</small>
    <small>Check each original paper. New evidence requires source review at Gate A.</small>
    {path==="chatgpt"&&reviewer&&<>
     <label>ChatGPT reply<textarea value={raw} onChange={e=>paste(e.target.value)} placeholder="Keep the brief ID on the first line" maxLength={12000}/></label>
     <label><input type="checkbox" checked={permission} onChange={e=>permit(e.target.checked)}/>I can use this reply for this project. It remains unverified.</label>
     <button disabled={busy||!raw.trim()||!permission} onClick={()=>save("reply")}>Record reply and stay paused</button>
    </>}
    {path==="deep"&&reviewer&&<details><summary>Return a report for this question</summary>
     <small>Brief {row.brief} · saved as unverified history only. Revisit this question to return later.</small>
     <label>Report JSON<textarea value={raw} onChange={e=>paste(e.target.value)}/></label>
     <label><input type="checkbox" checked={permission} onChange={e=>permit(e.target.checked)}/>I have permission to use this report here</label>
     <button disabled={busy||!raw.trim()||!permission} onClick={()=>save("import")}>Save unverified report</button>
    </details>}
   </>}
   {reviewer&&path&&path!=="ask"&&path!=="chatgpt"&&<>
    <label>Decision note (optional)<input maxLength={1600} value={note} onChange={e=>write(e.target.value)}/></label>
    <button disabled={busy} onClick={()=>save(path)}>Save choice and stay paused</button>
   </>}
 </section>
}
