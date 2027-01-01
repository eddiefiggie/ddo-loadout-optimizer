"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("Reviewed fixed Wizardry suffixes grant their printed SP and stack by Enhancement", async () => {
  const {dataset, highs} = await solveEnv();
  const names = ["Mysterious Bauble", "Amara's Belt", "Singed Belt", "Telvi's Sash",
    "Thamor's Belt", "Tokala's Belt", "Epic Eye of the Beholder", "Shadowmail (level 25)"];
  const items = names.map(name => {
    const item = dataset.items.find(item => item.variant_id === name);
    return name === "Epic Eye of the Beholder" ? historicalVariant(item) : item;
  });
  async function solve(picks, mlCap = 35) {
    const slotConstraints = Object.fromEntries(picks.map(item =>
      [item.slot, {type: "pin", variant_id: item.variant_id}]));
    const result = await solveLexicographic(buildModel(picks, {
      mlCap, targets: ["Wizardry"], slotConstraints,
    }), highs);
    assert.strictEqual(result.status, "optimal");
    return result.effective.Wizardry;
  }
  for (const [index, item] of items.entries()) {
    const sp = index < 6 ? 150 : 250;
    assert.strictEqual(await solve([item]), sp);
    assert.ok(affixText(item).includes("Wizardry +" + sp));
    assert.ok(equippedBody(item, -1, null, new Map()).includes(">Wizardry +" + sp + "<"));
  }
  assert.ok(affixText(items[0]).includes("✓ Major Mnemonic Aid clicky"));
  assert.strictEqual(await solve([items[0], items[1]]), 150);
  assert.strictEqual(await solve([items[0], items[6]]), 250);

  // #1363 / #1369: fixed ranks only, even alongside selectable rolls.
  const get = name => dataset.items.find(v => v.variant_id === name);
  const sash = get("Calitomes' Sash"), mail = get("Shadowmail (level 16)"), ring = get("Ring of Thelis");
  for (const [v, sp] of [[sash, 150], [mail, 175], [ring, 175], [get("Legendary Ring of Thelis"), 283]]) {
    assert.strictEqual(await solve([v], v.ml), sp);
    assert.ok(affixText(v).includes("Wizardry +" + sp));
    assert.ok(equippedBody(v, -1, null, new Map()).includes(">Wizardry +" + sp + "<"));
    assert.strictEqual(await solve([{...v, affixes: v.affixes.filter(a => a.name !== "Wizardry")}], v.ml), 0);
  }
  assert.strictEqual(await solve([sash, mail, ring]), 175);
});
