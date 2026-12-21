type Issues = Record<string,string>

export function Uncertainty({notes:n,issues={}}:{notes:Record<string,string>,issues?:Issues}){
 return <article className="rn-evidence stack">
  <strong>What else could explain the result?</strong>
  <small>Proposed comparison · No experiment has run through this review.</small>
  <p><b>Rival explanation</b> {n.rival}</p>
  <p><b>Possible confounder</b> {n.confounder}</p>
  <p><b>How it could change the conclusion</b> {n.bias}</p>
  <p><b>Hold constant</b> {n.control}</p>
  <strong>Smallest informative comparison</strong>
  <p>{n.pilot}</p><p><b>Measure</b> {n.endpoint}</p>
  <p><b>If the hypothesis holds</b> {n.primary_prediction}</p>
  <p><b>If the rival holds</b> {n.rival_prediction}</p>
  <p><b>How to interpret the result</b> {n.decision}</p>
  <p><b>Resources to confirm</b> {n.resources}</p>
  {Object.entries(issues).map(([id,why])=><p key={id} className="error">{id} · {why}</p>)}
  <small>Check that the proposed controls are possible and that the predictions really differ. What observation would leave both explanations open?</small>
 </article>
}

export function UncertaintyDecision({issues={}}:{issues?:Issues}){
 return <label>Uncertainty review
  <select name="uncertainty_choice" defaultValue="">
   <option value="">Decide before continuing</option>
   <option value="propose" disabled={Object.keys(issues).length!==0}>Keep this comparison as a proposal</option>
   <option value="unresolved">Leave unresolved · section review only</option>
  </select>
  <small>Explain your decision in the review response. If unresolved, withhold the guided hypothesis or request a revision. Neither choice authorises an experiment.</small>
 </label>
}
