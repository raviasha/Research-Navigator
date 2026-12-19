// M10 R13–R15 · T17. The server owns scores, ranking and selection.
import type { FormEvent } from "react"
import { ChartNoAxesColumn, SlidersHorizontal } from "lucide-react"
import type { State } from "./api"

type Props = {
  state: State
  busy: boolean
  send: (op:string, payload?:Record<string, unknown>)=>Promise<State>
}
type Score = number | null
type Row = {
  id:string, title:string, status:string, blocked:string[], opportunity:Score, promise:Score,
  rank:Score, literature_rank:Score, priority:number, upper:number, feasibility:Score,
  feasibility_upper:number, checks:{reason:string, score:Score}[],
  results:{id:string,title:string,metric:string,score:Score}[]
}

function points(n:Score, high?:number){
  if(n===null) return <small>Pending</small>
  return <span>{n}{high!==undefined && high!==n ? "–"+high : ""}</span>
}

function Profile({state:s,send,busy}:Props){
  const d=s.discovery,r=d.resources
  async function save(e:FormEvent<HTMLFormElement>){
    e.preventDefault()
    const fields = new FormData(e.currentTarget)
    const number = (field:string)=>fields.get(field)?Number(fields.get(field)):null
    await send("resources",{profile:{
      compute:fields.get("compute"), collection:fields.get("collection"),
      weeks:number("weeks"), budget_usd:number("budget_usd")
    }})
  }
  return <details className="dc-resources" key={d.assessment} open={!r}>
    <summary><SlidersHorizontal/> Your resources {r && "· edit limits"}</summary>
    <form className="stack" onSubmit={save}>
      <p>Set limits for the proposed research. Leave unknowns blank. Saving limits does not authorise spending or data collection.</p>
      <div className="dc-capacity">
        <label>Available compute
          <select name="compute" defaultValue={r?.compute ?? "unknown"}>
            <option value="unknown">Unknown</option>
            <option value="cpu">CPU only</option>
            <option value="gpu">CPU and GPU</option>
            <option value="cluster">GPU cluster</option>
          </select>
        </label>
        <label>Data collection capacity
          <select name="collection" defaultValue={r?.collection ?? "unknown"}>
            <option value="unknown">Unknown</option>
            <option value="existing">Existing data only</option>
            <option value="annotate">Can annotate data</option>
            <option value="new">Can collect new data</option>
          </select>
        </label>
        <label>Weeks available<input name="weeks" type="number" min="1" max="5200" placeholder="Unknown" defaultValue={r?.weeks??""}/></label>
        <label>Budget available (USD)<input name="budget_usd" type="number" min="0" max="1000000000" placeholder="Unknown" defaultValue={r?.budget_usd??""}/></label>
      </div>
      <div className="spread">
        <small>Changes start a new comparison. Earlier independent pilot results stay in History.</small>
        <button disabled={busy}>Apply resources</button>
      </div>
    </form>
  </details>
}

export function OpportunityBoard({state:s,busy,send}:Props){
  const d=s.discovery, a=s.discovery_analysis, report=d.report, p=a.proposal
  const rows:Row[]=a.ranking
  const active=rows.find(r=>r.id===a.selected)
  const leaders=rows.filter(r=>r.rank===1)
  const leader=leaders[0]
  const overlaps=leader && rows.some(r=>r.rank && r.id!==leader.id && r.upper>=leader.priority)
  const legacy=!report.hypotheses
  const pending=busy||a.status==="pending"
  return <section className="dc-paper stack dc-priority">
    <div className="spread">
      <h3><ChartNoAxesColumn/> Compare hypotheses</h3>
      <span className="badge">Provisional · out of 100</span>
    </div>
    {!active?<p className="notice">No open hypothesis in this search. Inspect the literature and broaden the search or refine your idea.</p>:
      legacy?<p>One comparison imported. Request a ranked report using the new prompt to compare literature opportunities and resource needs.</p>:
      <Profile state={s} busy={pending} send={send}/>}
    {!!rows.length && <>
      {leader && !legacy && <div className="dc-gap">
        <b>{leaders.length===1?"First to investigate · ":"Tied for first · "}{leaders.map(h=>h.id).join(", ")}</b>
        <p>{overlaps?"The possible scores overlap. Check missing evidence before choosing a direction.":"Review the reported gap and test the assumptions behind this priority."}</p>
      </div>}
      {!leader && active && <p className="notice">All open comparisons are on hold. Review the prerequisites below.</p>}
      <div className="dc-rank-list">
        <div className="dc-rank-row dc-rank-labels" aria-hidden="true">
          <b>Hypothesis</b><b>Opportunity</b><b>Feasibility</b><b>Pilot promise</b><b>Priority</b><b>New rank</b>
        </div>
        {rows.map(row=>{
          const item=report.hypotheses?.find((h:any)=>h.id===row.id)??p
          const settled=row.status==="settled"
          return <article className="dc-rank-entry" key={row.id} data-active={a.selected===row.id}>
            <div className="dc-rank-row">
              <div>
                <b>{row.id} · {row.title}</b>
                <small>{row.literature_rank?"Literature rank "+row.literature_rank:"Single proposal"}</small>
              </div>
              <div><small>Opportunity</small>{points(row.opportunity)}</div>
              <div><small>Feasibility</small>{points(row.feasibility,row.feasibility_upper)}</div>
              <div><small>Pilot promise</small>{points(row.promise)}</div>
              <div><small>Priority</small>{row.blocked.length?"—":points(row.priority,row.upper)}</div>
              <div>
                <b>{settled?"Settled":row.rank?"#"+row.rank:"On hold"}</b>
                {!settled && <button type="button" aria-pressed={row===active}
                  disabled={pending||row===active} onClick={()=>send("select",{target:row.id})}>
                  {row===active?"Selected":"Select "+row.id}
                </button>}
              </div>
            </div>
            {row.blocked.length>0 && <p className="dc-hold">{row.blocked.join(" ")}</p>}
            <details>
              <summary>Why this ranking for {row.id}?</summary>
              {!legacy&&<p>{item.gap}</p>}
              <p><b>Literature assessment</b> · {item.rationale}</p>
              <p>Studies · {item.study_ids.join(", ")} {item.supporting_ids && <> · Supporting {item.supporting_ids.join(", ")||"none listed"} · Contrary {item.contrary_ids.join(", ")||"none listed"}</>}</p>
              <p><b>Technical feasibility</b> · Each of these six factors has equal weight.</p>
              {row.checks.map((factor,index)=><div key={index} className="spread"><span>{factor.reason}</span>{points(factor.score)}</div>)}
              <p><b>Pilot promise</b> · {row.results.length?"Admitted outcomes for this hypothesis":"No admitted independent outcomes yet."}</p>
              {row.results.map(result=><div className="spread" key={result.id}><span>{result.title} · {result.metric}</span>{points(result.score)}</div>)}
            </details>
          </article>
        })}
      </div>
      <small>Ranges show how much pending evidence could change the score. Pending means unknown. A measured zero stays visible.</small>
      <details><summary>How the three scores determine priority</summary>
        <p>The external survey estimates opportunity from the literature alone. Confirm its claims against the original papers. These exploratory scores sit outside the signed workflow.</p>
        <p>Feasibility averages compute, collection, time, budget, reported data reliability and sample readiness. Fit earns 100, a time or cost estimate above 80% of capacity earns 75, and limited reliability earns 50. An unmet prerequisite puts a project on hold.</p>
        <p>Readiness uses the share of complete units in a reviewed sample. Independent pilot completeness replaces the earlier sample estimate once admitted. Missed minimums stay on hold.</p>
        <p>Promise uses the mean of the latest admitted scores for each measured independent pilot type. A readiness check alone cannot estimate promise.</p>
        <p>Priority uses 40% opportunity, 35% feasibility and 25% promise. Each missing measure spans 0–100. We rank by the lower end of that range, so better documented ideas can lead until you run comparable checks. Ties share a rank. This planning rule does not measure the probability of success.</p>
      </details>
    </>}
    {p && <aside className="stack dc-plan">
      <div className="eyebrow">Inspecting {a.selected} · {p.title}</div>
      <p className="dc-hypothesis">{a.hypothesis}</p>
      <p><b>Readiness pilot</b> · {p.next_test}</p>
      {p.effect_test && <p><b>Independent pilot</b> · {p.effect_test}</p>}
      <small>Verify the proposed methods and limits. Only authorised checks from the local catalogue can run.</small>
    </aside>}
  </section>
}
