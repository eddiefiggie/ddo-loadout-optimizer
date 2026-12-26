"use strict";
const assert = require("node:assert/strict");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("three Efficient Metamagic item ranks stay separate from Heighten and take the same-item-effect maximum", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Intensify", "Extend", "Embolden"].map(f => "Efficient Metamagic - " + f);
  targets.push("Improved Metamagic: Heighten");
  for (const [id, index, rank] of [["Acidic Insignia", 0, 2], ["Elder's Focus", 1, 1], ["Attunement's Gaze", 2, 2]]) {
    const host = dataset.items.find(i => i.variant_id === id);
    const stat = targets[index];
    assert.deepEqual(host.affixes.filter(a => a.name === stat).map(a => [a.type, a.value]), [["Enhancement", rank]]);
    for (const [remove, other] of [[false, 0], [true, 0], [false, 1], [false, 2]]) {
      const item = remove ? { ...host, affixes: host.affixes.filter(a => a.name !== stat) } : host;
      const slotConstraints = { [item.slot]: { type: "pin", variant_id: id } };
      const pool = [item];
      if (other) {
        const control = { slot: "Boots", ml: 1, category: "item", verification: "verified",
          variant_id: "rank control", source_item: "rank control", scaling: [], set_bonus: [], augment_slots: [],
          affixes: [{ name: stat, type: "Enhancement", value: other, eligible: true, unit: "flat" }] };
        pool.push(control);
        slotConstraints.Boots = { type: "pin", variant_id: control.variant_id };
      }
      const result = await solveLexicographic(buildModel(pool, { mlCap: host.ml, race: "Human", targets, slotConstraints }), highs);
      assert.equal(result.status, "optimal", id);
      const expected = [0, 0, 0, index === 2 ? 1 : 0];
      expected[index] = remove ? 0 : Math.max(rank, other);
      assert.deepEqual(targets.map(t => result.effective[t] || 0), expected, id);
    }
  }
});
