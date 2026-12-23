import {AssistantChoice} from "./AssistantChoice"
import Guidance from "./Guidance"
import ResearcherProposal from "./ResearcherProposal"
import {ResponseReview,responseChoices} from "./ResponseReview"
import {Uncertainty, UncertaintyDecision} from "./Uncertainty"
import {Budget,Correction,Hypothesis,hypothesisFields} from "./ResearchGuide"
import EvidenceCoverage,{decisions} from "./EvidenceCoverage"
import {useState} from "react"
import {Cited,type Props} from "./Inspector"
import {names,type Kind} from "./graph"

export default function ReviewRounds({state:s,act,busy,id,open}:{id:string,open:(id:string)=>void}&Props){
 const entry=s.review_queue?.[id], tip=s.suggestions?.[id]
 const sources=(s.sources||[]).filter((d:any)=>!d.excluded).flatMap((d:any)=>d.passages
    .filter((p:any)=>!p.rejected&&!d.rejected?.includes(p.id))
    .map((p:any)=>({id:p.id,label:d.title+" · "+p.locator})))
 const [priorBrief,selectBrief]=useState("")
 const [picked,pick]=useState("")
 const [coverage,setCoverage]=useState(true)
 const [adaptive,setAdaptive]=useState(true)
 const [track,setTrack]=useState(true)
 const [team,setTeam]=useState(false)
 const [evaluator,setEvaluator]=useState("")
 const [route,setRoute]=useState("specialist")
 const [guide,setGuide]=useState("frontier"),[guided,setGuided]=useState(false),[correct,setCorrect]=useState(false)
 const [meaning,setMeaning]=useState(true)
 const [patch,setPatch]=useState(false)
 const [recover,setRecover]=useState(false)
 const [merge,setMerge]=useState(false)
 const local=s.private||s.offline
 const passage=sources.some((p:any)=>p.id===picked)?picked:tip?.passage_id||sources[0]?.id
 if(!s.iterative)return id===s.nodes?.find((n:any)=>n.kind==="ingest")?.id&&!Object.keys(s.results).length?
   <section className="group"><b>{s.researcher_led?"Researcher-led workflow · pause at every stage":"Review every stage"}</b>{s.researcher_led&&<p>You direct the analysis and write the final proposal. Run workflow to begin. The options below add an extra model critique.</p>}
    <p>Pause after each operation to question evidence, request another version or continue. Sam decides when to proceed. The three approval gates still apply.</p>
    <small>The optional settings below add a model critique per live operation. Reruns use the selected route and budget. Preview uses guided questions.</small>
    <label>Research guide model<select value={local?"local":guide} disabled={local} onChange={e=>setGuide(e.target.value)}>
     <option value="">Follow each operation</option>
     {["frontier","specialist","local"].map(k=><option key={k} value={k}>{k} · {s.models?.[k]}</option>)}
    </select></label>
    <small>The guide asks questions and plans team synthesis. Choose execution models on individual canvas nodes. Local operations keep their guide local.</small>
    <label><input type="checkbox" checked={guided} onChange={e=>setGuided(e.target.checked)}/> Guided hypothesis review</label>
    <small>Record a question and answer at each step. Choose a testable hypothesis linked to a reviewed gap or explain why to withhold it.</small>
    <label><input type="checkbox" checked={team} onChange={e=>setTeam(e.target.checked)}/> Research team review</label>
    {team?<div className="rn-evidence">
      <p>The planner sets questions. Researchers read each source separately. An analyst proposes another explanation and a critic challenges it. Check the rival explanation, confounder and smallest useful experiment before choosing a hypothesis. The chair drafts a section for an independent evaluator.</p>
      <label><input type="checkbox" checked={track} onChange={e=>setTrack(e.target.checked)}/> Track each criticism through revision</label>
      {track&&<small>Review targeted edits and source-backed defenses. Missing evidence creates a literature request. Decisions needing your judgment stay open. External searches stay off.</small>}
      {track&&<label><input type="checkbox" checked={adaptive} onChange={e=>setAdaptive(e.target.checked)}/> Search reviewed passages on revision</label>}
      {track&&adaptive&&<small>Use open questions to find up to three additional passages from the approved matrix on a full synthesis revision. Inspect matches before deciding.</small>}
      <small>Check how the section responds, preserve supported qualifications and review each open issue. Up to six extra calls per live synthesis.</small>
      <label>Critic and evaluator route<select value={local?"local":route} disabled={local} onChange={e=>{setRoute(e.target.value);setEvaluator("")}}>
        <option value="specialist">Specialist</option><option value="frontier">Frontier</option><option value="local">Local</option>
      </select></label>
      <label>Separate evaluator<select value={local?"":evaluator} disabled={local} onChange={e=>setEvaluator(e.target.value)}>
       <option value="">Use critic in a fresh context</option>
       {["specialist","frontier","local"].filter(v=>v!==route).map(v=><option key={v} value={v}>{v} · {s.models?.[v]}</option>)}
      </select></label>
      <small>Choose a different route from both the critic and the synthesis writer. Private and local sections always use fresh local calls.</small>
      <small>Full live sections add one call per retrieved paper plus four calls. The planner uses the guide. Readers, analyst and writer use the section route. Local sections keep every role local. Preview makes no calls.</small>
      <label><input type="checkbox" checked={correct} onChange={e=>setCorrect(e.target.checked)}/> Automatic correction and reassessment</label>
      <small>Automatic corrections keep the original hypotheses fixed. Review the test and its failure condition before continuing. Up to eight extra calls per live section.</small>
      {correct&&<><label><input type="checkbox" checked={meaning} onChange={e=>setMeaning(e.target.checked)}/> Compare scientific meaning with the guide</label>
      <small>One additional call per corrected section. Check the claims, qualifications and proposed test against the original sources.</small></>}
      {correct&&meaning&&<><label><input type="checkbox" checked={patch} onChange={e=>{setPatch(e.target.checked);setMerge(false);setRecover(false)}}/> Correct individual claims only</label>
      <small>Each change stays with its source passage. The gap, limitations, contrary evidence, hypothesis and test stay fixed. Review the proposed wording and independent checks before accepting.</small></>}
      {correct&&meaning&&!patch&&<><label><input type="checkbox" checked={merge} onChange={e=>setMerge(e.target.checked)}/> Attempt one targeted merge</label>
      <small>If a held revision contains supported additions, edit only the relevant original items and independently recheck the result. Up to six more calls.</small>{merge&&<label><input type="checkbox" checked={recover} onChange={e=>setRecover(e.target.checked)}/> Recover individual claims and independently recheck · up to five more calls</label>}</>}
    </div>:<label><input type="checkbox" checked={coverage} onChange={e=>setCoverage(e.target.checked)}/> Check passage coverage before drafting · one extra call per live synthesis</label>}
    <details><summary>Choose models by operation</summary>
     {s.nodes.filter((n:any)=>["ingest","graph","matrix","synthesis","audit"].includes(n.kind)).map((n:any)=><label key={n.id}>{n.id}
       <select value={local?"local":n.route} disabled={busy||local} onChange={e=>act("route",{id:n.id,route:e.target.value})}>
         {Object.keys(s.models||{}).map(k=><option key={k} value={k}>{k} · {s.models[k]}</option>)}
       </select></label>)}
     <small>Each change saves to the canvas. The external literature survey runs in your chosen research service.</small>
    </details>
    <Budget track={team&&track} s={{...s,evaluation_route:local?"":evaluator}} guide={local?"local":guide} review={team?(local?"local":route):""} recover={recover} merge={merge} meaning={meaning} correct={correct&&team} coverage={coverage}/>
    <button disabled={busy||s.running} onClick={()=>act("review_start",{guided,track_criticisms:team&&track,objection_actions:team&&track,adaptive_search:team&&track&&adaptive,evaluation_route:team&&!local&&evaluator||null,guide_route:local?"local":guide||null,auto_correct:team&&correct,meaning_review:team&&correct&&meaning,claim_repair:team&&correct&&meaning&&patch,selective_recovery:team&&correct&&meaning&&merge&&recover,targeted_merge:team&&correct&&meaning&&merge,coverage_plan:!team&&coverage,team_route:team?(local?"local":route):undefined})}>Enable iterative review</button></section>:null
 const audit=s.nodes.find((n:any)=>n.id===id)?.kind==="audit"
 const draft=s.results[id]
 const teamStage=s.team_route&&s.nodes.find((n:any)=>n.id===id)?.kind==="synthesis"
 const repair=tip?.correction_attempt?s.attempts?.find((a:any)=>a.id===tip.correction_attempt)?.correction:null
 const report=tip?.team
 const evaluation=tip?.evaluation
 const section=audit?s.edges.find((e:any)=>e.target===id)?.source:id
 const claims=s.results[section]?.claims||[]
 const checklist=[...(s.attempts||[])].reverse().find((a:any)=>a.node===section&&a.status==="complete"&&a.evidence_checklist)?.evidence_checklist
 const history=s.rounds.filter((r:any)=>r.node===id)
 const exchanges=[...history].reverse().filter((r:any)=>r.version===entry?.version&&r.epoch===(s.epochs?.[id]||0)&&["answer","unanswered"].includes(r.choice))
 const exchange=exchanges.find((r:any)=>r.brief===priorBrief)||exchanges[0]
 const delta=s.comparisons?.[s.current_comparison?.[id]]
 const latest=history[history.length-1]
 const answering=latest?.version===entry?.version&&latest?.epoch===(s.epochs?.[id]||0)&&latest?.choice==="question"
 const lastExchange=[...history].reverse().find((r:any)=>r.choice!=="hold")
 const needsQuestion=s.guided&&!(lastExchange?.version===entry?.version&&lastExchange?.epoch===(s.epochs?.[id]||0)&&lastExchange?.choice==="answer")
 const refine=s.guided&&s.mode==="live"&&s.nodes.find((n:any)=>n.id===id)?.kind==="synthesis"
 const author=s.researcher_led&&entry&&s.nodes.find((n:any)=>n.id===id)?.kind==="synthesis"
 const saved=history.find((r:any)=>r.choice==="author"&&r.authored===entry?.version&&r.epoch===(s.epochs?.[id]||0))
 const waiting=s.nodes.find((n:any)=>s.review_queue[n.id]||n.status==="review")
 return <section className="group rn-round">
   <b>{s.mandatory_review?"Researcher review":"Iterative review"}</b>
   {entry&&s.mandatory_review&&<aside aria-live="polite"><strong>Questions asked · {entry.questions}</strong>
   <p>{answering?"Checking the selected evidence…":"Ask as many questions as you need. Each answer stays in history."}</p></aside>}
   {entry&&!answering&&!s.private&&exchanges.filter((r:any)=>r.brief).length>1&&<label>Revisit a question<select value={exchange.brief} onChange={e=>selectBrief(e.target.value)}>
     {exchanges.filter((r:any)=>r.brief).map((r:any)=><option key={r.brief} value={r.brief}>r{r.revision} · {r.query.slice(0,80)}</option>)}
   </select></label>}
   {entry&&exchange&&!answering&&<Guidance key={exchange.revision} row={exchange} state={s} id={id} act={act} busy={busy||s.running}/>}
   {s.claim_repair&&<small>Claim-only correction is active.</small>}
   <details><summary>Guide and estimated cost</summary>
    <p>Guide · {local?"Local":s.models?.[s.guide_route]||"Follow each operation"}</p>
    <Budget track={s.track_criticisms} s={s} guide={s.guide_route||""} review={s.team_route||""} recover={s.selective_recovery} merge={s.targeted_merge} meaning={s.meaning_review} correct={s.auto_correct} coverage={s.coverage_plan}/>
   </details>
   {!entry&&waiting&&waiting.id!==id&&<button onClick={()=>open(waiting.id)}>Review {names[waiting.kind as Kind]}</button>}
   {s.reviewed[id]&&<small>Reviewed version · {s.reviewed[id].slice(0,10)}</small>}
   {history.length>0&&<details open={!!entry&&s.mandatory_review}><summary>Review history ({history.length})</summary>{history.map((r:any,i:number)=>
    <article key={i}><small>r{r.revision} · {r.actor} · {r.choice} {r.assessment&&" · "+r.assessment}</small>
    {r.unverified_reply&&<details open><summary>Unverified ChatGPT reply</summary><pre>{r.unverified_reply}</pre></details>}
    {r.advice&&<p>{r.actor} suggestion · {r.advice.recommendation} · {r.advice.why}</p>}
    {r.path&&<p>Researcher choice · {r.path} {r.brief}</p>}
    {r.unverified&&<details><summary>Unverified report · check original sources before Gate A</summary><pre>{JSON.stringify(r.unverified,null,2)}</pre></details>}
    {r.suggestion&&<p>{r.suggestion.question} {r.suggestion.answer} {r.suggestion.correction}</p>}<p>{r.reason}</p>{r.direction&&<p>Direction · {r.direction}</p>}{r.proposal&&<details><summary>Researcher proposal</summary>{Object.entries(r.proposal).map(([k,v])=><p key={k}><b>{k}</b> · {String(v)}</p>)}</details>}
    {r.evidence?.map((item:any)=><details key={item.id}><summary>{item.id===r.passage_id?"Selected · ":""}{item.title} · {item.locator}</summary><blockquote>{item.quote}</blockquote><small>{item.id} · {item.version.slice(0,10)}</small></details>)}
    <small>{r.at} · version {r.version.slice(0,10)}</small>{r.responses&&r.suggestion?.responses&&<details><summary>Criticism decisions</summary><ResponseReview report={r.suggestion.responses} saved={r.responses}/></details>}{r.uncertainty&&<details><summary>Uncertainty review · {r.uncertainty.choice}</summary><Uncertainty notes={r.uncertainty.notes} issues={r.uncertainty.issues}/></details>}{r.coverage&&<details><summary>Evidence decisions</summary>{r.coverage.items.map((v:any)=><p key={v.id}>{v.point} · {r.coverage.decisions[v.id].choice} {r.coverage.decisions[v.id].reason}</p>)}</details>}<Cited state={s} id={r.passage_id}/></article>)}</details>}
   {checklist&&<details><summary>Last generation checklist · {checklist.length} passages</summary>
    <p>Model suggestions from the last full generation. Recheck against current sources.</p>
    {checklist.map((v:any)=><article key={v.span}><p>{v.point}</p><p>{v.limit}</p><blockquote>{v.quote}</blockquote><Cited state={s} id={v.passage_id}/></article>)}</details>}
   {delta&&<section className="rn-delta stack">
    <small>Compared with revision {delta.base_revision}</small>
    <strong>Evidence coverage · {delta.verdict}</strong>
    {delta.selection&&<p><b>{{retain:"Prefer previous",propose:"Review proposed improvement",recheck:"Recheck current audit"}[delta.selection.choice as "retain"|"propose"|"recheck"]}</b> · {delta.selection.reason}</p>}
    {delta.lost.length>0&&<p className="error">Recheck {delta.lost.join(", ")}. Some items were removed or replaced.</p>}
    {delta.claim_reviews?.map((v:any)=><details key={v.original.id}>
      <summary>{v.choice==="replace"?"Proposed change":"Kept original"} · {v.original.locator}</summary>
      <p><b>Earlier</b> {v.original.text}</p><p><b>Proposed</b> {v.proposal.text}</p>
      <blockquote>{v.proposal.quote}</blockquote><Cited state={s} id={v.original.passage_id}/>
      <p>{v.reason}</p><p><b>Second check</b> {v.verification.reason}</p>{v.guard&&<p>{v.guard}</p>}
    </details>)}
    <details><summary>Compare versions</summary>
      {Object.entries(delta.counts).map(([label,counts]:[string,any])=><p key={label}>{label} · {counts[0]} → {counts[1]}</p>)}
      {delta.removed.map((v:string,i:number)=><p key={i}><b>Earlier</b> {v}</p>)}
      {delta.added.map((v:string,i:number)=><p key={i}><b>Revised</b> {v}</p>)}
    </details>
    <small>Coverage cannot establish accuracy. Check each change against its source.</small>
   </section>}
   {teamStage&&<section className="rn-delta stack">
    <strong>Research team</strong>
    {s.mode!=="live"&&<p>Preview only. Live review runs the six roles on the section and review routes.</p>}
    {report&&<>
      <details><summary>Planner · {report.questions.length} questions</summary><ol>{report.questions.map((q:string,i:number)=><li key={i}>{q}</li>)}</ol></details>
      <details><summary>Evidence researchers · {report.reports.length} passages</summary>{report.reports.map((v:any)=><article key={v.passage_id}><p>{v.point}</p><blockquote>{v.quote}</blockquote><p>{v.limit}</p><Cited state={s} id={v.passage_id}/></article>)}</details>
      <details><summary>Alternative interpretation</summary><p>{report.alternative.interpretation}</p><p>{report.alternative.unknown}</p>{report.alternative.evidence.map((pid:string)=><Cited key={pid} state={s} id={pid}/>)}</details>
      {report.uncertainty&&<Uncertainty notes={report.uncertainty} issues={report.uncertainty_issues}/>}
      <details open><summary>Adversarial review</summary><p>{report.challenge.objection}</p><p><b>Proposed test</b> {report.challenge.test}</p>{report.challenge.evidence.map((pid:string)=><Cited key={pid} state={s} id={pid}/>)}</details>
    </>}
    {draft&&<details><summary>Chair’s section · current version</summary><p>{draft.text}</p>{["limitations","gaps","hypotheses","tests"].map(field=><p key={field}><b>{field}</b> · {draft[field]?.join(" ")||"Missing"}</p>)}</details>}
    {tip?.omissions?.length>0&&<article><b>Numbers to recheck</b><p>These values appear in the selected excerpts and are absent from claims citing the same passage. Check whether each matters.</p>
      {tip.omissions.map((v:any)=><div key={v.passage_id}><strong>{v.quantities.join(" · ")}</strong><Cited state={s} id={v.passage_id}/></div>)}</article>}
    {evaluation?<article><strong>Evaluator · {evaluation.verdict}</strong>{evaluation.model_verdict&&evaluation.model_verdict!==evaluation.verdict&&<p>The model suggested {evaluation.model_verdict}. The design checks require revision.</p>}<p>{evaluation.reason}</p><p>{evaluation.action}</p>
      {evaluation.opportunity&&<div className="rn-evidence stack"><b>First comparison · {evaluation.opportunity.kind}</b>
      {evaluation.opportunity.holds.map((v:string)=><p key={v}>{v}</p>)}
      <small>Check the interpretation yourself before choosing a hypothesis.</small></div>}
      {evaluation.evidence.map((pid:string)=><Cited state={s} id={pid} key={pid}/>)}</article>:s.mode==="live"&&draft&&<p>No evaluator assessment for this version. Review manually or request a fresh revision.</p>}
    {draft&&!draft.gaps?.length&&<small>No structured gap. Check whether the limitations identify an unresolved comparison.</small>}
   </section>}
   {repair&&<Correction record={repair} state={s}/>}
   {author&&s.role==="reviewer"&&<ResearcherProposal key={entry.version+"-"+(s.epochs?.[id]||0)} state={s} act={act} busy={busy||answering} id={id} saved={saved}/>}
   {entry&&<form className="stack" key={s.revision} onSubmit={e=>{
     e.preventDefault()
     const command=(e.nativeEvent as SubmitEvent).submitter?.getAttribute("value")
     const data=new FormData(e.currentTarget)
     const assistant=command==="assistant"?data.get("assistant"):"local"
     const choice=command==="assistant"?"question":command
     const assessment=new FormData(e.currentTarget).get("assessment")
     if(choice==="question")selectBrief("")
     if(choice)void act("review_round",{id,local_advice:command==="assistant",assistant,local_model:assistant==="local"?data.get("local_model")||null:null,confirm_hosted:command==="assistant"&&data.has("confirm_hosted"),direction:new FormData(e.currentTarget).get("direction"),section_only:new FormData(e.currentTarget).has("sectionOnly"),responses:choice==="accept"?responseChoices(tip?.responses,new FormData(e.currentTarget)):undefined,refinement:choice==="accept"&&refine?hypothesisFields(new FormData(e.currentTarget)):undefined,coverage:choice==="accept"?decisions(new FormData(e.currentTarget),s.coverage?.[id]):undefined,reviewed_meaning:new FormData(e.currentTarget).has("reviewed_meaning"),uncertainty_choice:new FormData(e.currentTarget).get("uncertainty_choice"),reviewed_team:new FormData(e.currentTarget).has("reviewed_team"),claim_ids:choice==="claims"?new FormData(e.currentTarget).getAll("claim"):undefined,reviewed_losses:new FormData(e.currentTarget).has("reviewed_losses"),assessment:choice==="accept"||choice==="revise"?assessment:null,version:entry.version,choice,passage_id:passage,reason:new FormData(e.currentTarget).get("reason")})
   }}>
     <small>Paused · {entry.version.slice(0,10)}</small>
     <strong>{tip?.question||entry.question}</strong>
     {!answering&&<button type="button" disabled={busy||s.running} onClick={e=>{
       const box=e.currentTarget.form?.elements.namedItem("reason") as HTMLTextAreaElement
       if(!box.value)box.value=tip?.question||entry.question
       box.focus()
     }}>Use suggested question</button>}
     {repair?.meaning&&!answering&&<button type="button" disabled={busy||s.running} onClick={e=>{
       const box=e.currentTarget.form?.elements.namedItem("reason") as HTMLTextAreaElement
       if(!box.value)box.value=repair.recovery?.meaning?.question||repair.merge?.meaning?.question||repair.meaning.question
       box.focus()
     }}>Use guide’s comparison question</button>}
     {needsQuestion&&<small>Ask and answer a question about this version before continuing.</small>}
     {draft?.gaps?.length>0&&draft.gap_evidence?.length!==draft.gaps.length&&<p className="error">A research gap lacks an evidence link. Revise the section before sign-off.</p>}
     {draft?.claims?.map((c:any)=><details key={c.id}><summary>Check claim · {c.locator}</summary><p>{c.text}</p><blockquote>{c.quote}</blockquote><Cited state={s} id={c.passage_id}/></details>)}
     {audit&&draft?.blockers?.length>0&&<p className="error">{draft.blockers.length} audit blockers. Continuing cannot authorise sign-off.</p>}
     {tip&&<div className="rn-evidence">
       {tip.original&&<p><b>Under review</b> {tip.original}</p>}
       {tip.quote&&<><b>Source excerpt</b><blockquote>{tip.quote}</blockquote><Cited state={s} id={tip.passage_id}/></>}
       <p><b>Model assessment</b> {tip.answer}</p>
       {tip.correction&&<p><b>Suggested action</b> {tip.correction}</p>}
     </div>}
     {answering&&<blockquote>{latest.actor} asked · {latest.reason}</blockquote>}
     <label>Evidence for this round<select value={passage||""} onChange={e=>pick(e.target.value)}>{sources.map((p:any)=><option key={p.id} value={p.id}>{p.label}</option>)}</select></label>
     {passage&&<Cited state={s} id={passage}/>}
     {delta&&s.role==="reviewer"&&<label>Revision assessment
       <select name="assessment" defaultValue=""><option value="">Compare before continuing</option>
       {["improved","unchanged","weaker","mixed","uncertain"].map(x=><option value={x} key={x}>{x}</option>)}</select>
     </label>}
     {s.role==="reviewer"&&<EvidenceCoverage state={s} id={id}/>}
     {tip?.responses&&<ResponseReview report={tip.responses} editable={s.role==="reviewer"}/>}
     {s.researcher_led&&s.role==="reviewer"&&!audit&&!author&&<label>Direction for downstream assistants (optional)<textarea name="direction" maxLength={800} placeholder="Which interpretation should be retained or excluded?"/><small>Shared with downstream model routes on acceptance. Private reviews stay local.</small></label>}
     {author&&!saved&&s.mode==="live"&&!draft.hypotheses.length&&<label><input type="checkbox" name="sectionOnly"/> Withhold the hypothesis and review an evidence section only</label>}
     <label>Review response<textarea disabled={busy||s.running} required maxLength={1600} name="reason" placeholder={answering?"Answer using the selected evidence":"What supports or challenges this version?"}/></label>
     {s.mandatory_review&&<AssistantChoice s={s} disabled={busy||s.running||answering}/>}
     <button value={answering?"answer":"question"} disabled={busy||s.running||(s.mandatory_review&&answering)}>{s.mandatory_review?"Challenge or ask for evidence":answering?"Record answer":"Ask a question"}</button>
     {s.role==="reviewer"?<>
       {repair?.meaning&&<>
        <label><input type="checkbox" name="reviewed_meaning"/> I checked the changes against the evidence and explained my choice in the review response.</label>
        {repair.decision.choice==="propose"&&<button value="original" disabled={busy||s.running||answering}>Reopen original for review</button>}
        {repair.can_reopen&&<button value="proposal" disabled={busy||s.running||answering}>{repair.merge?"Reopen first correction for review":"Reopen held revision for review"}</button>}
        <small>Continue with the {repair.decision.choice==="propose"?"proposed revision":"original draft"} or request a new revision. Neither action signs the section.</small>
       </>}
       {teamStage&&s.mode==="live"&&report?.uncertainty&&!!draft?.hypotheses?.length&&<UncertaintyDecision issues={report.uncertainty_issues}/>}
       {teamStage&&s.mode==="live"&&<label><input type="checkbox" name="reviewed_team"/> I reviewed the evaluator status and explained my decision above.</label>}
       {delta?.lost.length>0&&<label><input type="checkbox" name="reviewed_losses"/> I checked what was removed or replaced and explained my decision above.</label>}
       {s.mode==="live"&&claims.length>0&&<fieldset className="stack"><legend>Revise selected claims</legend>
        <small>Choose up to eight claims. Each uses two model calls on the section route, followed by a stage review. Other text stays fixed. Review the result before rerunning the audits.</small>
        {claims.map((c:any)=><label key={c.id}><input type="checkbox" name="claim" value={c.id}/> {c.text}</label>)}
        <button value="claims" disabled={busy||s.running||answering}>Check selected claims</button>
       </fieldset>}
       {!audit&&delta?.selection&&delta.before!==delta.after&&<button value="retain" disabled={busy||s.running||answering}>Restore previous for review</button>}
       {s.mandatory_review&&<button value="hold" disabled={busy||s.running||answering}>Record hold and stay here</button>}
       <button value="revise" disabled={busy||s.running||answering}>{audit?"Revise the section and recheck":"Request revision and rerun"}</button>
       {refine&&!needsQuestion&&<Hypothesis d={draft}/>}
       <button className="primary" value="accept" disabled={busy||s.running||answering||needsQuestion}>Continue with this version</button>
       <small>Live revisions send your response to the generation route. Audit revisions return to synthesis. Changes invalidate downstream reviews.</small></>:<small>Sam can request a revision or continue.</small>}
   </form>}
 </section>
}
