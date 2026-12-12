"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {buildPickerVocabulary} = require("../web/dataset");
const {customPool, validateEntry} = require("../web/custom-items");
const {affixText} = require("../web/browse");
const {equippedBody} = require("../web/results");

test("Outlander's stays one saved prefix and stacks qualifying damage by type", async () => {
  const {dataset, highs} = await solveEnv();
  const ctx = {vocab: buildPickerVocabulary(dataset), catalogNames: new Set(),
    placements: require("../web/data/items.json").essence_placements};
  const targets = ["Deception", "Sneak Attack Damage", "Doubleshot", "Accuracy", "Deadly", "Sneak Attack Dice"];
  for (const [ml, hit, damage, shot] of [[20, 7, 11, 6], [36, 13, 19, 10]]) {
    const input = {uid: 1, name: "Outlander ring", ml, slot: "Ring", augments: [],
      affixes: [{menu: "Prefix", effect: "Outlander's"}]};
    const saved = JSON.parse(JSON.stringify(validateEntry(input, ctx).entry));
    assert.strictEqual(saved.affixes.length, 1);
    assert.strictEqual(saved.affixes[0].parts.length, 3);
    // A pre-repair save has the same selected prefix and only its two old parts.
    saved.affixes[0].parts = saved.affixes[0].parts.filter(p => p.stat !== "Sneak Attack Damage");
    const pool = customPool([saved], ctx);
    assert.deepStrictEqual(pool.rejected, []);
    const ring = pool.variants[0];
    for (const [other, totals] of [
      [null, [hit, damage, shot]],
      ["Tharne's Goggles", [hit, damage, shot]],
      ["Epic Quiver of Alacrity", [hit + 4, damage + 6, Math.max(8, shot)]],
    ]) {
      const items = other ? [ring, dataset.items.find(i => i.variant_id === other)] : [ring];
      const slotConstraints = Object.fromEntries(items.map(i => [i.slot, {type: "pin", variant_id: i.variant_id}]));
      const result = await solveLexicographic(buildModel(items, {mlCap: ml, targets, slotConstraints}), highs);
      assert.strictEqual(result.status, "optimal");
      assert.deepStrictEqual(targets.map(t => result.effective[t]), [...totals, 0, 0, 0]);
      for (const item of items) assert.ok(result.chosen.some(p => p.variant.variant_id === item.variant_id));
      assert.ok(affixText(ring).join(" ").includes("Sneak Attack Damage +" + damage));
      assert.ok(equippedBody(ring, -1, null, new Map()).includes("Sneak Attack Damage"));
    }
  }
});
