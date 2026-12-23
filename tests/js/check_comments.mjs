// The page reads every labelled comment the way src/comment_themes.py does: same language, themes and tone.
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { readComments, redact, themesOf } from "../../web/comments.js";

const root = new URL("../../", import.meta.url), load = (p) => JSON.parse(readFileSync(new URL(p, root), "utf8"));
const lexicon = load("web/lexicon.json");
let n = 0;
for (const { texts, read } of load("tests/fixtures/comment_vectors.json").sets) {
  readComments(texts, lexicon).forEach((got, i) => { assert.deepEqual([got.language, got.themes, got.tone], read[i], texts[i]); n++; });
}
assert.deepEqual(themesOf("Il parcheggio è sempre pieno", "it", lexicon, [{ name: "Parcheggio", words: ["parcheggi*"] }]), ["Parcheggio"]);
assert.equal(redact("Chiedete a mario.rossi@azienda.it o al +39 333 123 4567, oppure alla Dott.ssa Bianchi"), "Chiedete a […] o al […], oppure alla Dott.ssa […]");
console.log(`${n} comments read as Python reads them`);
