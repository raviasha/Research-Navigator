import {test,expect} from "@playwright/test"

test("T51 · distinguish matched retrieval and independent evaluation",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Adaptive evidence"}).click()
 await expect(panel.getByText("Same evidence, separate evaluator")).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-039")
 await expect(panel.getByText("RA-039 · Separate blinded evaluator")).toBeVisible()
})
