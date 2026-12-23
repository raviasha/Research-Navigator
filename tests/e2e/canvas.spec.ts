import {reviewStages} from "./stage"
import { expect, test, type Page } from "@playwright/test";

if (process.env.CANVAS_TEST_URL) test.use({ channel: "chrome" });

// M1 • T02–T03. Use the isolated Playwright server. No model dispatch.
async function open(page: Page) {
  await page.goto(process.env.CANVAS_TEST_URL ?? "/");
  await expect(page.getByTestId("node-ingest")).toBeVisible();
}

async function create(page: Page, name: string) {
  await page.getByRole("button", { name: "Projects" }).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("button", { name: "Projects" })).toContainText(name);
}

test("the saved template exposes every operation, review gate and connection", async ({ page }) => {
  await open(page);
  for (const id of ["ingest", "gateA", "matrix", "graph", "gateB", "synthesis", "audit", "gateC"]) {
    await expect(page.getByTestId(`node-${id}`)).toBeInViewport({ ratio: 0.95 });
  }
  await expect(page.locator(".react-flow__edge")).toHaveCount(8);
  await page.getByRole("button", { name: "Zoom in" }).click();
  await page.getByRole("button", { name: "Fit view" }).click();
  await page.getByTestId("node-gateA").click();
  await expect(page.getByRole("button", { name: "Remove selection" })).toBeDisabled();
});

test("invalid wires cannot bypass a gate, reverse a dependency or change the saved draft", async ({ page }) => {
  await open(page);
  await create(page, `Ports ${Date.now()}`);
  const revision = await page.getByTestId("revision").textContent();
  await page.getByRole("button", { name: "Connect nodes" }).click();
  for (const [from, to] of [["ingest", "matrix"], ["matrix", "synthesis"], ["synthesis", "gateC"],
    ["matrix", "graph"], ["audit", "gateA"]]) {
    await page.getByLabel("From node").selectOption(from);
    await page.getByLabel("To node").selectOption(to);
    await page.getByRole("button", { name: "Add connection" }).click();
    await expect(page.getByRole("dialog").getByRole("alert")).toHaveText(
      from === "audit" ? /cycle/i : /incompatible/i);
  }
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("revision")).toHaveText(revision!);
});

test("edit, reopen, compare and restore append revisions without overwriting the original", async ({ page }) => {
  await open(page);
  const name = `Restore ${Date.now()}`;
  await create(page, name);
  const original = await page.getByTestId("revision").textContent();
  const add = page.getByRole("button", { name: "Add Theoretical Alignment Matrix" });
  await add.click();
  await expect(page.locator(".react-flow__node")).toHaveCount(9);
  await page.reload();
  await expect(page.getByRole("button", { name: "Projects" })).toContainText(name);
  await expect(page.locator(".react-flow__node")).toHaveCount(9);
  await page.getByRole("button", { name: "Revision history" }).click();
  const history = page.getByRole("dialog");
  await history.getByRole("button", { name: original!, exact: true }).click();
  await expect(history.getByText(/nodes\.matrix-/).first()).toBeVisible();
  // Long diffs must scroll within the viewer rather than overlap the restore controls.
  const detail = await history.locator(".detail").boundingBox();
  const restore = await history.getByLabel("Reason for restore").boundingBox();
  expect(detail!.y + detail!.height).toBeLessThanOrEqual(restore!.y);
  await history.getByLabel("Reason for restore").fill("Drop incomplete branch");
  await history.getByRole("button", { name: "Restore as new revision" }).click();
  await expect(page.locator(".react-flow__node")).toHaveCount(8);
  await expect(page.getByTestId("revision")).not.toHaveText(original!);
  await page.getByRole("button", { name: "Revision history" }).click();
  await expect(history.getByRole("button", { name: original!, exact: true })).toBeVisible();
});

test("drag and reconnect a saved branch without duplicating a wire", async ({ page }) => {
  await open(page);
  await create(page, `Editing ${Date.now()}`);
  const matrix = page.getByTestId("node-matrix");
  const box = (await matrix.boundingBox())!;
  const original = await page.getByTestId("revision").textContent();
  await page.mouse.move(box.x + 60, box.y + 30);
  await page.mouse.down();
  await page.mouse.move(box.x + 30, box.y + 40, { steps: 10 });
  await page.mouse.up();
  await expect(page.getByTestId("revision")).not.toHaveText(original!);
  await page.reload();
  await expect(matrix).toBeVisible();
  await expect.poll(async () => (await matrix.boundingBox())!.x).toBeLessThan(box.x - 5);
  const edges = page.locator(".react-flow__edge");
  await edges.first().focus();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Remove selection" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Remove", exact: true }).click();
  await expect(edges).toHaveCount(7);
  await page.getByRole("button", { name: "Run workflow" }).click();
  await expect(page.getByRole("alert")).toContainText(/connect/i);
  await page.getByRole("button", { name: "Dismiss" }).click();
  await page.getByTestId("node-ingest").locator(".source").dragTo(
    page.getByTestId("node-gateA").locator(".target"), { steps: 10 });
  await expect(edges).toHaveCount(8);
});

test("separate sessions compare a stale save while retaining the proposed graph", async ({ browser, page }) => {
  await open(page);
  const name = `Collaboration ${Date.now()}`;
  await create(page, name);
  const reviewer = await browser.newPage();
  await open(reviewer);
  await reviewer.getByRole("button", { name: "Switch account" }).click();
  await reviewer.getByRole("button", { name: /Sam/ }).click();
  await expect(reviewer.getByRole("button", { name: "Switch account" })).toContainText("Sam");
  await reviewer.getByRole("button", { name: "Projects" }).click();
  await reviewer.getByRole("dialog").getByRole("button", { name }).click();
  await expect(reviewer.getByRole("button", { name: "Projects" })).toContainText(name);

  // Freeze the reviewer's polling while the author creates a new revision.
  await reviewer.route("**/api/**", route => route.request().method() === "GET" ? route.abort() : route.continue());
  await page.getByRole("button", { name: "Add Corpus Ingestion" }).click();
  await expect(page.locator(".react-flow__node")).toHaveCount(9);
  await reviewer.getByRole("button", { name: "Add Section Synthesis" }).click();
  const conflict = reviewer.getByRole("dialog");
  await expect(conflict).toContainText("Your proposed change");
  await expect(conflict).toContainText("synthesis-");
  await expect(conflict).toContainText("nodes.ingest-");
  await reviewer.unroute("**/api/**");
  await conflict.getByRole("button", { name: "Load latest revision" }).click();
  await expect(reviewer.locator(".react-flow__node")).toHaveCount(9);
  await expect(reviewer.getByRole("button", { name: "Switch account" })).toContainText("Sam");
  await reviewer.close();
});

test("a phone viewport keeps navigation visible and opens the selected review", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);
  const nav = page.getByRole("navigation");
  await expect(nav.getByRole("button", { name: "Release" })).toBeInViewport({ ratio: 0.98 });
  await page.getByTestId("node-gateB").click();
  await expect(page.getByRole("complementary", { name: "Inspector" })).toBeVisible();
  await page.getByRole("button", { name: "Hide inspector" }).click();
  await expect(page.getByTestId("node-gateC")).toBeInViewport({ ratio: 0.95 });
});

test("two accounts inspect every preview edge, annotate, revise and invalidate selectively", async ({ page }) => {
  await open(page);
  await create(page, `Review ${Date.now()}`);
  const click = (name: string) => page.getByRole("button", { name, exact: true }).click();
  const node = (id: string) => page.getByTestId(`node-${id}`);
  await page.getByLabel("Question", { exact: true }).fill("How is session retrieval measured?");
  await click("Save question");
  await page.locator("summary").filter({ hasText: "Add a paper" }).click();
  await page.locator('input[type="file"]').setInputFiles({
    name: "Controlled example.txt", mimeType: "text/plain",
    buffer: Buffer.from("We report session retrieval as the fraction of relevant sessions found at rank five."),
  });
  await click("Upload to this device");
  await expect(page.getByText("Controlled example", { exact: true })).toBeVisible();
  await click("Switch account");
  await page.getByRole("button", { name: /Sam/ }).click();
  await expect(page.getByRole("button", { name: "Switch account" })).toContainText("Sam");
  await page.getByText("Controlled example", { exact: true }).click();
  await page.getByLabel("Local identity evidence").fill("Checked the local text in this controlled fixture.");
  await click("Record local decision");
  await expect(page.getByText("Identity decision", { exact: true })).toBeVisible();
  await click("Run workflow");
  await reviewStages(page,"ingest")
  await expect(node("gateA")).toContainText("In review");
  await node("gateA").click();
  await page.getByLabel("Decision reason").fill("Checked the controlled source.");
  await click("Approve corpus");
  await reviewStages(page,"matrix","graph")
  await expect(node("gateB")).toContainText("In review");
  await node("gateB").click();
  await page.getByLabel("Translation rationale").fill("The passage supplies no numeric comparison.");
  await click("Approve rules and solve");
  await expect(page.getByText(/^Z3 ·/)).toBeVisible();
  await page.getByLabel("Decision reason").fill("Inspected both preview branches.");
  await page.getByLabel("Acknowledge warnings").check();
  await click("Approve evidence");
  await reviewStages(page,"synthesis","audit")
  await expect(node("gateC")).toContainText("In review");

  await node("gateC").click()
  await page.getByLabel("Sign-off scope").selectOption("section")
  await expect(page.getByRole("button",{name:"Sign section only"})).toBeDisabled()
  const focusWire = async (id: string) => {
    await page.locator(`.react-flow__edge[data-id="${id}"]`).focus();
    await page.keyboard.press("Enter");
  };
  for (const link of ["ingest-gateA", "gateA-matrix", "gateA-graph", "graph-gateB",
    "gateB-synthesis", "synthesis-audit", "audit-gateC", "matrix-gateB"]) {
    await focusWire("e-" + link);
    await expect(page.getByText("Edge artifact")).toBeVisible();
    await click("JSON");
    const payload = await page.locator(".inspector pre:visible").first().textContent();
    expect(Object.keys(JSON.parse(payload!)).length).toBeGreaterThan(0);
    await click("Inspect");
  }
  await page.getByLabel("Note", { exact: true }).fill("Please qualify the outcome.");
  await click("Post");
  await expect(page.getByText("Please qualify the outcome.")).toBeVisible();
  await click("Revise");
  const editor = page.getByLabel("Artifact JSON");
  const artifact = JSON.parse(await editor.inputValue());
  await editor.fill(JSON.stringify({ ...artifact, rows: [] }));
  await page.getByLabel("Revision reason").fill("Narrow the outcome scope.");
  await click("Validate and save");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(node("gateB")).toContainText("Approved");
  artifact.rows[0].outcome = "Session retrieval";
  await editor.fill(JSON.stringify(artifact));
  await click("Validate and save");
  await expect(node("gateB")).toContainText("Stale");
  await expect(node("graph")).toContainText("Complete");
  await expect(node("gateC")).toContainText("Stale");
});

test("polling preserves a reviewer's unfinished note and never reuses it on a newer revision", async ({ page, browser }) => {
  const name = `Notes ${Date.now()}`;
  await open(page);
  await create(page, name);
  const reviewer = await browser.newPage();
  await open(reviewer);
  await reviewer.getByRole("button", { name: "Switch account" }).click();
  await reviewer.getByRole("button", { name: /Sam/ }).click();
  await expect(reviewer.getByRole("button", { name: "Switch account" })).toContainText("Sam");
  await reviewer.getByRole("button", { name: "Projects" }).click();
  await reviewer.getByRole("dialog").getByRole("button", { name }).click();
  await expect(reviewer.getByRole("button", { name: "Projects" })).toContainText(name);
  const note = reviewer.getByLabel("Note", { exact: true });
  await note.fill("Draft for the earlier source list");
  await page.getByLabel("Note", { exact: true }).fill("Updated source list");
  await page.getByRole("button", { name: "Post" }).click();
  await reviewer.getByRole("button", { name: "Compare changes" }).click();
  await expect(reviewer.getByRole("dialog")).toContainText("Updated source list");
  await reviewer.getByRole("button", { name: "Keep editing" }).click();
  await expect(note).toHaveValue("Draft for the earlier source list");
  await reviewer.getByRole("button", { name: "Compare changes" }).click();
  await reviewer.getByRole("button", { name: "Load latest revision" }).click();
  await expect(note).toHaveValue("");
  await reviewer.getByText("Your previous proposal").click();
  await expect(reviewer.getByText(/Draft for the earlier source list/)).toBeVisible();
  await reviewer.close();
});
