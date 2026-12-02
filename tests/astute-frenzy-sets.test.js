"use strict";
const assert = require("assert");
const { atest, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden.js");
const { buildModel } = require("../web/model.js");
const { solveLexicographic } = require("../web/solver.js");

(async () => {
  const { dataset, highs } = await solveEnv();
  for (const [set, abilities] of [["Fried & Frozen Frenzy", 1], ["Legendary Fried & Frozen Frenzy", 3]]) {
    const pool = dataset.items.filter(item => item.sets?.includes(set));
    assert.strictEqual(pool.length, 2);
    const crit = pool[0].parsed_set_bonuses.find(tier => tier.set === set).affixes.find(a => a.stat.includes("Multiplier")).stat;
    for (const count of [1, 2]) {
      await atest(set + " activates on two distinct wielded swords, pieces=" + count, async () => {
        const pins = { "Main Hand": { type: "pin", variant_id: pool[0].variant_id } };
        if (count === 2) pins["Off Hand"] = { type: "pin", variant_id: pool[1].variant_id };
        const q = { mlCap: 36, targets: ["Strength", crit], style: "one-hand", twoWeaponFighting: count === 2,
          weaponTypes: ["Long Swords"], offHandWeapons: count === 2 ? ["Long Swords"] : [], slotConstraints: pins };
        const result = await solveLexicographic(buildModel(pool.slice(0, count), q), highs);
        assert.strictEqual(result.status, "optimal");
        for (const [stat, value] of [["Strength", abilities], [crit, 1]]) {
          const grants = (result.breakdown[stat] || []).filter(a => a.source === set);
          assert.deepStrictEqual(grants.map(a => [a.bonus_type, a.value, a.setYieldingSlots]), count === 2 ? [["Artifact", value, ["Main Hand", "Off Hand"]]] : []);
        }
      });
    }
  }
  const members = dataset.items.filter(item => item.sets?.includes("Astute Alchemist"));
  for (const [count, overlap] of [[1, false], [2, false], [2, true]]) {
    await atest("Astute Alchemist poison and negative channels, pieces=" + count + ", overlap=" + overlap, async () => {
      const targets = ["Poison Spell Power", "Poison Lore", "Nullification", "Void Lore"];
      const pool = members.slice(0, count);
      const slotConstraints = Object.fromEntries(pool.map(i => [i.slot, { type: "pin", variant_id: i.variant_id }]));
      const declaredCredits = {};
      if (overlap) for (const [stat, value] of [[targets[0], 31], [targets[1], 7]]) {
        declaredCredits[stat + "||Artifact"] = { stat, value, bonus_type: "Artifact" };
      }
      const result = await solveLexicographic(buildModel(pool, { mlCap: 36, targets, slotConstraints, declaredCredits }), highs);
      assert.strictEqual(result.status, "optimal");
      assert.deepStrictEqual(targets.map(stat => result.perTarget[stat]), [overlap ? 31 : count === 2 ? 30 : 0, overlap ? 7 : count === 2 ? 6 : 0, 148, 0]);
    });
  }
})().catch(error => fail("Named set activation", error));
