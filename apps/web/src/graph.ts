export const names = {
  ingest: "Corpus Ingestion",
  gateA: "Gate A",
  matrix: "Theoretical Alignment Matrix",
  graph: "Knowledge Graph Extraction",
  gateB: "Gate B",
  synthesis: "Section Synthesis",
  audit: "Adversarial Stress-Testing",
  gateC: "Gate C", experiment: "Experimental Validation",
};

export type Kind = keyof typeof names;
type Operation = { id: string; kind: Kind };
type Link = { source: string; target: string };
export type Step = Operation & { x: number; y: number; status: string; route: string };
export type Wire = Link & { id: string };

const successors: Record<Kind, Kind[]> = {
  ingest: ["gateA"], gateA: ["matrix", "graph"], matrix: ["gateB"], graph: ["gateB"],
  gateB: ["synthesis"], synthesis: ["audit","experiment"], experiment:["gateC"], audit: ["gateC"], gateC: [],
};

// Editor feedback only. The server independently checks writes and run eligibility.
export function connectionIssue(
  nodes: Operation[], edges: Link[], source: string, target: string
): string | null {
  const from = nodes.find(n => n.id === source);
  const to = nodes.find(n => n.id === target);
  if (!from || !to) return "Select two existing nodes.";
  if (edges.some(e => e.source === source && e.target === target)) return "Already connected.";
  const reachable = new Set([target]);
  for (const id of reachable) {
    if (id === source) return "This connection would create a cycle.";
    for (const e of edges) if (e.source === id) reachable.add(e.target);
  }
  const next = successors[from.kind];
  if (!next.length) return "Gate C is the final review.";
  if (!next.includes(to.kind)) {
    return `Incompatible ports. Connect ${names[from.kind]} to ${next.map(k => names[k]).join(" or ")}.`;
  }
  return null;
}

export function executionIssue(nodes: Operation[], edges: Link[]): string | null {
  for (const kind of Object.keys(names) as Kind[]) {
    if (kind==="experiment") continue;
    if (!nodes.some(n => n.kind === kind)) return `Add ${names[kind]} before running.`;
  }
  for (const [index, e] of edges.entries()) {
    const issue = connectionIssue(nodes, edges.slice(0, index), e.source, e.target);
    if (issue) return issue;
  }
  for (const n of nodes) {
    if (n.kind==="synthesis"&&!edges.some(e=>e.source===n.id&&nodes.some(t=>t.id===e.target&&t.kind==="audit")))return "Connect every section to an auditor.";
    if (["experiment","audit"].includes(n.kind)&&edges.filter(e=>e.target===n.id).length>1)return "Select one section per check.";
    if (n.kind !== "ingest" && !edges.some(e => e.target === n.id)) {
      return `Connect the input of ${names[n.kind]} before running.`;
    }
    if (n.kind !== "gateC" && !edges.some(e => e.source === n.id)) {
      return `Connect the output of ${names[n.kind]} before running.`;
    }
  }
  return null;
}

type Change = { field: string; before: unknown; after: unknown };

function entries(value: object): Record<string, unknown> {
  if (Array.isArray(value) && value.every(item => typeof item?.id === "string")) {
    const keyed = Object.fromEntries(value.map(item => [item.id, item]));
    if (Object.keys(keyed).length === value.length) return keyed;
  }
  return Object.fromEntries(Object.entries(value));
}

const context = new Set(["actor", "role", "history", "projects", "revision"]);

export function differences(before: unknown, after: unknown): Change[] {
  const changes: Change[] = [];
  function compare(field: string, left: unknown, right: unknown) {
    if (Object.is(left, right)) return;
    if (left && right && typeof left === "object" && typeof right === "object" &&
        Array.isArray(left) === Array.isArray(right)) {
      const a = entries(left);
      const b = entries(right);
      for (const key of new Set([...Object.keys(a), ...Object.keys(b)])) {
        if (!field && context.has(key)) continue;
        compare(field ? `${field}.${key}` : key,
          Object.hasOwn(a, key) ? a[key] : undefined,
          Object.hasOwn(b, key) ? b[key] : undefined);
      }
      return;
    }
    changes.push({ field, before: left, after: right });
  }
  compare("", before, after);
  return changes;
}
