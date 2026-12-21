import { test, expect } from "@playwright/test"
test("T46 · compare hypotheses and inspect a quotation hold",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Hypothesis quality"}).click()
 await expect(panel.getByText(/93.625/).first()).toBeVisible()
 await panel.getByText(/How should federated aggregation/).click()
 await expect(panel.getByText(/Check the original wording/)).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-018")
 await expect(panel.getByText(/RA-018 · Plan clarification/)).toBeVisible()
})
