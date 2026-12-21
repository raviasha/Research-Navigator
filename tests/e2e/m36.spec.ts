import {test,expect} from "@playwright/test"

test("T48 · original and corrected grades remain separate from approval",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Criticism benchmark"}).click()
 await expect(panel.getByText(/33 of 33 criticisms remain open/)).toBeVisible()
 await panel.getByText("Original run and verifier correction").click()
 await expect(panel.getByText(/original M36 run scored 89.625/)).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-027")
 await expect(panel.getByText("RA-027 · Fresh response verification")).toBeVisible()
})
