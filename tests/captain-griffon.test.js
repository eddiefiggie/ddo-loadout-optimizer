"use strict";
const assert = require("assert");
const { test, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden.js");
const { buildModel } = require("../web/model.js");
const { solveLexicographic } = require("../web/solver.js");

(async () => {
  const { dataset, highs } = await solveEnv();
  const pairs = [
    ["Captain's", "Strength", 1, "Barbette's Bracers", "Ship Kickers"],
    ["Epic Captain's", "Strength", 2, "Epic Barbette's Bracer", "Epic Ship Kickers"],
    ["Griffon", "Constitution", 1, "Eagle's Eye", "Lion's Mane"],
    ["Epic Griffon", "Constitution", 2, "Epic Eagle's Eye", "Epic Lion's Mane"],
  ];
  for (const [name, stat, value, first, second] of pairs) {
    await test(name + " activates only with its two distinct members", async () => {
      const members = dataset.items.filter(item => item.parsed_set_bonuses.some(tier => tier.set === name));
      assert.deepStrictEqual(members.map(item => item.variant_id).sort(), [first, second].sort());
      for (const pool of [[members[0]], members]) {
        const slotConstraints = Object.fromEntries(pool.map(item =>
          [item.slot, { type: "pin", variant_id: item.variant_id }]));
        const result = await solveLexicographic(buildModel(pool, {
          mlCap: 36, targets: [stat], slotConstraints,
        }), highs);
        assert.strictEqual(result.status, "optimal");
        const bonuses = (result.breakdown[stat] || []).filter(bonus => bonus.sourceKind === "set");
        assert.deepStrictEqual(bonuses.map(bonus => [bonus.bonus_type, bonus.value]),
          pool.length === 2 ? [["Quality", value]] : []);
      }
    });
  }
})().catch(error => fail("Captain and Griffon setup", error));
