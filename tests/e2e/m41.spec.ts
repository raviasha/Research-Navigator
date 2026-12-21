import {test,expect} from "@playwright/test"
test("T53 · inspect repairs and switch to the archived benchmark",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Two-way review"}).click()
 await panel.getByLabel("Comparison run").selectOption("M41")
 await expect(panel.getByText(/M41 · Same writer/)).toBeVisible()
 await panel.getByLabel("Comparison run").selectOption("M40")
 await expect(panel.getByText(/M40 · Same writer/)).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-046")
 await expect(panel.getByText("RA-046 · Repair before rollback")).toBeVisible()
})
