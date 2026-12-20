/** M14 · W13 · S02/S03 · The map follows stored evidence, without inferring new edges. */
import {renderToStaticMarkup} from "react-dom/server";
import {expect, test} from "vitest";
import {EvidenceGraph} from "./EvidenceGraph";

type Props = Parameters<typeof EvidenceGraph>[0];
const passage = {id:"p", source_id:"s", claim_id:"c", locator:"Page 4", text:"Reviewed excerpt, 12%."};
const source = {id:"s", title:"Training study", passages:[passage]};
const nodes:Props["graph"]["nodes"] = [
  {id:"s",type:"paper",label:source.title},
  {id:"p",type:"passage",label:passage.locator},
  {id:"c",type:"claim",label:"Documentation was faster."},
];
const edges:Props["graph"]["edges"] = [
  {source:"p",target:"s",type:"derived-from",passage_id:"p",locator:passage.locator},
  {source:"p",target:"c",type:"supports",passage_id:"p",locator:passage.locator},
];
function render(graph:Props["graph"], sources:Props["state"]["sources"]=[source], selected="c"){
  return renderToStaticMarkup(<EvidenceGraph state={{sources}} graph={graph} selected={selected} onSelect={()=>{}}/>);
}

test("opens a selected claim with exact evidence and keyboard-accessible links",()=>{
  const html=render({nodes,edges});
  expect(html).toContain('aria-label="Evidence relationship"');
  expect(html).toContain('aria-label="Claim 1 · Documentation was faster."');
  expect(html).toContain("<title>Passage 1 supports Claim 1 · Page 4</title>");
  expect(html).toContain("Reviewed excerpt, 12%.");
  expect(html).toContain("Page 4");
  expect(html).not.toContain("Missing evidence path");
});

test("a missing selection from another branch never opens a substitute claim",()=>{
  const html=render({nodes,edges},[source],"other-branch");
  expect(html).toContain("The selected node is missing from this graph revision.");
  expect(html).toContain('aria-label="Jump to evidence"');
  expect(html).toContain('value="c"');
  expect(html).not.toContain(passage.text);
  expect(html).not.toContain('aria-pressed="true"');
  expect(render({nodes,edges},[source],"")).toContain(passage.text);
});

test("an empty graph offers no substitute and distinguishes a missing selection",()=>{
  const empty={nodes:[],edges:[]};
  expect(render(empty,[],"")).toContain("No evidence nodes in this graph revision.");
  const html=render(empty,[],"gone");
  expect(html).toContain("The selected node is missing from this graph revision.");
  expect(html).not.toContain('aria-label="Jump to evidence"');
});

test("reports a missing path even when a contrary relationship exists",()=>{
  const html=render({nodes,edges:[edges[0],{...edges[1],type:"contradicts"}]});
  expect(html).toContain("Missing evidence path");
  expect(html).toContain("contradicts");
  expect(html).toContain("Reviewed excerpt, 12%.");
});

test("a superseded or excluded passage is never displayed as current evidence",()=>{
  for(const sources of [[{...source,excluded:true}],[{...source,rejected:["p"]}],[]]){
    const html=render({nodes,edges},sources);
    expect(html).not.toContain(passage.text);
    expect(html).toContain("Missing evidence path");
  }
  const wrong=render({nodes,edges:edges.map(edge=>({...edge,locator:"Other page"}))});
  expect(wrong).not.toContain(passage.text);
  expect(wrong).toContain("Missing evidence path");
});

test("keeps cyclic and typed evidence inspectable without turning it into a workflow",()=>{
  const html=render({
    nodes:[...nodes,{id:"t",type:"construct",label:"Diagnostic skill"}],
    edges:[
      ...edges,
      {...edges[1],type:"measures",target:"t"},
      {...edges[1],type:"qualifies",source:"t"},
      {...edges[1],type:"supports",source:"c"},
    ],
  },[source],"t");
  expect(html).toContain("Construct 1 · Diagnostic skill");
  expect(html).toContain("Passage 1 measures Construct 1");
  expect(html).toContain("Construct 1 qualifies Claim 1");
  expect(html).toContain("Claim 1 supports Claim 1");
  expect(html).not.toContain("Missing evidence path");
});

test("flags an invalid endpoint and an orphaned passage without inventing support",()=>{
  const html=render({nodes,edges:[{...edges[1],source:"gone"}]});
  expect(html).toContain("Missing evidence path");
  expect(html).toContain("Missing node");
  expect(html).not.toContain(passage.text);
  const isolated=render({nodes,edges:[]},[source],"p");
  expect(isolated).toContain("No recorded relationships");
  expect(isolated).toContain(passage.text);
});

test("M14 · Gate B can open the second of two conflicting passages for one claim",()=>{
  const graph:Props["graph"]={nodes:[...nodes,{id:"p2",type:"passage",label:"Page 7"}],edges:[
    ...edges,{...edges[1],type:"contradicts"},
    {...edges[1],source:"p2",passage_id:"p2",locator:"Page 7",type:"contradicts"}
  ]}
  const state={sources:[{...source,passages:[passage,{...passage,id:"p2",claim_id:"c2",locator:"Page 7",text:"Specifically requested passage."}]}]}
  const html=renderToStaticMarkup(<EvidenceGraph state={state} graph={graph} selected="c" initialEdge={3} onSelect={()=>{}}/>)
  expect(html).toContain("Specifically requested passage.")
  expect(html).not.toContain(passage.text)
})
