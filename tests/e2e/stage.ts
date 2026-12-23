import {expect,type Page} from "@playwright/test"
export async function reviewStages(page:Page, ...ids:string[]) {
 for(const id of ids){
  const node=page.getByTestId("node-"+id)
  await expect(node).toContainText("In review")
  await node.click()
  await page.getByLabel("Review response").fill("Checked the controlled evidence")
  await page.getByRole("button",{name:"Continue with this version"}).click()
 }
}
