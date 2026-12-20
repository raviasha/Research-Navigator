import {test,expect} from "@playwright/test"
test("T40 · inspect blocked results and work through a refuting observation",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const link=page.getByRole("link",{name:/Explore the new-paper benchmark/})
 const [card]=await Promise.all([page.waitForEvent("popup"),link.click()])
 await expect(card.getByRole("table").first()).toContainText("11/20")
 await expect(card.getByText(/no scaling synthesis/)).toBeVisible()
 await card.getByText("One possible refinement for human discussion").click()
 await card.getByText(/Would a positive SimCLR/).click()
 await expect(card.getByText(/A mean difference of zero/)).toBeVisible()
})
