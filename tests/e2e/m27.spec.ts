import {test,expect} from "@playwright/test"

test("T39 · recorded benchmark separates content from format failures", async ({page})=>{
  await page.goto("/")
  await page.getByRole("button",{name:"Benchmark",exact:true}).click()
  const link=page.getByRole("link",{name:/Inspect the two-topic/})
  await expect(link).toHaveAttribute("href","/m27.html")
  const card=await Promise.all([page.waitForEvent("popup"),link.click()]).then(([p])=>p)
  await expect(card.getByRole("heading",{name:/difference comes from format/})).toBeVisible()
  const totals=card.getByRole("table").first()
  await expect(totals.getByRole("row").filter({hasText:"Single prompt"})).toContainText("7/18")
  await expect(totals.getByRole("row").filter({hasText:"Navigator retained"})).toContainText("11/18")
  await expect(card.getByText(/s4 and s6/)).toBeVisible()
})
