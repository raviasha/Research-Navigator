import {useState} from "react"
import {Cited} from "./Inspector"

export function decisions(form:FormData,rows:any[]=[]){
 return Object.fromEntries(rows.map(r=>[r.id,{choice:form.get("coverage-"+r.id),reason:form.get("why-"+r.id)}]))
}

function Finding({row:r,state:s,index}:{row:any,state:any,index:number}){
 const [choice,setChoice]=useState("")
 return <article className="rn-evidence stack">
    <small>{index+1} · {r.label}</small>
    <p>{r.point}</p>
    {r.quote&&<blockquote>{r.quote}</blockquote>}
    {r.passage_id&&<Cited state={s} id={r.passage_id}/>}
    {r.claim&&<p><b>Draft</b> {r.claim}</p>}
    {!!r.missing.length&&<strong>Missing from this claim · {r.missing.join(", ")}</strong>}
    {r.passage_id&&!r.included&&!r.missing.length&&<small>No matching claim and quotation. Revise or account for the omission.</small>}
    <label>Decision for item {index+1}
      <select name={"coverage-"+r.id} value={choice} onChange={e=>setChoice(e.target.value)}>
       <option value="">Choose after checking</option>
       {r.included&&<option value="included">Included in the cited claim</option>}
       <option value="excluded">{r.passage_id?"Excluded or partly omitted":"No defensible gap"}</option>
       {r.linked&&<option value="unresolved">Unresolved in the linked gap</option>}
      </select>
    </label>
    {choice&&choice!=="included"&&<label>Reason for item {index+1}<textarea maxLength={1000} name={"why-"+r.id} placeholder="Explain the omission or uncertainty using the source."/></label>}
 </article>
}

export default function EvidenceCoverage({state:s,id}:{state:any,id:string}){
 const rows=s.coverage?.[id]||[]
 if(!rows.length)return null
 return <fieldset className="stack"><legend>Evidence completeness · {rows.length} items</legend>
 <small>Account for each item before accepting. Check scope and meaning even when the figures match. You can still ask a question or request revision.</small>
 {rows.map((r:any,i:number)=><Finding key={r.id} row={r} state={s} index={i}/>)}
 </fieldset>
}
