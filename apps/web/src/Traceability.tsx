/// <reference types="vite/client" />
/** T26. Render the checked-in register as plain text, with no project or network access. */
import {useState} from 'react'
import {ChevronRight, ListChecks} from 'lucide-react'
import matrix from '../../../docs/seismic-matrix.md?raw'
import './traceability.css'

const groups = {S:"Sponsor",I:"Integrity fixes",M:"Evidence workspace",P:"Internal assurance"}
type Group=keyof typeof groups
const refs=(cell:string)=>Array.from(cell.matchAll(/\x60([^\x60]+)\x60/g), match=>match[1])
const rows = matrix.split("\n").filter(line=>/^\| (S\d+|I\d+|M14-[A-Z]|P1-\d+) \|/.test(line))
  .map(line=>{
    const [,id,description,code,tests,scope]=line.split("|").map(cell=>cell.trim())
    return {id,group:id[0] as Group,description,code:refs(code),tests:refs(tests),scope,text:line.toLowerCase()}
  })

export function Traceability(){
  const [group,select]=useState<Group>("S")
  const [filter,search]=useState("")
  const q=filter.trim().toLowerCase()
  const visible=rows.filter(r=>q?r.text.includes(q):r.group===group)
  const count=rows.filter(r=>r.group==="S").length
  return <details className="card rn-trace" open={typeof location!=="undefined"&&location.hash==="#requirements"}>
    <summary><ListChecks/><strong>Requirements traceability</strong>
      <small>{count} sponsor obligations · {rows.length} requirements and checks</small></summary>
    <section aria-label="Requirements traceability" className="stack">
      <p>Open a row to find its implementation, tests and evidence limits. These links describe the build. Project approvals appear separately below.</p>
      <div className="row">
        {(Object.keys(groups) as Group[]).map(key=>
          <button key={key} aria-pressed={!q&&key===group} onClick={()=>{select(key);search("")}}>{groups[key]}</button>)}
        <input type="search" aria-label="Search requirements" value={filter} onChange={e=>search(e.target.value)}
          placeholder="Search all IDs, topics and tests"/>
        <small role="status">{visible.length} of {rows.length}</small>
      </div>
      <div className="rt-index">
        {visible.map(r=><details key={r.id}>
          <summary><ChevronRight/><b>{r.id}</b><span>{r.description}</span></summary>
          <div className="rt-body">
            <div><h4>Implementation</h4>{r.code.map(path=><code key={path}>{path}</code>)}</div>
            <div><h4>Tests</h4>{r.tests.map(path=><code key={path}>{path}</code>)}</div>
            <div><h4>Evidence and limits</h4><p>{r.scope}</p></div>
          </div>
        </details>)}
        {!visible.length&&<p>No matching requirement. Clear the search or select a group.</p>}
      </div>
      <small>Run the offline checks from the repository with <code>npm run check:seismic</code>. The source register is <code>docs/seismic-matrix.md</code>.</small>
    </section>
  </details>
}
