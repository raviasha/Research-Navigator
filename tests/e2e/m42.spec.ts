import {test,expect} from "@playwright/test"
test("T54 · blind revision audit remains advisory",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Revision audit",exact:true}).click()
 await expect(panel.getByText("Did we discard useful revisions?")).toBeVisible()
 await expect(panel.getByRole("row")).toHaveCount(11)
 await panel.getByText("Scoring and limitations").click()
 await expect(panel.getByText(/No research approval/)).toBeVisible()
})
