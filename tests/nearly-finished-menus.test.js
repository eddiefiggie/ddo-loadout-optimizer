"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {solveLexicographic} = require("../web/solver");

test("Collective Sight can finish either or both independent ability slots", async () => {
  const {dataset, highs} = await solveEnv();
  for (const [name, enhancement, insight] of [
    ["Collective Sight", 8, 3], ["Legendary Collective Sight", 13, 6],
  ]) {
    const host = dataset.items.find(v => v.variant_id === name);
    const rows = dataset.nearly_complete_per_item[name];
    const worn = [{slot: host.slot, cardinality: 1, variants: [host]}];
    const solve = (options, equipment = worn) => solveLexicographic({
      mlCap: host.ml, targets: ["Intelligence", "Wisdom"], worn: equipment,
      nearlyCompletePerItem: {[name]: options},
    }, highs);
    for (const [options, value, placements] of [
      [[], 0, 0], [rows.filter(r => r.pool === "Nearly Finished"), enhancement, 1],
      [rows.filter(r => r.pool === "Almost There"), insight, 1], [rows, enhancement + insight, 2],
    ]) {
      const r = await solve(options);
      assert.strictEqual(r.status, "optimal");
      assert.strictEqual(r.effective.Intelligence, value);
      assert.strictEqual(r.effective.Wisdom, 0);
      assert.strictEqual(new Set(r.ncPlaced.map(p => p.pool)).size, placements);
    }
    const control = {variant_id: "stack control", slot: "Feet", affixes: [{
      name: "Intelligence", type: "Enhancement", value: enhancement + 1, unit: "flat",
    }], scaling: [], set_bonus: [], augment_slots: []};
    const r = await solve(rows, [...worn, {slot: "Feet", cardinality: 1, variants: [control]}]);
    assert.strictEqual(r.effective.Intelligence, enhancement + 1 + insight);
    assert.strictEqual(r.effective.Wisdom, enhancement);
  }
});

test("all per-host crafting exclusion keys preserve the pre-migration order", async () => {
  const {dataset} = await solveEnv();
  const keys = Object.values(dataset.nearly_complete_per_item).flat().map(r => r.block_key);
  assert.strictEqual(new Set(keys).size, 147);
  const digest = require("crypto").createHash("sha256").update(keys.join("\n")).digest("hex");
  assert.strictEqual(digest, "b508353fa9688d5b1627a578ddbe17e1d54b29b98f3287755e0c51da01415b30");
});
