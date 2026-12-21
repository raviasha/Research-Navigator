import {test,expect} from "@playwright/test"
import {readFile} from "node:fs/promises"
test("T57 · a tradeoff stays with the researcher",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Two-way review"}).click()
 await expect(panel.getByLabel("Comparison run")).toHaveValue("M45")
 const candidate={strategy:"scope",id:"a",round:1,decision:"tradeoff",delta:{testability:1,support:-0.5},screen:{total:60,dimensions:{testability:2,support:1},ratings:[{score:60,reason:"Specific outcome"},{score:60,reason:"Less support"}]},proposal:{hypothesis:"A improves B",test:"Matched test",conclusion:"Held fixed"},audit:{strength:"Precise",limitation:"Needs evidence",quote:"Example",source:"S1"},reviews:[],warnings:[],blocks:[],requests:["Specify the population"]}
 await panel.getByLabel("Local comparison packet").setInputFiles({name:"Alternatives.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify([{question:"Test?",pending:["Q1"],sources:{S1:"Example passage"},options:[candidate],final:null}]))})
 await expect(panel.getByText("Researcher choice needed")).toBeVisible()
 await expect(panel.getByText("Held fixed").first()).toBeVisible()
 await expect(panel.getByText("+1",{exact:true})).toBeVisible()
 await expect(panel.getByText("-0.5",{exact:true})).toBeVisible()
 await panel.getByRole("radio").first().check()
 await panel.getByLabel("Review rationale").fill("Investigate the testable effect")
 const download=page.waitForEvent("download")
 await panel.getByRole("button",{name:"Save review note"}).click()
 const note=JSON.parse(await readFile(await (await download).path(),"utf8"))
 expect(note.approved).toBe(false)
 expect(note.proposal.conclusion).toBe("Held fixed")
 expect(note.preference).toBe("a")
})
