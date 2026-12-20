import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  Background, Handle, MarkerType, Position, ReactFlow, ReactFlowProvider, useReactFlow,
  useViewport, type Edge, type Node, type NodeProps, type XYPosition,
} from "@xyflow/react";
import {
  ArrowRight, BookOpen, Box, CheckCircle2, ChevronLeft, Circle, CircleAlert, CircleDashed,
  CircleDot, CirclePause, CirclePlay, Clock3, Cpu, FilePenLine, Files, GitBranch, GitPullRequest,
  GripVertical, Maximize2, Minus, Network, PanelLeft, PanelRight, Plus, RefreshCcw,
  FlaskConical, ScanLine, ShieldCheck, SlidersHorizontal, Table2, Trash2, Workflow,
} from "lucide-react";
import type { Act, State } from "./api";
import { Dialog } from "./History";
import { connectionIssue, names, type Kind, type Step, type Wire } from "./graph";

const operations: Kind[] = ["ingest", "matrix", "graph", "synthesis", "audit", "experiment"];
const gates = { gateA: "Corpus acceptance", gateB: "Evidence acceptance", gateC: "Final sign-off" };
const icons = {
  ingest: Files, matrix: Table2, graph: Network, synthesis: FilePenLine,
  experiment: FlaskConical, audit: ShieldCheck, gateA: BookOpen, gateB: ScanLine, gateC: ShieldCheck,
};
const statuses: Record<string, [typeof Circle, string]> = {
  ready: [CirclePlay, "Ready"],
  waiting: [CircleDashed, "Waiting"],
  running: [CircleDot, "Running"],
  complete: [CheckCircle2, "Complete"],
  approved: [CheckCircle2, "Approved"],
  failed: [CircleAlert, "Failed"],
  stale: [RefreshCcw, "Stale"],
  review: [Clock3, "In review"],
};

function StepIcon({ kind }: { kind: Kind }) {
  const Icon = icons[kind];
  return kind in gates
    ? <span className="diamond"><strong>{kind.at(-1)}</strong></span>
    : <span className={`step-icon ${kind}`}><Icon /></span>;
}

type Port = [Position, string?];
const { Top, Bottom, Left, Right } = Position;
const ports: Record<Kind, { input?: Port; output?: Port }> = {
  ingest: { output: [Right] },
  gateA: { input: [Left], output: [Bottom, "38%"] },
  matrix: { input: [Top], output: [Bottom, "38%"] },
  graph: { input: [Top, "62%"], output: [Bottom] },
  gateB: { input: [Top, "62%"], output: [Right] },
  synthesis: { input: [Left], output: [Bottom] },
  experiment: { input:[Top], output:[Left] },
  audit: { input: [Top], output: [Left] },
  gateC: { input: [Right] },
};

type CardNode = Node<Step, "step">;
function StepCard({ data, selected }: NodeProps<CardNode>) {
  const { kind, status, route, id } = data;
  const { input, output } = ports[kind];
  const gate = kind in gates;
  const [Status, label] = statuses[status] ?? [Circle, status];
  return <div data-testid={`node-${id}`} className={`step ${gate ? "gate" : ""} ${selected ? "active" : ""}`}>
    {input && <Handle type="target" position={input[0]} style={{ left: input[1] }} />}
    {kind === "gateB" && <Handle type="target" position={Top} id="matrix" style={{ left: "38%" }} />}
    <div className="step-head">
      <StepIcon kind={kind} />
      <strong>{gate && <small>{names[kind]}</small>}
        {gate ? gates[kind as keyof typeof gates] : names[kind]}
      </strong>
      {!gate && <span className="sequence">0{operations.indexOf(kind) + 1}</span>}
    </div>
    <div className="step-footer">
      <span className={`step-status ${status}`}><Status />{label}</span>
      {gate ? <span><ShieldCheck />Human review</span>
        : <span>{route === "deterministic" ? <Box /> : <Cpu />}{route}</span>}
    </div>
    {output && <Handle type="source" position={output[0]} style={{ left: output[1] }} />}
    {kind === "gateA" && <Handle type="source" position={Bottom} id="graph" style={{ left: "62%" }} />}
  </div>;
}

const nodeTypes = { step: StepCard };
const fitOptions = { padding: 0.11, maxZoom: 1.18 };

function ZoomBar() {
  const { zoomIn, zoomOut, zoomTo, fitView } = useReactFlow();
  const { zoom } = useViewport();
  return <div className="zoombar">
    <button title="Zoom out" onClick={() => zoomOut()}><Minus /></button>
    <button title="Actual size" onClick={() => zoomTo(1)}>{Math.round(zoom * 100)}%</button>
    <button title="Zoom in" onClick={() => zoomIn()}><Plus /></button>
    <button title="Fit view" onClick={() => fitView(fitOptions)}><Maximize2 /></button>
  </div>;
}

type CanvasProps = {
  state: State;
  act: Act;
  selected: string;
  select: (id: string) => void;
  busy: boolean;
  history: () => void;
  template: () => void;
  report: (message: string) => void;
  children: ReactNode;
};

export function Canvas(props: CanvasProps) {
  return <ReactFlowProvider><Editor {...props} /></ReactFlowProvider>;
}

function Editor({ state, act, selected, select, busy, history, template, report, children }: CanvasProps) {
  const nodes: Step[] = state.nodes;
  const wires: Wire[] = state.edges;
  const [palette, setPalette] = useState(() => window.innerWidth >= 1060);
  const [inspector, setInspector] = useState(() => window.innerWidth >= 780);
  const [dialog, setDialog] = useState<"connect" | "remove" | null>(null);
  const [issue, setIssue] = useState("");
  const [moving, setMoving] = useState<{ id: string; position: XYPosition } | null>(null);
  const flow = useReactFlow<CardNode>();
  const canvas = useRef<HTMLDivElement>(null);
  const step = nodes.find(n => n.id === selected);
  const wire = wires.find(e => e.id === selected);
  const removable = !!wire || (step && !step.kind.startsWith("gate"));
  const label = step ? names[step.kind] : wire ? "Connection" : "Project";
  const branch = step?.kind === "matrix" ? "Alignment" : step?.kind === "graph" ? "Knowledge" : "Main";

  // Fit after panel, viewport or topology changes. Panning and dragging stay under user control.
  useEffect(() => {
    const observer = new ResizeObserver(() => { void flow.fitView(fitOptions); });
    observer.observe(canvas.current!);
    return () => observer.disconnect();
  }, [flow, nodes.length]);

  function inspect(id: string) {
    select(id);
    setInspector(true);
    if (window.innerWidth < 1060) setPalette(false);
  }

  function save(steps: Step[], edges: Wire[]) {
    return act("graph", {
      nodes: steps.map(({ id, kind, x, y }) => ({ id, kind, x, y })),
      edges: edges.map(({ id, source, target }) => ({ id, source, target })),
    });
  }

  async function add(kind: Kind, point?: XYPosition) {
    if (!operations.includes(kind) || busy) return;
    const id = `${kind}-${crypto.randomUUID().slice(0, 8)}`;
    const same = nodes.find(n => n.kind === kind);
    let x = point ? Math.round(point.x - 137) : same?.x ?? 0;
    const y = point ? Math.round(point.y - 54) : same?.y ?? (kind==="experiment"?688:0);
    if (!point) {
      while (nodes.some(n => Math.abs(n.x - x) < 294 && Math.abs(n.y - y) < 128)) x += 350;
    }
    const sections=nodes.filter(n=>n.kind==="synthesis")
    const links=kind==="experiment"?[...wires,...(sections.length===1?[{id:"in-"+id,source:sections[0].id,target:id}]:[]),{id:"out-"+id,source:id,target:"gateC"}]:wires
    if (await save([...nodes, { id, kind, x, y, status: "waiting", route: "" }], links)) inspect(id);
  }

  async function connect(source: string, target: string) {
    const problem = connectionIssue(nodes, wires, source, target);
    if (problem) {
      if (dialog === "connect") setIssue(problem);
      else report(problem);
      return;
    }
    const id = `e-${crypto.randomUUID().slice(0, 12)}`;
    const saved = await save(nodes, [...wires, { id, source, target }]);
    setDialog(null);
    if (saved) inspect(id);
  }

  async function remove() {
    if (!removable || busy) return;
    const saved = await save(nodes.filter(n => n.id !== selected),
      wires.filter(w => w.source !== selected && w.target !== selected && w.id !== selected));
    setDialog(null);
    if (saved) select("");
  }

  async function move(id: string, point: XYPosition) {
    const x = Math.round(point.x);
    const y = Math.round(point.y);
    try {
      if (!nodes.some(n => n.id === id && n.x === x && n.y === y)) {
        await save(nodes.map(n => n.id === id ? { ...n, x, y } : n), wires);
      }
    } finally {
      setMoving(null);
    }
  }

  const cards: CardNode[] = nodes.map(n => ({
    id: n.id, type: "step", data: n, selected: selected === n.id,
    position: moving?.id === n.id ? moving.position : { x: n.x, y: n.y },
    ariaLabel: `${names[n.kind]}, ${n.status}`,
    ariaRole: "button",
    width: 274, height: 108,
  }));
  const edges: Edge[] = wires.map(e => {
    const source = nodes.find(n => n.id === e.source)!;
    const target = nodes.find(n => n.id === e.target)!;
    const active = selected === e.id;
    const stroke = active ? "#008478" : "#8595a6";
    return {
      ...e, type: "smoothstep", selected: active,
      sourceHandle: source.kind === "gateA" && target.kind === "graph" ? "graph" : null,
      targetHandle: target.kind === "gateB" && source.kind === "matrix" ? "matrix" : null,
      markerEnd: { type: MarkerType.ArrowClosed, color: stroke, width: 16, height: 16 },
      style: { stroke, strokeWidth: active ? 2.5 : 1.8 },
      ariaLabel: `Inspect ${names[source.kind]} to ${names[target.kind]}`,
      animated: source.status === "running",
      interactionWidth: 24, pathOptions: { borderRadius: 12 },
    };
  });

  const review = nodes.find(n => n.status === "review");
  const [Status, status] = state.paused ? [CirclePause, "Paused"]
    : state.running ? [CircleDot, "Running"]
    : review ? [Clock3, `${names[review.kind]} review`]
    : nodes.some(n => n.status === "failed") ? [CircleAlert, "Failed"]
    : nodes.some(n => n.status === "stale") ? [RefreshCcw, "Stale"]
    : nodes.some(n => n.kind === "gateC" && n.status === "approved") ? [CheckCircle2, "Signed"]
    : [CirclePlay, "Idle"];

  return <main className="editor">
    {palette && <aside className="palette" aria-label="Node library">
      <div className="row spread panel-heading"><h2>Node library</h2>
        <button className="icon-button" title="Hide library" onClick={() => setPalette(false)}><ChevronLeft /></button>
      </div>
      <div className="palette-list">
        <h3 className="eyebrow">Operations</h3>
        {operations.map(kind =>
          <button key={kind} className="library-item" aria-label={`Add ${names[kind]}`}
            title={`Drag onto canvas or click to add ${names[kind]}`} draggable={!busy}
            onDragStart={e => e.dataTransfer.setData("application/x-research-node", kind)}
            disabled={busy} onClick={() => add(kind)}>
            <StepIcon kind={kind} />{names[kind]}<GripVertical />
          </button>)}
        <h3 className="eyebrow">Review gates</h3>
        {nodes.filter(n => n.kind in gates).map(({ id, kind }) =>
          <button className="library-item gate-link" key={id} onClick={() => inspect(id)}>
            <StepIcon kind={kind} />{gates[kind as keyof typeof gates]}
          </button>)}
        <h3 className="eyebrow">Templates</h3>
        <button className="library-item" onClick={template} disabled={busy}>
          <Workflow /> Literature review <Plus />
        </button>
      </div>
      <button className="project-settings" onClick={() => inspect("")}><SlidersHorizontal />Project settings</button>
    </aside>}
    <section className="graph-area" aria-label="Workflow canvas">
      <div className="canvas-top">
        {!palette && <button className="icon-button" title="Show library"
          onClick={() => setPalette(true)}><PanelLeft /></button>}
        <span className="row branch"><GitBranch />{branch}</span>
        <button data-testid="revision" onClick={history}>Revision {state.revision}</button>
        <span className="row run-status"><Status />{status}</span>
        {!inspector && <button title="Show inspector" className="icon-button"
          onClick={() => inspect(selected)}><PanelRight /></button>}
      </div>
      <div className="flow" ref={canvas} onKeyDownCapture={e => {
        const id = (e.target as Element).closest("[data-id]")?.getAttribute("data-id");
        if (!id) return;
        if (e.key === "Enter" || e.key === " ") inspect(id);
        if (e.key === "Delete" && removable && selected === id) setDialog("remove");
      }}>
        <ReactFlow nodes={cards} edges={edges} nodeTypes={nodeTypes} nodesDraggable={!busy}
          nodesConnectable={!busy} fitView fitViewOptions={fitOptions} minZoom={0.15} maxZoom={2}
          deleteKeyCode={null} multiSelectionKeyCode={null} panOnScroll
          onNodeClick={(_, n) => inspect(n.id)}
          onEdgeClick={(_, e) => inspect(e.id)}
          onPaneClick={() => { if (window.innerWidth < 1060) setPalette(false); }}
          onNodeDrag={(_, n) => setMoving({ id: n.id, position: n.position })}
          onNodeDragStop={(_, n) => move(n.id, n.position)}
          onNodesChange={changes => {
            for (const c of changes) {
              if (c.type === "position" && c.position && c.dragging === undefined && !busy) {
                void move(c.id, c.position);
              }
            }
          }}
          onDrop={e => {
            e.preventDefault();
            const kind = e.dataTransfer.getData("application/x-research-node") as Kind;
            void add(kind, flow.screenToFlowPosition({ x: e.clientX, y: e.clientY }));
          }}
          onDragOver={e => e.preventDefault()}
          onConnect={e => connect(e.source, e.target)}>
          <Background gap={18} size={1.1} color="#cbd5da" />
        </ReactFlow>
      </div>
      <div className="canvas-bottom">
        <ZoomBar />
        <button title="Connect nodes" aria-label="Connect nodes" disabled={busy}
          onClick={() => { setDialog("connect"); setIssue(""); }}>
          <GitPullRequest /><span>Connect</span>
        </button>
      </div>
    </section>
    {inspector && <aside className="inspector" aria-label="Inspector">
      <div className="row panel-heading">
        <h2>Inspector</h2>
        <button title="Remove selection" className="icon-button" aria-label="Remove selection"
          disabled={!removable || busy} onClick={() => setDialog("remove")}><Trash2 /></button>
        <button title="Hide inspector" className="icon-button"
          onClick={() => setInspector(false)}><PanelRight /></button>
      </div>
      <div className="inspector-body">{children}</div>
    </aside>}
    {dialog === "connect" && <Dialog title="Connect nodes" close={() => setDialog(null)}>
      <form className="stack" onChange={() => setIssue("")} onSubmit={event => {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        void connect(String(data.get("source")), String(data.get("target")));
      }}>
        <p>Choose an output and the node that should receive it.</p>
        {["source", "target"].map(port =>
          <label key={port}>{port === "source" ? "From node" : "To node"}
            <select name={port} defaultValue={port === "source" && step ? step.id : ""} required>
              <option value="" disabled>Select node</option>
              {nodes.map(n => <option value={n.id} key={n.id}>
                {names[n.kind]} {n.id !== n.kind ? `· ${n.id}` : ""}
              </option>)}
            </select>
          </label>)}
        {issue && <p role="alert" className="error">{issue}</p>}
        <button className="primary" disabled={busy}>Add connection <ArrowRight /></button>
      </form>
    </Dialog>}
    {dialog === "remove" && <Dialog title={`Remove ${label}?`} close={() => setDialog(null)}>
      <p>{step ? "This also removes its connections. " : ""}You can restore this revision from history.</p>
      <footer className="row modal-actions">
        <button onClick={() => setDialog(null)}>Cancel</button>
        <button className="danger" disabled={busy} onClick={remove}>Remove</button>
      </footer>
    </Dialog>}
  </main>;
}
