import {test,expect} from "@playwright/test"
import {readFile} from "node:fs/promises"
test("T58 · Compare competing predictions with a passage and retain the reasoning",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const p=page.locator(".ra")
 await p.getByRole("button",{name:"Two-way review"}).click()
 await p.getByLabel("Comparison run").selectOption("M46")
 const a={strategy:"scope",id:"a",round:1,decision:"tie",proposal:{hypothesis:"A yields superior accuracy",test:"Compare A with B",falsifier:"Parity refutes A",conclusion:"Fixed",quote1:"A source"},audit:{strength:"Precise",limitation:"More data",quote:"A source",source:"S1"},reviews:[],warnings:[],blocks:[],questions:["Which evidence?"],prediction:{direction:"higher",comparator:"B",outcome:"accuracy",missing:[]}}
 const b={...a,id:"b",strategy:"rival",proposal:{...a.proposal,hypothesis:"B performs better"}}
 await p.getByLabel("Local comparison packet").setInputFiles({name:"Alternatives.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify([{question:"Which?",pending:["Q1"],sources:{S1:"A source"},options:[a,b],final:null}]))})
 await p.getByLabel("Explore this proposal").first().check()
 await p.getByLabel("Review rationale").fill("Tighter control")
 const save=p.getByRole("button",{name:"Save review note"})
 await expect(save).toBeDisabled()
 await p.getByLabel("Which evidence?").fill("Check S1 independently")
 await p.getByLabel("What distinguishes these alternatives?").fill("The direction reverses")
 const download=page.waitForEvent("download")
 await save.click()
 const note=JSON.parse(await readFile(await (await download).path(),"utf8"))
 expect(note).toMatchObject({approved:false,preference:"a",comparison:"b",answers:[{question:"Which evidence?",answer:"Check S1 independently"}]})
})
