// T04/T05 controlled exercise. Disposable gate actions carry no human authority.
import assert from "node:assert/strict";
import { appendFileSync, writeFileSync } from "node:fs";
import { chromium } from "playwright";

const [, , folder, port, mode] = process.argv;
const origin = "http://127.0.0.1:" + port;
const browser = await chromium.launch({ channel: "chrome", args: [
  "--disable-background-networking", "--disable-sync",
  // Chrome takes the last features switch. Preserve Playwright's startup network restrictions.
  // Suppress online hash-prefix lookups only in this disposable, localhost-only profile.
  "--disable-features=AutofillServerCommunication,OptimizationHints,NetworkTimeServiceQuerying," +
    "AimEnabled,PreconnectToSearch,MediaRouter,SafeBrowsingHashPrefixRealTimeLookups",
  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1",
  "--log-net-log=" + folder + "/app/chrome-netlog.json",
] });
const context = await browser.newContext({ serviceWorkers: "block" });
const log = { fixture: "controlled mixed uploads and test account actions", requests: 0, external: 0 };
let control = true;
// The client uses HTTP polling. Fail closed if a future feature starts a socket.
await context.routeWebSocket("**/*", async ws => {
  log.external++;
  appendFileSync(folder + "/browser.jsonl", JSON.stringify({
    at: new Date().toISOString(), type: "websocket", dest: "redacted", blocked: true, control
  }) + "\n");
  await ws.close();
});
await context.route("**/*", async route => {
  const req = route.request(), local = new URL(req.url()).origin === origin;
  appendFileSync(folder + "/browser.jsonl", JSON.stringify({
    at: new Date().toISOString(), method: req.method(), type: req.resourceType(),
    dest: local ? origin : "external", blocked: !local, control
  }) + "\n");
  if (control) log.controlBlocked = !local;
  else if (!local) log.external++;
  else log.requests++;
  return local ? route.continue() : route.abort();
});
const page = await context.newPage();
page.setDefaultTimeout(6000);
const button = name => page.getByRole("button", { name, exact: true });
const state = () => page.evaluate(async () => {
  const response = await fetch("/api/projects/" + sessionStorage.getItem("rn-project"),
    { headers: { Authorization: "Bearer " + sessionStorage.getItem("rn-token") } });
  if (!response.ok) throw Error("Project read failed");
  return response.json();
});
async function act(action, payload = {}, expected = 200) {
  const { id, revision } = await state();
  const result = await page.evaluate(async ({id, action, revision, payload}) => {
    const response = await fetch("/api/projects/" + id, {
      method: "POST",
      headers: {
        Authorization: "Bearer " + sessionStorage.getItem("rn-token"),
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ revision, action, payload })
    });
    return {
      code: response.status,
      warning: response.status === 422 && (await response.json()).detail === "Acknowledge the evidence warnings"
    };
  }, {id, action, revision, payload});
  assert.equal(result.code, expected, action + " unexpected HTTP status");
  return result;
}
async function waitUntilStopped(pauseAt) {
  for (let n = 0; n < 240; n++) {
    const s = await state();
    if (!s.running) return s;
    if (pauseAt && !s.paused && s.active?.node === pauseAt) await act("pause");
    await page.waitForTimeout(250);
  }
  throw Error("Worker did not stop");
}
function summarizeReceipt(r) {
  const fields = ["id","task","run_id","provider","gateway","status","route","model","elapsed_ms","tokens","private","live"];
  return Object.fromEntries(fields.map(k => [k,r[k]]));
}
async function draftAndExclude(match, sample) {
  const test = log.draftExercise = {
    simulatedReviews: true, adjudication: "withheld", citationOpened: false, exclusionVerified: false
  };
  const before = await state();
  const reason = "Automated test on two fixed inputs. No human approval.";
  test.stage = "evidence branches";
  await act("resume");
  let s = await waitUntilStopped();
  test.draftRun = s.run_id;
  test.warningCount = s.reconciliation?.warnings.length;
  test.blockerCount = s.reconciliation?.blockers.length;
  test.rules = s.results.graph?.rules.length;
  const claims = new Map(s.sources.flatMap(src =>
    src.passages.map(p => [p.id, p.claim_id])));
  const crossLinks = s.results.graph?.edges.filter(edge =>
    [...claims.values()].includes(edge.target) && claims.get(edge.passage_id) !== edge.target
  ) ?? [];
  test.crossSourceClaimLinks = crossLinks.map(edge => edge.type);
  if (test.blockerCount === 0 && test.rules === 0) {
    test.stage = "warning review";
    if (test.warningCount) {
      await page.reload();
      await page.getByTestId("node-gateB").click();
      const notes = page.locator("details.rn-raw").filter({hasText: "review notes"});
      await notes.locator("summary").click();
      const shown = JSON.parse(await notes.locator("pre").innerText());
      assert.deepEqual(shown, s.reconciliation.warnings);
      const labels = {measures: "measurement", qualifies: "qualification"};
      const expected = crossLinks.filter(e => labels[e.type]);
      test.visibleCrossClaimWarnings = expected.filter(e => shown.some(w =>
        w.includes(e.target) && w.includes(labels[e.type]) && w.includes(e.locator)
      )).length;
      assert.equal(test.visibleCrossClaimWarnings, expected.length, "Missing cross-claim warnings");
    }
    test.stage = "synthesis";
    await act("rules", { rules: [], reason: "Automated check. No comparison in either test input." });
    if (test.warningCount) {
      const revision = (await state()).revision;
      const refusal = await act("approve", { id:"gateB", reason, ack:false }, 422);
      const unchanged = await state();
      test.warningAcknowledgementEnforced = refusal.warning && unchanged.revision === revision
        && !unchanged.approvals.gateB && !unchanged.running;
      assert.ok(test.warningAcknowledgementEnforced);
    }
    await act("approve", { id:"gateB", reason, ack:true });
    s = await waitUntilStopped("synthesis");
    const draft = s.results.synthesis;
    const receipt = s.receipts.find(r => r.task === "synthesis");
    test.liveDraft = Boolean(draft && !draft.fixture && receipt?.live && receipt.status === "complete");
    test.draftAbstained = draft?.abstained;
    const cite = draft?.claims.find(c => c.passage_id === match.id);
    if (test.liveDraft && cite) {
      test.stage = "citation";
      await page.reload();
      await page.getByTestId("node-synthesis").click();
      const pass = page.locator(".rn-pass").filter({ hasText: match.id });
      await pass.locator("summary").first().click();
      test.citationOpened = cite.source_id === match.source_id && cite.locator === match.locator
        && sample.includes(cite.quote) && (await pass.locator("blockquote").innerText()) === sample
        && (await pass.locator("p.muted").innerText()).includes(match.locator);
      await pass.getByText("Surrounding text",{exact:true}).click();
      test.contextOpened = (await pass.locator("details p").innerText()) === sample;
    }
  }
  test.draftFailedNodes = Object.keys(s.errors);
  const knownErrors = new Set([
    "Duplicate id", "Duplicate claim_id", "Missing relationship endpoint",
    "Invalid relationship locator", "Missing paper in the alignment matrix",
    "Quote must match an exact passage span", "Invalid extraction or generation response"
  ]);
  test.attempts = s.attempts.map(({node,status,run_id,error}) => ({
    node, status, run_id, error: error ? (knownErrors.has(error) ? error : "redacted") : null
  }));
  test.stage = "exclusion";
  await act("reject", { id: match.source_id, passage: match.id });
  await act("exclude", { id: match.source_id });
  const invalidated = await state();
  assert.ok(!invalidated.approvals.gateA && !invalidated.approvals.gateB &&
    !invalidated.results.synthesis && invalidated.retrieval.length === 0);
  await act("run");
  await waitUntilStopped();
  await act("approve", { id:"gateA", reason });
  const fresh = await waitUntilStopped("matrix");
  test.exclusionRun = fresh.run_id;
  await page.reload();
  await page.getByTestId("node-gateA").click();
  await page.getByLabel("Search approved passages").fill(match.query);
  await button("Search BM25").click();
  await page.getByText("Insufficient evidence",{exact:true}).waitFor();
  const final = await state();
  const current = final.retrieval.at(-1);
  test.exclusionVerified = current.query === match.query && current.matches.length === 0
    && current.corpus !== before.results.gateA.corpus && current.corpus === final.results.gateA.corpus
    && !final.results.gateA.sources.includes(match.source_id)
    && final.results.gateA.sources.length === 1;
  test.receipts = final.receipts.map(summarizeReceipt);
  test.stage = "finished";
  assert.ok(test.exclusionVerified, "The stale passage was not removed");
  assert.ok(test.citationOpened && test.contextOpened, "No verified draft citation. See review.json");
  assert.ok(test.receipts.every(r => r.live && r.private && r.route === "local" && r.status === "complete"));
}
try {
  const probe = await context.newPage();
  await probe.goto("http://192.0.2.1/").catch(() => {});
  await probe.close();
  assert.equal(log.controlBlocked, true);
  control = false;
  await page.goto(origin);
  await page.getByTestId("node-ingest").waitFor();
  const metric = "Recall@5";
  const sample = "Construct: session retrieval. Metric: " + metric + ".";
  const question = "session retrieval";
  await page.evaluate(async ({sample,question}) => {
    const post = async (path, body, status = 200) => {
      const res = await fetch("/api/" + path, {method:"POST", headers: {
        Authorization: "Bearer " + sessionStorage.getItem("rn-token"),
        "Content-Type": "application/json"
      }, body: JSON.stringify(body)});
      if (res.status !== status) throw Error("Unexpected HTTP status " + res.status);
      return res.json();
    };
    let state = await post("projects", { name: "Controlled isolation rehearsal", private: false });
    const project = "projects/" + state.id;
    sessionStorage.setItem("rn-project", state.id);
    const act = async (action, payload = {}) => {
      state = await post(project, { revision: state.revision, action, payload });
    };
    if (!state.offline || state.hosted) throw Error("Invalid profile");
    await act("question", {question});
    await act("upload", {filename:"control.txt", data:btoa("Construct: rainfall. Metric: millimeters.")});
    await act("upload", {filename:"private.txt", data:btoa(sample), metadata:{private:true,doi:"10.18653/v1/2026.acl-long.1232"}});
    if (!state.private || state.sources[0].private || !state.sources[1].private) throw Error("Expected mixed sources");
    await act("verify", {id:state.sources[1].id});
    const blocked = await post(project, {revision:state.revision, action:"route", payload:{id:"matrix",route:"frontier"}},422);
    if (!blocked.detail.includes("local")) throw Error("Missing policy refusal");
    const denied = await fetch("/api/" + project + "/export/trace", {headers:{Authorization:"Bearer " + sessionStorage.getItem("rn-token")}});
    if (denied.status !== 422) throw Error("Private export available");
    for (const id of ["matrix","graph","synthesis","audit"]) await act("route",{id,route:"local"});
    await act("mode",{mode:"live"});
    sessionStorage.setItem("rn-token", (await post("session",{actor:"Sam"})).token);
    for (const {id} of state.sources) await act("resolve",{id,reason:"Controlled test source only. Automated identity fixture."});
    await act("run");
  }, {sample,question});
  Object.assign(log, { mixed: true, cloudRefused: true, traceRefused: true, reassigned: true });
  await page.reload();
  const s = await waitUntilStopped();
  log.run_id = s.run_id;
  log.registry = s.sources[1].check.status;
  const receipt = s.receipts[0];
  if (receipt) log.receipt = summarizeReceipt(receipt);
  assert.equal(log.registry, "skipped");
  assert.ok(receipt?.private && receipt.live && receipt.status === "complete" && receipt.route === "local");
  await page.reload();
  await page.locator('.react-flow__edge[data-id="e-ingest-gateA"]').focus();
  await page.keyboard.press("Enter");
  await button("JSON").click();
  const payload = JSON.parse(await page.locator(".inspector pre:visible").first().textContent());
  log.extractionOpened = payload.extraction.evidence.length > 0;
  log.metricFound = payload.extraction.evidence.some(e =>
    e.metric.toLowerCase().includes(metric.toLowerCase()));
  await page.getByTestId("node-gateA").click();
  await page.getByLabel("Decision reason").fill("Automated test on controlled text. No human approval.");
  await button("Approve corpus").click();
  await page.getByTestId("node-matrix").getByText("Running").waitFor();
  await button("Pause").click();
  await button("Resume").waitFor();
  await waitUntilStopped();
  await page.reload();
  await page.getByTestId("node-gateA").click();
  const query = page.getByLabel("Search approved passages");
  await query.fill("session retrieval");
  await button("Search BM25").click();
  await page.getByText("Show cited passage", {exact:true}).click();
  const match = (await state()).retrieval.at(-1).matches[0];
  assert.ok(match.method === "BM25" && match.rank === 1 && match.score > 0);
  assert.equal(match.id, s.sources[1].passages[0].id);
  assert.equal(await page.locator(".rn-pass blockquote").innerText(),sample);
  log.retrieval = { method: match.method, rank: match.rank, score: match.score, exactPassageOpened: true };
  await query.fill("astronomy");
  await button("Search BM25").click();
  await page.getByText("Insufficient evidence",{exact:true}).waitFor();
  log.abstained = true;
  await page.getByLabel("Note",{exact:true}).fill("Controlled passage checked in automated rehearsal.");
  await button("Post").click();
  await page.getByText("Controlled passage checked in automated rehearsal.",{exact:true}).waitFor();
  log.reviewNote = true;
  if (mode === "--draft") await draftAndExclude(match, sample);
  assert.ok(log.requests && !log.external && log.extractionOpened && log.metricFound);
} finally {
  await browser.close();
  writeFileSync(folder + "/review.json",JSON.stringify(log,null,2));
}
