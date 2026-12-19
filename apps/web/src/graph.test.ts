import { describe, expect, it } from "vitest";
import { connectionIssue, executionIssue, differences, type Kind } from "./graph";

// M1 · S01–04, W01–05. Drafts can be disconnected. Runs must review both branches.
const kinds: Kind[] = ["ingest", "gateA", "matrix", "graph", "gateB", "synthesis", "audit", "gateC"];
const nodes = kinds.map(kind => ({ id: kind as string, kind }));
const edges = [
  ["ingest", "gateA"], ["gateA", "matrix"], ["gateA", "graph"],
  ["matrix", "gateB"], ["graph", "gateB"], ["gateB", "synthesis"],
  ["synthesis", "audit"], ["audit", "gateC"],
].map(([source, target]) => ({ source, target }));

describe("edge validation", () => {
  it("accepts both branches and their merge, including multiple operations of a type", () => {
    expect(executionIssue(nodes, edges)).toBeNull();
    const extra = { id: "m2", kind: "matrix" as const };
    expect(executionIssue([...nodes, extra], [
      ...edges, { source: "gateA", target: "m2" }, { source: "m2", target: "gateB" },
    ])).toBeNull();
  });

  it("keeps incomplete or disconnected branches from running", () => {
    expect(executionIssue(nodes, edges.slice(1))).toBeTruthy();
    expect(executionIssue(nodes.filter(n => n.kind !== "matrix"),
      edges.filter(e => e.source !== "matrix" && e.target !== "matrix"))).toBeTruthy();
    expect(executionIssue([...nodes, { id: "m2", kind: "matrix" }], edges)).toBeTruthy();
  });

  it.each([
    ["ingest", "matrix"], ["graph", "synthesis"], ["synthesis", "gateC"],
    ["graph", "matrix"], ["ingest", "missing"], ["matrix", "gateB"],
  ])("rejects bypass, incompatible, dangling or duplicate %s → %s", (source, target) => {
    expect(connectionIssue(nodes, edges, source, target)).toBeTruthy();
  });

  it("identifies direct and transitive cycles", () => {
    expect(connectionIssue(nodes, edges, "audit", "audit")).toMatch(/cycle/i);
    expect(connectionIssue(nodes, edges, "audit", "gateA")).toMatch(/cycle/i);
  });
});

describe("comparison", () => {
  it("compares content by stable object ID and excludes session-only metadata", () => {
    const before = { revision: 1, actor: "Alex", nodes: [
      { id: "s", route: "local" }, { id: "m", route: "specialist" },
    ] };
    const after = { revision: 2, actor: "Sam", nodes: [
      { id: "m", route: "specialist" }, { id: "s", route: "frontier" },
    ] };
    expect(differences(before, after)).toEqual([{ field: "nodes.s.route", before: "local", after: "frontier" }]);
  });

  it("retains added and removed evidence, including explicit nulls", () => {
    expect(differences({ results: { old: null } }, { results: { new: 0 } })).toEqual(
      expect.arrayContaining([
        { field: "results.old", before: null, after: undefined },
        { field: "results.new", before: undefined, after: 0 },
      ]));
  });
});
