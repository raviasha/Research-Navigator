import {test,expect} from "@playwright/test"

test("T47 · compare uncertainty scores and inspect each omission",async({page})=>{
 await page.goto("/")
 await page.getByRole("button",{name:"Benchmark",exact:true}).click()
 const panel=page.locator(".ra")
 await panel.getByRole("button",{name:"Uncertainty benchmark"}).click()
 await expect(panel.getByRole("table")).toContainText("uncertainty")
 await panel.getByText("Withhold one review note").click()
 await expect(panel.getByText(/RA-025 · Minimal discriminating experiment/)).toBeVisible()
 await panel.getByRole("button",{name:"Rule library"}).click()
 await panel.getByLabel("Find a rule or stage").fill("RA-024")
 await expect(panel.getByText("RA-024 · Confounding and control")).toBeVisible()
})
