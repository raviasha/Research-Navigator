import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState } from "react";
import {
  Compass, BookOpen, FileSearch, ArrowRight, ChartNoAxesColumn, Check, ChevronDown, CircleAlert, CircleCheck, ClipboardCheck, FilePen,
  FileText, FlaskConical, FolderOpen, History as HistoryIcon, Lightbulb, LockKeyhole,
  Network, Pause, Play, Plus, Radio, WifiOff, X,
} from "lucide-react";
import { command, createProject, getState, switchAccount, type Act, type State } from "./api";
import { ClaimPilot, Published, Start } from "./PilotLab";
import { Vader } from "./Vader";
import { Manuscript } from "./Manuscript";
import { Discovery } from "./Discovery";
import { Evidence, type Trace } from "./Evidence";
import { Canvas } from "./Canvas";
import { ConflictReview, Dialog, History, type Conflict } from "./History";
import { Inspector } from "./Inspector";
import { executionIssue, type Step } from "./graph";
import "@xyflow/react/dist/style.css";
import "./styles.css";

const sections = {
  Workflow: Network, Evidence: BookOpen, Discovery: Compass, Verify: FileSearch, Results: FileText, Opportunities: Lightbulb,
  Benchmark: ChartNoAxesColumn, Release: ClipboardCheck,
};
type Section = keyof typeof sections | "Start";
function entry():Section {
  if(location.hash==="#requirements")return "Release"
  return location.hash === "#evidence" ? "Evidence" : location.hash === "#discovery" ? "Discovery" : ["#verify","#reproduce","#vader"].includes(location.hash) ? "Verify" : location.hash === "#start" ? "Start" : "Workflow";
}
type Menu = "projects" | "account" | "history" | "mode";
type Project = { id: string; name: string };

function Brand() {
  return <div className="brand">
    <svg width="34" height="34" viewBox="0 0 36 36" fill="none" aria-hidden="true">
      <rect width="36" height="36" rx="10" fill="currentColor" />
      <circle cx="18" cy="18" r="11" stroke="white" strokeWidth="1.5" strokeDasharray="22 12.56" />
      <path d="M26.5 9.5 20.8 20.8 9.5 26.5 15.2 15.2Z" fill="#93f2d9" />
      <path d="M26.5 9.5 20.8 20.8 15.2 15.2Z" fill="white" />
      <circle cx="18" cy="18" r="1.8" fill="#126559" />
    </svg>
    <h1>Research Navigator</h1>
  </div>;
}

function App() {
  const [state, setState] = useState<State>(null);
  const [busy, setBusy] = useState(false);
  const [section, setSection] = useState<Section>(entry);
  const [published, publication] = useState(location.hash==="#vader"?"vader":location.hash==="#reproduce"?"figure":"");
  const [trace, traceTo] = useState<Trace>()
  const [selected, setSelected] = useState("ingest");
  const [menu, setMenu] = useState<Menu | null>(null);
  const [error, setError] = useState("");
  const [connectionLost, setConnectionLost] = useState(false);
  const [conflict, setConflict] = useState<Conflict | null>(null);
  const [review, setReview] = useState(false);
  const [retained, setRetained] = useState<unknown>(null);
  const [editing, setEditing] = useState<HTMLFormElement | null>(null);
  const [formRevision, setFormRevision] = useState(0);
  const pending = useRef(false);

  function install(value: State) {
    sessionStorage.setItem("rn-project", value.id);
    setState(value);
    setConnectionLost(false);
    setConflict(null);
    setReview(false);
    setEditing(null);
    setSelected(id => [...value.nodes, ...value.edges].some(item => item.id === id) ? id : "");
  }

  async function open(load: () => Promise<State>) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError("");
    try {
      const value = await load();
      install(value);
      setMenu(null);
      traceTo(undefined);
      setSection(["Discovery","Verify","Start","Evidence","Release"].includes(section) ? section : "Workflow");
      const target = new URLSearchParams(location.search).get("node");
      setSelected(value.nodes.find((n: Step) => n.id === target)?.id ?? value.nodes.find((n: Step) => n.kind === "ingest")?.id ?? "");
      setRetained(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
      pending.current = false;
    }
  }

  useEffect(() => {
    const linked = new URLSearchParams(location.search).get("project") || "";
    void open(() => getState(/^[a-f0-9]{32}$/.test(linked) ? linked : sessionStorage.getItem("rn-project") || undefined));
    const jump = () => { setSection(entry()); publication(location.hash==="#vader"?"vader":location.hash==="#reproduce"?"figure":""); };
    window.addEventListener("hashchange", jump);
    return () => window.removeEventListener("hashchange", jump);
  }, []);

  // Do not silently move a form to a different revision while someone is editing.
  useEffect(() => {
    if (!state || busy || menu || review || conflict) return;
    let stopped = false;
    let timer: number;
    const poll = async () => {
      try {
        const value = await getState(state.id);
        if (stopped || pending.current) return;
        setConnectionLost(false);
        if (value.revision > state.revision || value.actor !== state.actor) {
          if (editing?.isConnected) setConflict({ current: value });
          else install(value);
        } else if (value.projects.length !== state.projects.length) {
          setState({ ...state, projects: value.projects });
        }
      } catch {
        if (!stopped) setConnectionLost(true);
      } finally {
        if (!stopped) timer = window.setTimeout(poll, (state.running || state.manuscript?.running) ? 900 : 2400);
      }
    };
    timer = window.setTimeout(poll, (state.running || state.manuscript?.running) ? 900 : 2400);
    return () => { stopped = true; window.clearTimeout(timer); };
  }, [state, busy, menu, review, conflict, editing]);

  const act: Act = async (action, payload) => {
    if (pending.current) return null;
    pending.current = true;
    setBusy(true);
    setError("");
    try {
      const value = await command(state, action, payload);
      install(value);
      if (action === "restore") setFormRevision(value.revision);
      return value;
    } catch (err) {
      const { current, message } = err as Error & { current?: State };
      if (current) {
        setMenu(null);
        setConflict({ current, proposal: { action, payload: action === "discovery" || action === "pilot_lab" || action === "vader" || action.startsWith("manuscript_") ? { op: payload.op, note: "Reopen this step and select any local file again." } : payload } });
        setReview(true);
      } else setError(message);
      return null;
    } finally {
      setBusy(false);
      pending.current = false;
    }
  };

  function show(dialog: Menu) {
    setError("");
    setMenu(dialog);
  }
  function select(id: string) {
    if (selected !== id) setEditing(null);
    setSelected(id);
    setError("");
  }

  if (!state) return <main className="opening stack">
    <Brand />
    {error ? <>
      <p role="alert">{error}</p>
      <button disabled={busy} onClick={() => open(() => getState())}>Open demo project</button>
    </> : <p>Opening workflow…</p>}
  </main>;

  const paused = state.paused;
  const running = state.running && !paused;
  const live = state.mode === "live";
  const sources=()=>{ setSection("Workflow"); select(state.nodes.find((n: Step)=>n.kind==="ingest")?.id || ""); };
  function choose(next:Section){
    setError("");
    if(section!==next)setEditing(null);
    setSection(next);
    traceTo(undefined);
    if(next==="Verify")publication("");
  }
  const inspector = <div className="inspector-content" key={`${state.id}-${state.actor}-${selected}-${section}-${formRevision}`}
    onChangeCapture={event => setEditing((event.target as Element).closest("form"))}>
    {section === "Start" ? <Start select={choose} projects={()=>show("projects")}/> :
     section === "Evidence" ? <Evidence state={state} act={act} busy={busy} initial={trace}
       openNode={id=>{choose("Workflow");select(id)}}/> :
     section === "Verify" ? <>
       <div className="pl-top row">
         <button aria-pressed={!published} onClick={()=>publication("")}>Review a paper</button>
         <button aria-pressed={published==="figure"} onClick={()=>publication("figure")}>Reproduce a publication</button>
         <button aria-pressed={published==="vader"} onClick={()=>publication("vader")}>VADER lab</button>
       </div>
       {published==="vader" ? <Vader state={state} act={act} busy={busy}/> : published ? <Published state={state} act={act} busy={busy}/> :
        <Manuscript state={state} act={act} busy={busy} onSources={sources}>
          <ClaimPilot state={state} act={act} busy={busy}/>
        </Manuscript>}
     </> : section === "Discovery"
      ? <Discovery state={state} act={act} busy={busy} projects={()=>show("projects")}
          workflow={sources} />
      : <Inspector openNode={select} onTrace={target=>{choose("Evidence");traceTo(target)}} state={state} act={act} busy={busy} section={section} selected={selected} />}
  </div>;

  function run() {
    const issue = !running && executionIssue(state.nodes, state.edges);
    if (issue) return setError(issue);
    void act(running ? "pause" : paused ? "resume" : "run");
  }

  return <div className="app">
    <header className="masthead">
      <a href="#start" aria-label="Research Navigator home" title="Choose a research task" onClick={()=>choose("Start")}><Brand /></a>
      <button className="picker" aria-label="Projects" title="Projects" onClick={() => show("projects")} disabled={busy}>
        {state.private ? <LockKeyhole /> : <FolderOpen />}
        <span>{state.name}</span><ChevronDown />
      </button>
      <span className="spacer" />
      <span className="row saved">{connectionLost ? <><CircleAlert />Reconnecting</>
        : busy ? "Working…" : editing?.isConnected ? <><FilePen />Editing</> : <><CircleCheck />Saved</>}</span>
      <button className="history-trigger" aria-label="Revision history" title="Revision history" onClick={() => show("history")}>
        <HistoryIcon /><span>History</span>
      </button>
      <button className="account" aria-label="Switch account" onClick={() => show("account")} disabled={busy}>
        <span className="avatar">{state.actor[0]}</span>
        <span>{state.actor}<small>{state.role}</small></span><ChevronDown />
      </button>
    </header>
    <div className="toolbar">
      <nav aria-label="Project sections">
        {(Object.keys(sections) as (keyof typeof sections)[]).map(name => {
          const Icon = sections[name];
          return <button key={name} aria-current={section === name ? "page" : undefined}
          onClick={() => choose(name)}>
            <Icon />{name}
          </button>;
        })}
      </nav>
      {section === "Verify" && !published ? <div className="row run-tools">
        <small>Local review</small><button onClick={()=>show("mode")} disabled={busy}>{live?"Live":"Preview"}<ChevronDown/></button>
      </div> : ["Start","Discovery","Verify"].includes(section) ? <div className="row run-tools discovery-scope"><LockKeyhole/>Local processing</div> :
      <div className="row run-tools">
        {state.offline && <span className="row offline" title="External calls disabled"><WifiOff />Offline</span>}
        <button className={live ? "live" : "mode"} onClick={() => show("mode")} disabled={busy}
          title="Execution mode">
          {live ? <Radio /> : <FlaskConical />}{live ? "Live" : "Preview"}<ChevronDown />
        </button>
        <button className="primary run" onClick={run} disabled={busy}>
          {running ? <Pause /> : <Play />}
          {running ? "Pause" : paused ? "Resume" : "Run workflow"}
        </button>
      </div>}
    </div>

    {error && !menu && <div className="alert-line" role="alert">
      <CircleAlert />{error}<button title="Dismiss" className="icon-button" onClick={() => setError("")}><X /></button>
    </div>}
    {conflict && !review && <div className="alert-line">
      <strong>Revision {conflict.current.revision} is available.</strong>
      <button onClick={() => setReview(true)}>Compare changes</button>
    </div>}
    {retained != null && <div className="alert-line">
      <details><summary>Your previous proposal</summary><pre>{JSON.stringify(retained, null, 2)}</pre></details>
      <button onClick={() => setRetained(null)}>Dismiss</button>
    </div>}

    {section === "Workflow"
      ? <Canvas key={state.id} state={state} selected={selected} select={select} act={act}
          busy={busy} history={() => show("history")} template={() => show("projects")} report={setError}>
          {inspector}
        </Canvas>
      : <main key={section} className="workspace">{inspector}</main>}

    {menu === "projects" && <Dialog title="Projects" close={() => setMenu(null)}>
      <div className="stack projects">
        {state.projects.map((project: Project) => <button className="spread" key={project.id} disabled={busy}
          onClick={() => open(() => getState(project.id))}>
          <FolderOpen />{project.name}{project.id === state.id ? <Check /> : <ArrowRight />}
        </button>)}
      </div>
      <form className="stack new-project" onSubmit={e => {
        e.preventDefault();
        const values = new FormData(e.currentTarget);
        const name = String(values.get("name")).trim();
        if (!name) return setError("Enter a project name.");
        void open(() => createProject(name, values.has("private")));
      }}>
        <h3>New literature review</h3>
        <p className="muted">Researcher-led by default. Review evidence at each step, challenge the assistant and write your own hypothesis before the audits.</p>
        <label>Project name<input name="name" maxLength={100} required /></label>
        <label className="row"><input type="checkbox" name="private" /> Private, local processing only</label>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy} className="primary"><Plus /> Create project</button>
      </form>
    </Dialog>}
    {menu === "account" && <Dialog title="Switch demo account" close={() => setMenu(null)}>
      <p className="muted">This tab uses its own session. Open another tab to review together.</p>
      {["Alex", "Sam"].map(actor => <button key={actor} className="choice" disabled={busy}
        onClick={() => open(() => switchAccount(actor))}>
        <span className="avatar">{actor[0]}</span>
        {actor} · {actor === "Alex" ? "Author" : "Reviewer"}
        {state.actor === actor && <Check />}
      </button>)}
      {error && <p className="error" role="alert">{error}</p>}
    </Dialog>}
    {menu === "mode" && <Dialog title="Execution mode" close={() => setMenu(null)}>
      <p className="muted">Changing modes can invalidate results and approvals.</p>
      {["preview", "live"].map(mode => <button key={mode} className="choice" disabled={busy || state.running}
        onClick={async () => {
          if (state.mode === mode || await act("mode", { mode })) setMenu(null);
        }}>
        {mode === "live" ? <Radio /> : <FlaskConical />}
        <span><strong>{mode === "live" ? "Live" : "Preview"}</strong>
          <small>{mode === "preview" ? "Controlled fixtures. Cannot sign or pass a live check."
            : state.offline || state.private ? "Only approved local model routes are available."
              : "Use configured model routes. Hosted calls can incur charges."}</small>
        </span>{state.mode === mode && <Check />}
      </button>)}
      {state.running && <p>Wait for the run to finish before switching.</p>}
      {error && <p className="error" role="alert">{error}</p>}
    </Dialog>}
    {menu === "history" && <History state={state} act={act} busy={busy} close={() => setMenu(null)} />}
    {review && conflict && <ConflictReview base={state} conflict={conflict} close={() => setReview(false)}
      refresh={() => {
        // Remount forms on explicit reload. Never attach a previous decision to a new revision.
        const draft = editing && Array.from(new FormData(editing), ([field, value]) =>
          [field, value instanceof File ? value.name : value]);
        setRetained(state.actor === conflict.current.actor ? conflict.proposal ?? draft : null);
        setFormRevision(conflict.current.revision);
        install(conflict.current);
      }} />}
  </div>;
}

createRoot(document.getElementById("root")!).render(<App />);
