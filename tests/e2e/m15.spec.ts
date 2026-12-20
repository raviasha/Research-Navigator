import {test,expect} from '@playwright/test'
test("M15 · correct an inference and inspect a scoped gap without a backend write",async({page})=>{
  const posts:string[]=[]
  page.on("request",r=>{if(r.method()==="POST")posts.push(r.url())})
  await page.goto("/demo.html")
  await expect(page.getByRole("heading",{level:1})).toContainText("forecast")
  await page.getByRole("button",{name:"Check the denominator"}).click()
  await expect(page.getByText("72% of test settings",{exact:true})).toBeVisible()
  await page.getByRole("button",{name:"Revise the conclusion"}).click()
  await expect(page.getByText("Matched comparison missing")).toBeVisible()
  await page.getByRole("button",{name:"Inspect model calls"}).click()
  await expect(page.getByText(/qwen2.5/i).first()).toBeVisible()
  await page.setViewportSize({width:390,height:844})
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true)
  expect(posts).toEqual([])
})
