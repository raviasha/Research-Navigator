import {test,expect} from "@playwright/test"

test("T50 · inspect M38 outcomes and find their catalogue entries",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Objection outcomes"}).click()
 await expect(panel.getByText("What happened to the 100 objections?")).toBeVisible()
 await panel.getByText(/Inspect model assignments/).click()
 await expect(panel.getByText("Fresh assessment").first()).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-036")
 await expect(panel.getByText("RA-036 · Escalate unresolved decisions")).toBeVisible()
})
