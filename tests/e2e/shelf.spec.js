// The survey and the staff list another HR tool kept on this device: only how many people it counts comes through.
import { expect, test } from "@playwright/test";

const answers = (n) => ["Codice;Il mio responsabile mi ascolta;Sono orgoglioso di lavorare qui", ...Array.from({ length: n }, (_, i) => `${i};${1 + (i % 5)};${1 + ((i * 3) % 5)}`)].join("\r\n");
const QUEST = "item_id;dimension\r\nIl mio responsabile mi ascolta;Responsabile\r\nSono orgoglioso di lavorare qui;Coinvolgimento\r\n";
const file = (name, text) => ({ name, mimeType: "text/csv", buffer: Buffer.from(text, "latin1") });
let errors;

test.beforeEach(async ({ page }) => {
  errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
});
test.afterEach(() => expect(errors).toEqual([]));

async function start(page, people) {
  await page.goto("./?lang=en");
  if (people) await page.evaluate(async (n) => {
    const { visit } = await import("./shelf/peek.js");
    await visit("readwrite", (s) => s.put({ version: 1, saved: "2026-12-20", asOf: "2026-11-30", people: n, keys: ["department"], expires: Date.now() + 1e9 }, "list"));
  }, people);
  await page.reload();
  await expect(page.locator("#sample")).toBeEnabled();
}
async function load(page, n) {
  await page.locator("#file-now").setInputFiles(file("answers.csv", answers(n)));
  await page.locator("#file-quest").setInputFiles(file("questionnaire.csv", QUEST));
  await expect(page.locator('#line [data-v="results"]')).toBeEnabled();
}
const results = async (page) => { await page.locator('#line [data-v="results"]').click(); return page.locator(".s-kpi").nth(1); };

test("a file with only the people who answered gets an estimated response rate", async ({ page }) => {
  await start(page, 80);
  await load(page, 40);
  await expect(page.locator("#view-data")).toContainText("40 answers over the 80 people");
  const rate = await results(page);
  await expect(rate).toContainText("≈ 50%");
  await expect(rate).toContainText("30 Nov 2026");
  await expect(page.locator("#view-results .warn").first()).toContainText("Only ≈ 50% answered");
});

test("more answers than people, or no list at all: no estimate", async ({ page }) => {
  await start(page, 30);
  await load(page, 40);
  await expect(page.locator("#view-data")).toContainText("fewer than the 40 answers");
  await expect((await results(page)).locator(".v")).toHaveText("–");
  await page.evaluate(async () => (await import("./shelf/peek.js")).visit("readwrite", (s) => s.clear()));
  await start(page, 0);
  await load(page, 40);
  await expect((await results(page)).locator(".v")).toHaveText("–");
});

test("the sample company does not borrow the user's own list", async ({ page }) => {
  await start(page, 5000);
  await page.locator("#sample").click();
  await expect(page.locator("#view-results h1")).toBeVisible({ timeout: 15_000 });
  await expect(page.locator(".s-kpi").nth(1)).not.toContainText("≈");
});
