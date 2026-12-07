"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel, pinConflict } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("#1261: Syne and Hyrsam's Fiddle each equip individually and consume the same artifact limit", async () => {
  const { dataset, highs } = await solveEnv();
  const item = id => dataset.items.find(v => v.variant_id === id);
  const syne = item("Syne, the Way of the Melody");
  const fiddle = item("Hyrsam's Fiddle");
  const ordinaryOrb = item("Stygian Wrath");
  assert.strictEqual(fiddle.type, "Orbs");
  assert.strictEqual(fiddle.slot, "Off Hand");
  assert.deepStrictEqual(fiddle.sets, ["Eminence of Spring", "Eminence of Winter"]);
  assert(!ordinaryOrb.artifact);

  async function pinned(items, includeArtifact = true) {
    const query = {
      mlCap: 36, includeArtifact, craftingRung: "everything", targets: ["Constitution"],
      slotConstraints: Object.fromEntries(items.map(v => [v.slot, { type: "pin", variant_id: v.variant_id }])),
    };
    const model = buildModel(items, query);
    const result = await solveLexicographic(model, highs);
    if (result.status === "optimal") {
      assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id).sort(), items.map(v => v.variant_id).sort());
    }
    return result.status;
  }
  for (const automatic of [true, false]) {
    assert.strictEqual(await pinned([syne], automatic), "optimal");
    assert.strictEqual(await pinned([fiddle], automatic), "optimal");
    assert.strictEqual(await pinned([syne, ordinaryOrb], automatic), "optimal");
    assert.strictEqual(await pinned([syne, fiddle], automatic), "infeasible");
  }
  assert(pinConflict(fiddle, {mlCap: 36, includeArtifact: false}));
});
