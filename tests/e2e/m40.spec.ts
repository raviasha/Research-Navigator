import {test,expect} from "@playwright/test"
test("T52 · funding judgments stay separate from research sign-off",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Two-way review"}).click()
 await expect(panel.getByText("Would the reviewer fund the revised proposal?")).toBeVisible()
 await panel.getByText("How the comparison works").click()
 await expect(panel.getByText(/Human sign-off stays separate/)).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-043")
 await expect(panel.getByText("RA-043 · Blind funding comparison")).toBeVisible()
})
