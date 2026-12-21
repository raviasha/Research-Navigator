import {test,expect} from "@playwright/test"
test("T49 · separate the simulated reviewer from a human gate",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Researcher benchmark"}).click()
 await expect(panel.getByRole("heading",{name:"Does a different reviewer improve the hypothesis?"})).toBeVisible()
 await panel.getByText("How review works").click()
 await expect(panel.getByText(/No simulated reviewer can sign/)).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-030")
 await expect(panel.getByText("RA-030 · Simulated researcher dialogue")).toBeVisible()
})
