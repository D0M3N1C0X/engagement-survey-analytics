import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { readXlsx, writeXlsx } from "../../web/design/xlsx.js";

const VIEWS = ["data", "results", "teams", "comments", "compare", "plans", "documents"];
const csv = (text, name = "answers.csv") => ({ name, mimeType: "text/csv", buffer: Buffer.from(text, "latin1") });
let errors;

test.beforeEach(async ({ page }) => {
  errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("request", (r) => { const u = new URL(r.url()); if (/^http/.test(u.protocol) && u.origin !== "http://127.0.0.1:4173") errors.push(`left the page: ${r.url()}`); if (r.method() !== "GET") errors.push(r.method()); });
});
test.afterEach(() => expect(errors).toEqual([]));

const open = async (page, lang = "en") => { await page.goto(`./?lang=${lang}`); await expect(page.locator("#sample")).toBeEnabled(); };
const go = (page, view) => page.locator(`#line [data-v="${view}"]`).click();
const sample = async (page, lang) => { await open(page, lang); await page.locator("#sample").click(); await expect(page.locator("#view-results h1")).toBeVisible({ timeout: 15_000 }); };
const put = (page, kind, file) => page.locator(`#file-${kind}`).setInputFiles(file);
const save = async (page, id) => { const w = page.waitForEvent("download"); await page.locator(id).click(); return readFile(await (await w).path()); };

// 12 teams of 6 people. In the second survey the first `up` teams answer one point higher on the manager questions.
const answers = (up = 0, sep = ";") => {
  const rows = [["Codice", "Reparto", "Il mio responsabile mi ascolta", "Il mio responsabile mi aiuta", "Sono orgoglioso di lavorare qui", "Consiglierei questa azienda"].join(sep)];
  for (let t = 0; t < 12; t++) for (let p = 0; p < 6; p++) {
    const base = 1 + ((t * 7 + p * 3) % 5), more = t < up ? 2 : 0;
    rows.push([`${t}-${p}`, `Reparto ${String.fromCharCode(65 + t)}`, Math.min(5, base + more), Math.min(5, 1 + ((t + p) % 5) + more), base, 1 + ((t + 2 * p) % 5)].join(sep));
  }
  return `${rows.join("\r\n")}\r\n`;
};
const QUEST = "item_id;dimension\r\nIl mio responsabile mi ascolta;Responsabile\r\nIl mio responsabile mi aiuta;Responsabile\r\nSono orgoglioso di lavorare qui;Coinvolgimento\r\nConsiglierei questa azienda;Coinvolgimento\r\n";

test("the sample company goes through all seven sections in both languages", async ({ page }) => {
  for (const lang of ["en", "it"]) {
    await sample(page, lang);
    for (const v of VIEWS) {
      await go(page, v);
      if (v === "documents") await page.locator("#d-read").click();
      expect(await page.locator("main").innerText()).not.toMatch(/\{\w+\}|undefined|NaN|\[object/);
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
    }
  }
});

test("the sample shows the figures of the Python read-out", async ({ page }) => {
  await sample(page);
  await go(page, "compare");
  await expect(page.locator("#view-compare .say").first()).toContainText("Nothing moved for the company");
  await go(page, "plans");
  await expect(page.locator(".plan .verdict")).toContainText("+6.8");
  await expect(page.locator(".plan .top")).toContainText("It worked");
  await expect(page.locator(".plan")).toContainText("The teams were drawn");
  await expect(page.locator(".plan .legend")).toContainText("With the plan (34)");
});

test("an Italian Excel CSV is read, and the two surveys are compared", async ({ page }) => {
  await open(page, "it");
  await put(page, "now", csv(answers(6)));
  await expect(page.locator("#r-outcome")).toBeVisible();
  await put(page, "quest", csv(QUEST, "q.csv"));
  await expect(page.locator("#r-outcome")).toHaveValue("Coinvolgimento");
  await expect(page.locator('#line [data-v="results"]')).toBeEnabled();
  await put(page, "before", csv(answers(0)));
  await expect(page.locator("#r-before-team")).toHaveValue("Reparto");
  await put(page, "acts", csv(`team;piano;nome piano;dimensione\r\n${"ABCDEF".split("").map((x) => `Reparto ${x};1;Ascolto;Responsabile`).join("\r\n")}\r\n${"GHIJKL".split("").map((x) => `Reparto ${x};0;Ascolto;Responsabile`).join("\r\n")}\r\n`, "piani.csv"));
  await go(page, "plans");
  await expect(page.locator(".plan .verdict")).toContainText("Il piano ha funzionato");
  await expect(page.locator(".plan")).toContainText("scelti, non sorteggiati");
  await go(page, "compare");
  await expect(page.locator("#cm-m")).toHaveValue("Responsabile");
});

test("a draw becomes a plan, and the plan waits for the next survey", async ({ page }) => {
  page.on("dialog", (d) => d.accept());
  await open(page);
  await put(page, "now", csv(answers(0)));
  await put(page, "quest", csv(QUEST, "q.csv"));
  await go(page, "plans");
  await page.locator("#np-part").selectOption("2");
  await page.locator("#np-name").fill("Listening");
  await page.locator("#np-add").click();
  await expect(page.locator(".plan .who")).toContainText("Start now (3)");
  await expect(page.locator(".plan .who")).toContainText("Start later (3)");
  const first = await page.locator(".plan .who > div").first().innerText();
  await go(page, "documents");
  const list = (await save(page, "#d-plans")).toString("utf8");
  expect(list.trim().split("\r\n")).toHaveLength(7);
  await go(page, "data");
  await page.locator("#next").click();
  await expect(page.locator("#data-steps")).toContainText("is kept as the previous one");
  await put(page, "now", csv(answers(0)));
  await put(page, "quest", csv(QUEST, "q.csv"));
  await expect(page.locator("#data-steps")).toContainText("did you load the same survey twice?");
  await put(page, "now", csv(answers(5)));
  await expect(page.locator("#data-steps")).not.toContainText("same survey twice");
  await go(page, "plans");
  await expect(page.locator(".plan .verdict").first()).toContainText("on Responsabile");
  await expect(page.locator(".plan").first()).toContainText("The teams were drawn");
  for (const team of first.match(/Reparto \w/g)) await expect(page.locator(".plan .who > div").first()).toContainText(team);
});

test("groups under five never appear, on the page or in the workbook", async ({ page }) => {
  await open(page);
  await put(page, "now", csv(`${answers(0)}x-1;Tiny;5;5;5;5\r\nx-2;Tiny;5;5;5;5\r\n`));
  await put(page, "quest", csv(QUEST, "q.csv"));
  await go(page, "teams");
  await expect(page.locator("#view-teams")).not.toContainText("Tiny");
  await expect(page.locator("#view-teams")).toContainText("2 groups are hidden");
  await go(page, "documents");
  const book = await readXlsx((await save(page, "#d-excel")).buffer.slice(0));
  const rows = JSON.stringify(book);
  expect(rows).toContain("not shown");
});

test("four answers in all are not shown either", async ({ page }) => {
  await open(page);
  await put(page, "now", csv("Team;Sono orgoglioso di lavorare qui;Il mio responsabile mi ascolta\r\nA;1;2\r\nA;2;4\r\nB;5;1\r\nB;3;3\r\n"));
  await expect(page.locator('#line [data-v="results"]')).toBeDisabled();
});

test("comments in several languages become themes, and a rare theme stays hidden", async ({ page }) => {
  await open(page);
  await put(page, "now", csv(answers(0)));
  await put(page, "quest", csv(QUEST, "q.csv"));
  const talk = ["My manager never listens to me", "Il mio responsabile non mi ascolta mai", "Mi jefe nunca me escucha", "Mein Vorgesetzter hört nie zu", "My manager is not fair with us", "The parking lot is always full, write to anna@example.com"];
  await put(page, "talk", csv(`id;comment\r\n${talk.map((c, i) => `${i};"${c}"`).join("\r\n")}\r\n`, "talk.csv"));
  await go(page, "comments");
  await expect(page.locator('[data-theme="manager"]')).toBeVisible();
  await page.locator('[data-theme="manager"]').click();
  expect(await page.locator(".quotes li").count()).toBeGreaterThanOrEqual(5);
  await page.locator("#co-name").fill("Parking");
  await page.locator("#co-words").fill("park*");
  await page.locator("#co-form button").click();
  await expect(page.locator("#view-comments")).toContainText("so not shown: Parking");
  await expect(page.locator("#view-comments")).not.toContainText("anna@example.com");
});

test("the working file opens again with its password and not with another", async ({ page }) => {
  await open(page);
  await put(page, "now", csv(answers(0)));
  await put(page, "quest", csv(QUEST, "q.csv"));
  await page.locator("#company").fill("Prova Srl");
  await go(page, "results");
  const say = await page.locator("#view-results .say").innerText();
  await page.locator("#save").click();
  await page.locator("#password").fill("a long password");
  await page.locator("#password-2").fill("a long password");
  const wait = page.waitForEvent("download");
  await page.locator("#dialog-ok").click();
  const raw = await readFile(await (await wait).path(), "utf8");
  expect(raw).not.toContain("Prova");
  page.on("dialog", (d) => d.accept());
  await page.goto("./?lang=en");
  await expect(page.locator("#open")).toBeEnabled();
  await page.locator("#file-work").setInputFiles({ name: "x.survey", mimeType: "application/json", buffer: Buffer.from(raw) });
  await page.locator("#password").fill("another password");
  await page.locator("#dialog-ok").click();
  await expect(page.locator("#dialog-error")).toContainText("Wrong password");
  await page.locator("#password").fill("a long password");
  await page.locator("#dialog-ok").click();
  await expect(page.locator("#view-results .say")).toHaveText(say);
  await expect(page.locator("#company")).toHaveValue("Prova Srl");
});

test("the documents download and open", async ({ page }) => {
  await sample(page);
  await go(page, "documents");
  const book = await readXlsx((await save(page, "#d-excel")).buffer.slice(0));
  expect(book.length).toBe(7);
  for (const id of ["#d-word", "#d-teams"]) expect((await save(page, id)).subarray(0, 2).toString()).toBe("PK");
});

test("an Excel file with answers in words is read", async ({ page }) => {
  await open(page);
  const words = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"], rows = [["Team", "I am proud to work here", "My manager listens"]];
  for (let i = 0; i < 24; i++) rows.push([`T${i % 3}`, words[i % 5], words[(i * 2) % 5]]);
  await put(page, "now", { name: "a.xlsx", mimeType: "application/octet-stream", buffer: Buffer.from(writeXlsx([{ name: "A", rows }])) });
  await expect(page.locator("#data-steps")).toContainText("The questions (2)");
  await go(page, "results");
  await expect(page.locator("#view-results .s-kpi").nth(3)).toContainText("24");
});

test("a file without questions, or empty, says so and changes nothing", async ({ page }) => {
  await open(page);
  await put(page, "now", csv("a;b\r\nx;y\r\n"));
  await expect(page.locator("#error")).toContainText("No question found");
  await put(page, "now", csv("a;b\r\n"));
  await expect(page.locator("#error")).toBeVisible();
  await expect(page.locator('#line [data-v="results"]')).toBeDisabled();
});

test("nothing typed in the page or the file runs as code", async ({ page }) => {
  await open(page);
  await put(page, "now", csv(answers(0).replaceAll("Reparto A", '<img src=x onerror=alert(1)>')));
  await put(page, "quest", csv(QUEST.replaceAll("Responsabile\r\n", '<b id="bad">x</b>\r\n'), "q.csv"));
  await put(page, "talk", csv(`id;comment\r\n${Array.from({ length: 6 }, (_, i) => `${i};my manager <i id=bad>never</i> listens`).join("\r\n")}\r\n`, "t.csv"));
  await go(page, "plans");
  await page.locator("#np-name").fill('<b id="bad">x</b>');
  await page.locator("#np-add").click();
  for (const v of VIEWS) {
    await go(page, v);
    if (v === "comments") await page.locator('[data-theme="manager"]').click();
    if (v === "documents") await page.locator("#d-read").click();
    expect(await page.locator("main img, #bad").count(), v).toBe(0);
  }
});

test("on a phone no section scrolls sideways", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await sample(page, "it");
  for (const v of VIEWS) { await go(page, v); expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), v).toBeLessThanOrEqual(0); }
});
