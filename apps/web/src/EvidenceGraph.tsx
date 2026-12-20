/** M14 · S02–03, W13. Read-only projection of the selected evidence artifact. */
import {useEffect, useId, useRef, useState} from "react";
import {BookOpen, CircleAlert, FileText, Lightbulb, Network, Quote, Shapes, TestTube2} from "lucide-react";
import "./EvidenceGraph.css";

const icons = {
  paper: BookOpen, passage: FileText, claim: Quote, construct: Shapes,
  hypothesis: Lightbulb, experiment: TestTube2, contradiction: CircleAlert,
};
const colors = {
  "derived-from":"#536987", supports:"#076e63", contradicts:"#b43729",
  qualifies:"#8e5909", measures:"#6842aa",
};
type Vertex = {id:string; type:keyof typeof icons; label:string};
type Relation = {source:string; target:string; type:keyof typeof colors; passage_id:string; locator:string};
type Passage = {id:string; source_id:string; claim_id:string; locator:string; text:string; rejected?:boolean};
type Source = {id:string; title:string; passages:Passage[]; rejected?:string[]; excluded?:boolean; admitted?:boolean};
type Point = {x:number;y:number};
type Props = {state:{sources:Source[]}; graph:{nodes:Vertex[];edges:Relation[]}; selected:string; initialEdge?:number; onSelect:(id:string)=>void};

const incident = (e:Relation, id:string)=>e.source===id || e.target===id;
const readable = (type:string)=>type[0].toUpperCase()+type.slice(1).replace("-", " ");
const column = (n:Vertex)=>n.type==="paper"?0:n.type==="passage"?1:n.type==="claim"?2:3;
const step = 260, row = 96, half = 92;

// Layout by type and original node order. Cyclic evidence remains inspectable.
function arrange(nodes:Vertex[]){
  const lanes=[0,1,2,3].map(i=>nodes.filter(n=>column(n)===i)).filter(lane=>lane.length);
  const height=Math.max(172,Math.max(...lanes.map(l=>l.length))*row+18);
  const points=new Map<string,Point>();
  lanes.forEach((lane,i)=>lane.forEach((n,j)=>{
    points.set(n.id,{x:(i+.5)*step,y:height/2+(j-(lane.length-1)/2)*row});
  }));
  return {points,width:lanes.length*step,height};
}

function connection(a:Point,b:Point){
  const side=Math.sign(b.x-a.x);
  if(!side){
    const right=a.x+half;
    if(a.y===b.y) return `M ${right} ${a.y-16} c 40 -22 40 52 0 32`;
    return `M ${right} ${a.y} C ${right+40} ${a.y}, ${right+40} ${b.y}, ${right} ${b.y}`;
  }
  const from=a.x+side*half,to=b.x-side*half,mid=(from+to)/2;
  if(Math.abs(b.x-a.x)>step){
    // Cross-column links use the clear space above the source row.
    const y=a.y-45;
    return `M ${from} ${a.y} Q ${from+side*24} ${a.y} ${from+side*24} ${y}
      L ${to-side*24} ${y} Q ${to-side*24} ${b.y} ${to} ${b.y}`;
  }
  return `M ${from} ${a.y} C ${mid} ${a.y}, ${mid} ${b.y}, ${to} ${b.y}`;
}

export function EvidenceGraph({state,graph,selected,initialEdge,onSelect}:Props){
  const [focus,setFocus]=useState(false);

  const chart=useRef<HTMLDivElement>(null);
  const inspector=useRef<HTMLDivElement>(null);
  const current=useRef<HTMLButtonElement>(null);
  const uid=useId();
  const {nodes,edges}=graph;
  const byId=new Map(nodes.map(n=>[n.id,n]));
  // A trace from another branch or revision may name a node absent here.
  const active=selected?byId.get(selected):nodes.find(n=>n.type==="claim")??nodes[0];
  const id=active?.id??"";
  const counts=new Map<string,number>();
  const names=new Map(nodes.map(n=>{
    const ordinal=(counts.get(n.type)??0)+1;
    counts.set(n.type,ordinal);
    return [n.id,readable(n.type)+" "+ordinal] as const;
  }));
  const citations=new Map<string,{p:Passage;title:string}>();
  for(const source of state.sources){
    if(source.excluded || source.admitted===false)continue;
    for(const p of source.passages){
      if(p.source_id===source.id && !p.rejected && !source.rejected?.includes(p.id)){
        citations.set(p.id,{p,title:source.title});
      }
    }
  }
  function evidence(e:Relation){
    const citation=citations.get(e.passage_id);
    const a=byId.get(e.source), b=byId.get(e.target);
    if(!citation || !a || !b || byId.get(e.passage_id)?.type!=="passage" ||
       citation.p.locator!==e.locator || (a.type==="passage" && a.id!==citation.p.id) ||
       (b.type==="paper" && b.id!==citation.p.source_id))return;
    return citation;
  }
  const linkedPassages=new Set(edges.filter(e=>e.type==="derived-from" &&
    e.source===e.passage_id && evidence(e)?.p.source_id===e.target).map(e=>e.source));
  const grounded=new Set(edges.filter(e=>e.type==="supports" && e.source===e.passage_id &&
    linkedPassages.has(e.source) && evidence(e)?.p.claim_id===e.target).map(e=>e.target));
  const isolated=nodes.filter(n=>["construct","hypothesis","experiment"].includes(n.type)&&!edges.some(e=>e.source===n.id||e.target===n.id))
  const missing=nodes.filter(n=>n.type==="claim" && !grounded.has(n.id));
  const contrary=edges.filter(e=>e.type==="contradicts");
  const links=edges.filter(e=>incident(e,id));
  const keyOf=(e:Relation)=>JSON.stringify([e.source,e.type,e.target,e.passage_id,e.locator]);
  const [picked,pick]=useState<{id:string;key:string}|undefined>(()=>{
    const edge=initialEdge===undefined?undefined:edges[initialEdge];
    return edge&&edge.target===selected?{id:selected,key:keyOf(edge)}:undefined;
  });
  const chosen=(picked?.id===id && links.find(e=>keyOf(e)===picked.key)) ||
    links.find(e=>e.type==="contradicts") || links.find(e=>e.type==="qualifies" && e.target===id) ||
    links.find(e=>e.type==="supports") || links[0];
  const cite=chosen?evidence(chosen):active?.type==="passage"?citations.get(id):undefined;
  const label=(e:Relation)=>(names.get(e.source)??"Missing node")+" "+e.type.replace("-", " ")+" "+(names.get(e.target)??"missing node");
  const context=new Set(links.map(e=>e.passage_id));
  const near=(e:Relation)=>incident(e,id) || context.has(e.passage_id);
  const visibleEdges=focus?edges.filter(near):edges;
  const neighbors=new Set([id,...links.flatMap(e=>[e.source,e.target,e.passage_id])]);
  for(const e of edges)if(near(e)){neighbors.add(e.source);neighbors.add(e.target)}
  const visibleNodes=focus?nodes.filter(n=>neighbors.has(n.id)):nodes;
  const {points,width,height}=arrange(visibleNodes);

  // Move inside the map only. Keep the outer review panel anchored in place.
  useEffect(()=>{
    const box=chart.current, target=current.current;
    if(!box||!target)return;
    box.scrollLeft=target.offsetLeft+(target.offsetWidth-box.clientWidth)/2;
    box.scrollTop=target.offsetTop+(target.offsetHeight-box.clientHeight)/2;
  },[id,focus,width,height]);

  useEffect(()=>{
    if(inspector.current)inspector.current.scrollTop=0;
  },[id,chosen?.source,chosen?.target,chosen?.type,chosen?.passage_id]);

  const jump=(next:string)=>{pick(undefined);onSelect(next)};
  const picker=<select aria-label="Jump to evidence" value={id} onChange={e=>jump(e.target.value)}>
    {!active&&<option value="" disabled>Choose an available node</option>}
    {nodes.map(n=><option key={n.id} value={n.id}>{names.get(n.id)} · {n.label.slice(0,100)}</option>)}
  </select>;
  if(!active)return <section className="eg-map" aria-label="Knowledge graph">
    {selected&&<p className="error" role="alert">The selected node is missing from this graph revision.</p>}
    {nodes.length?<div className="eg-tools">Inspect another node{picker}</div>:
      <p className="notice">No evidence nodes in this graph revision.</p>}
  </section>;
  const inspect=(e:Relation)=>{
    const next=incident(e,id)?id:byId.has(e.target)?e.target:e.source;
    if(!byId.has(next))return;
    pick({id:next,key:keyOf(e)});
    if(next!==id)onSelect(next);
  };
  return <section className="eg-map" aria-label="Knowledge graph">
    <div className="eg-tools">
      <span className="row"><Network aria-hidden="true"/><b>{nodes.length} nodes · {edges.length} links</b></span>
      {picker}
      <label><input type="checkbox" checked={focus} onChange={e=>setFocus(e.target.checked)}/> Focus on selection</label>
    </div>
    <div className="eg-grid">
      <div className="eg-chart" ref={chart} role="group" aria-label="Evidence network">
        <div className="eg-surface" style={{height,minWidth:width*.38}}>
          <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" width="100%" height={height}>
            <defs>{Object.entries(colors).map(([name,color])=>
              <marker key={name} id={uid+name} markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="10" refX="12" refY="5" orient="auto">
                <path d="M0,0 L12,5 L0,10 Z" fill={color}/>
              </marker>)}</defs>
            {visibleEdges.map((e,i)=>{
              const a=points.get(e.source),b=points.get(e.target);
              if(!a||!b)return null;
              const d=connection(a,b);
              return <g key={i} role="button" tabIndex={0} aria-label={label(e)+" · "+e.locator}
                aria-pressed={chosen===e} className={near(e)?"eg-link":"eg-link eg-faint"}
                onClick={()=>inspect(e)} onKeyDown={key=>{
                  if(key.key==="Enter"||key.key===" "){key.preventDefault();inspect(e)}
                }}>
                <title>{label(e)+" · "+e.locator}</title>
                <path className="eg-hit" d={d} stroke="transparent" strokeWidth="16"/>
                <path d={d} stroke={colors[e.type]} vectorEffect="non-scaling-stroke" strokeWidth={chosen===e?3:1.8}
                  strokeDasharray={e.type==="contradicts"?"6 4":undefined} markerEnd={`url(#${uid+e.type})`}/>
              </g>;
            })}
          </svg>
          {visibleNodes.map(n=>{
            const point=points.get(n.id)!, Icon=icons[n.type];
            const text=names.get(n.id)+" · "+n.label;
            return <button type="button" key={n.id} ref={n.id===id?current:null}
              className={"eg-node eg-"+n.type+(neighbors.has(n.id)?"":" eg-faint")}
              aria-pressed={n.id===id} aria-label={text} onClick={()=>jump(n.id)} title={text}
              style={{top:point.y-38,left:(point.x-half)/width*100+"%",width:2*half/width*100+"%"}}>
              <b><Icon aria-hidden="true"/>{names.get(n.id)}
                {missing.includes(n)&&<CircleAlert aria-label="Missing evidence path"/>}</b>
              <span>{n.label}</span>
            </button>;
          })}
        </div>
      </div>
      <div className="eg-panel" ref={inspector} aria-live="polite">
        <span className="eyebrow">{names.get(id)}</span>
        <h4>{active.label}</h4>
        {missing.includes(active)&&<p className="error">Missing evidence path. Check the paper, passage and supporting link.</p>}
        {!links.length?<p className="notice">No recorded relationships for this node.</p>:
          <label>Evidence relationship
            <select aria-label="Evidence relationship" value={links.indexOf(chosen)} onChange={e=>inspect(links[Number(e.target.value)])}>
              {links.map((e,i)=><option key={i} value={i}>{label(e)}</option>)}
            </select>
          </label>}
        {chosen&&<div className="row eg-route">
          <button type="button" disabled={!byId.has(chosen.source)} onClick={()=>jump(chosen.source)}>{names.get(chosen.source)??"Missing node"}</button>
          <b style={{color:colors[chosen.type]}}>{chosen.type.replace("-", " ")} →</b>
          <button type="button" disabled={!byId.has(chosen.target)} onClick={()=>jump(chosen.target)}>{names.get(chosen.target)??"Missing node"}</button>
        </div>}
        {chosen?.type==="contradicts"&&<p className="notice">Contrary evidence. Check that both studies measured the same outcome under comparable conditions.</p>}
        {chosen?.type==="qualifies"&&<p className="notice">This passage limits how far the claim can be applied. Compare the conditions and outcomes.</p>}
        {cite?<><strong>{cite.title} · {cite.p.locator}</strong><blockquote>{cite.p.text}</blockquote></>:
          chosen&&<p className="error">The relationship has no matching passage at its recorded location.</p>}
      </div>
    </div>
    <div className="eg-legend">
      {Object.keys(colors).map(k=>{
        const type=k as keyof typeof colors;
        const total=edges.filter(e=>e.type===type).length;
        return total?<span key={type} style={{color:colors[type]}}><i/>{readable(type)} · {total}</span>:null;
      })}
    </div>
    {isolated.map(n=><button key={n.id} type="button" onClick={()=>jump(n.id)}>Unlinked concept · {n.label}</button>)}
    {!!(missing.length||contrary.length)&&<div className="row">
      {missing.map(n=><button key={n.id} type="button" className="danger" onClick={()=>jump(n.id)}>Missing evidence path · {names.get(n.id)}</button>)}
      {contrary.map((e,i)=><button key={i} type="button" className="danger" onClick={()=>inspect(e)}>Review · {label(e)}</button>)}
    </div>}
    <small>Arrows describe evidence relationships. The separate workflow canvas controls execution. A connected claim still needs human review.</small>
  </section>;
}
