"use strict";

const assert = require("assert/strict");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { stripResult } = require("../web/persist");
const { toPortableJSON } = require("../web/exporters");
const receipts = require("../data/seed/compendium/item_value_corrections.json");
const stat = "Efficient Metamagic - Maximize";

test("#1192 Maximize uses SP discounts in pins, floors, overlap and portable results", async () => {
  const { highs, dataset } = await solveEnv();
  const matching = Object.entries(receipts).filter(([, corrections]) =>
    Array.isArray(corrections) && corrections.some(c => c.name === stat));
  assert.equal(matching.length, 52);
  async function pinned(names, floor) {
    const items = names.map(name => {
      const v = dataset.items.find(i => i.variant_id === name);
      assert.ok(v, name);
      return v;
    });
    const slotConstraints = Object.fromEntries(items.map(i =>
      [i.slot, { type: "pin", variant_id: i.variant_id }]));
    const model = buildModel(items, { mlCap: 36, targets: [stat], slotConstraints,
      targetFloors: { [stat]: floor } });
    const result = await solveLexicographic(model, highs);
    assert.equal(result.status, "optimal");
    assert.deepEqual(result.chosen.map(c => c.variant.variant_id).sort(), [...names].sort());
    return result;
  }
  for (const [name, corrections] of matching) {
    const expected = Number(corrections.find(c => c.name === stat).to);
    const result = await pinned([name], expected);
    assert.equal(result.perTarget[stat], expected, name);
    assert.deepEqual(result.floorReport, []);
    const portable = toPortableJSON({ name, inputs: { priorities: [stat] }, snapshot: stripResult(result) });
    assert.equal(portable.core.snapshot.perTarget[stat], expected);
  }
  const overlap = await pinned(["Plume of Adherence", "Legendary Defiled Reliquary Blessed Sceptre"], 5);
  assert.equal(overlap.perTarget[stat], 4);
  assert.deepEqual(overlap.floorReport, [{ stat, floor: 5, achieved: 4 }]);
});
