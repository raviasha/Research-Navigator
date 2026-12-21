import {test,expect} from "@playwright/test"

test("T59 · distinguish guards, scientific choices and retired trial rules",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Rule library"}).click()
 const role=panel.getByLabel("Decision authority")
 await role.selectOption("Guard",{timeout:2500})
 await expect(panel.locator("details[data-rule]")).toHaveCount(11)
 await role.selectOption("Retire")
 await expect(panel.locator("details[data-rule]")).toHaveCount(3)
 await expect(panel.getByText("RA-059 · Require a measurable gain")).toBeVisible()
 await role.selectOption("Choice")
 await panel.getByLabel("Research task").selectOption("Improve the hypothesis")
 await expect(panel.locator("details[data-rule]")).toHaveCount(4)
 await expect(panel.getByText("RA-064 · Guide competing research decisions")).toBeVisible()
})

test("Six tasks lead to the full catalogue and legacy failures are labelled",async({page})=>{
 await page.route("**/api/projects/demo",async route=>{
  const response=await route.fetch()
  const s=await response.json()
  s.assurance_events=[{node:"section",stage:"synthesis",at:"prior",revision:1,pin:"old",
   results:[{id:"RA-033",version:"1.0.0",result:"fail",reason:"Validation failed. Inspect the evidence.",action:"None"}]}]
  await route.fulfill({response,json:s})
 })
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Rule library"}).click()
 await expect(panel.locator(".task-index button")).toHaveCount(6)
 await panel.getByRole("button",{name:/Check the evidence/}).click()
 await expect(panel.getByText("RA-002 · Passage and quotation")).toBeVisible()
 await panel.getByRole("button",{name:"Execution trace"}).click()
 await panel.getByText(/section · revision 1/).click()
 await expect(panel.getByText("Historical reporting issue")).toBeVisible()
 await expect(panel.getByText("Validation failed. Inspect the evidence.")).toBeVisible()
})
