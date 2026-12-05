// Reproduce the observed visible header, one explicit empty chest and ambiguous variants.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const {webcrypto} = require("node:crypto");
const cell = innerText => ({innerText, rowSpan: 1, colSpan: 1,
  querySelector: () => null, querySelectorAll: () => []});
const header = ["Item", "Special Abilities", "ML", "Bind", "Quest", "Collapse\nChest"].map(cell);
header[5].querySelector = () => cell("Collapse");
const cells = ["Example", "Sun Augment Slot", "1", "", "Quest", ""].map(cell);
cells[0].querySelectorAll = () => [{getAttribute: () => "/page/Item:Example"}];
const table = {rows: [{cells: header}, {cells}]};
const window = {mw: {config: {get: key => key === "wgPageName" ? "Category:Back_items" : 206371}}};
const source = readFileSync(require.resolve("../scripts/browser/capture_equipment_table.js"), "utf8");
runInNewContext(source, {window, mw: window.mw, document: {querySelectorAll: () => [table]},
  location: new URL("https://ddowiki.com/page/Category:Back_items"), TextEncoder, TextDecoder, crypto: webcrypto});
(async () => {
  const {captureJSON} = await window.captureEquipmentTable();
  const capture = JSON.parse(captureJSON);
  assert.equal(capture.headers[5], "Collapse\nChest");
  assert.equal(capture.rows[0].cells[5], "");
  for (const field of ["rowSpan", "colSpan"]) {
    cells[2][field] = 2;
    await assert.rejects(window.captureEquipmentTable(), /spanning/);
    cells[2][field] = 1;
  }
  const chest = cells.pop();
  await assert.rejects(window.captureEquipmentTable(), /Incomplete/);
  cells.push(chest);
  header[5].querySelector = () => null;
  await assert.rejects(window.captureEquipmentTable(), /headers/);
  console.log("PASS literal collapsible header and empty, missing and spanning chest fixtures");
})().catch(error => { console.error(error); process.exitCode = 1; });
