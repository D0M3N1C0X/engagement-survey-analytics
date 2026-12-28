// The browser tool reads files the way Excel and other software write them: encodings, separators, a title above the
// columns, decimal commas, more than one sheet.
import assert from "node:assert/strict";
import { decodeText, parseCsv, readTable, matchColumns } from "../../web/design/table.js";
import { writeXlsx } from "../../web/design/xlsx.js";

const FIELDS = [{ key: "id", required: true }, { key: "department", aliases: ["unità"] }, { key: "salary", aliases: ["retribuzione"] }];
const text = "id;unità;retribuzione\r\nW1;Qualità;30.000,50\r\nW2;Città;31.000,00\r\n";
const file = (name, bytes) => ({ name, arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) });
const read = (name, bytes) => readTable(file(name, new Uint8Array(bytes)), { fields: FIELDS });

const encodings = { "UTF-8": Buffer.from(text), "UTF-8 with a mark": Buffer.from("\uFEFF" + text), "Excel's own encoding": Buffer.from(text, "latin1"),
  "Unicode text": Buffer.from("\uFEFF" + text.replaceAll(";", "\t"), "utf16le") };
for (const [what, bytes] of Object.entries(encodings)) {
  const t = await read("staff.csv", bytes);
  assert.deepEqual(t.headers, ["id", "unità", "retribuzione"], what);
  assert.deepEqual(t.rows.map((r) => r["unità"]), ["Qualità", "Città"], what);
  assert.equal(t.decimalComma, true, what);
  assert.deepEqual(matchColumns(t.headers, FIELDS).missing, [], what);
}
assert.equal(decodeText(new Uint8Array([0x57, 0x79, 0x70, 0xb3, 0x61, 0x74, 0x61])), "Wypłata", "Polish Excel");

for (const sep of [",", ";", "\t"]) {
  const t = parseCsv(["Staff 2026, Milan", "", ["id", "department", "salary"].join(sep), ["W1", "HR", "30000"].join(sep), "", ["W2", "IT", "31000"].join(sep)].join("\r\n"), FIELDS);
  assert.deepEqual([t.headers, t.rows.length], [["id", "department", "salary"], 2], `title and blank lines, separator ${JSON.stringify(sep)}`);
}

const book = writeXlsx([{ name: "Notes", rows: [["Read me"], ["Extract of June"]] },
  { name: "Staff", rows: [["Staff 2026"], [], ["id", "department", "salary"], ["W1", "Qualità", "30.000,50"], ["W2", "HR", 31000.5]] }]);
const sheet = await read("staff.xlsx", book);
assert.deepEqual([sheet.sheet, sheet.headers, sheet.rows.length], ["Staff", ["id", "department", "salary"], 2], "the sheet with the columns, not the first");
assert.deepEqual([sheet.decimalComma, sheet.rows[1].salary], [true, 31000.5], "figures typed as text next to real numbers");
await assert.rejects(read("staff.xlsx", Buffer.from("not a workbook")), "a file that is not a workbook is refused");

const twice = parseCsv("id,comment,comment,\nW1,first,second,extra\n", undefined, { loose: true });
assert.deepEqual(twice.rows, [{ id: "W1", comment: "first", "comment (2)": "second", "Column 4": "extra" }], "no column replaces another");
const plain = parseCsv("name,team\nA,id\n", FIELDS);
assert.deepEqual(plain.headers, ["name", "team"], "one known word in a cell does not make a header");
console.log("Reading files: all checks passed");
