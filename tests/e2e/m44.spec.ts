import {test,expect} from "@playwright/test"
test("T56 · distinguish missing evidence from an open research question",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Two-way review"}).click()
 await expect(panel.getByLabel("Comparison run")).toHaveValue("M44")
 const candidate={strategy:"scope",id:"a",round:1,proposal:{hypothesis:"A improves B",test:"Matched test"},audit:{strength:"Precise",limitation:"Needs evidence",quote:"Example",source:"S1",findings:[{disposition:"proposal",claim:"A improves B",field:"hypothesis",reason:"Prediction only",cited:false,source:"",quote:"",confirmation:null}]},reviews:[],warnings:[],blocks:[],requests:["Specify the population"]}
 await panel.getByLabel("Local comparison packet").setInputFiles({name:"Alternatives.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify([{question:"Test?",pending:["Q1"],sources:{S1:"Example passage"},options:[candidate],final:"a"}]))})
 await expect(panel.getByText("Specify the population",{exact:false})).toBeVisible()
 await panel.getByText("Inspect claim decisions").click()
 await expect(panel.getByText("Prediction only",{exact:false})).toBeVisible()
 await expect(panel.getByRole("radio").first()).toBeEnabled()
})
