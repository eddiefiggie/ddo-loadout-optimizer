"use strict";
const assert = require("assert");
const { test, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden.js");
const { buildModel, twinIdOf } = require("../web/model.js");
const { solveLexicographic } = require("../web/solver.js");

// Member populations and representative Artifact targets from the linked Wiki receipts.
const groups = [
  ["Air Savant", "Lightning Lore", 2, ["Calitomes' Ring", "Calitomes' Sash"]],
  ["Earth Savant", "Acid Lore", 2, ["Thamor's Belt", "Thamor's Ring"]],
  ["Fire Savant", "Fire Lore", 2, ["Kyrian's Band", "Singed Belt"]],
  ["Water Savant", "Ice Lore", 2, ["Telvi's Sash", "Telvi's Touch"]],
  ["Anger of the Avalanche", "Ice Lore", 6, ["Legendary Bracers of the Glacier", "Legendary Gloves of the Glacier"]],
  ["Chained Elementals", "Fire Lore", 6, ["Bound Elemental Ring of Acid", "Bound Elemental Ring of Flames", "Bound Elemental Ring of Frost", "Bound Elemental Ring of Lightning"]],
  ["Fastidious Fabricator", "Magical Sheltering", 30, ["Legendary Fabricator's Bracers", "Legendary Fabricator's Gauntlets"]],
  ["Mantle of Suulomades", "Doublestrike", 15, ["Devilscale Bracers", "The Heart of Suulomades"]],
  ["Masterful Magewright", "Spell Focus Mastery", 3, ["Legendary Magewright's Cloak", "Legendary Magewright's Spectacles"]],
  ["Mind and Matter", "Sheltering", 30, ["Legendary Omniscience", "Legendary Ring of Thelis", "Legendary Tumbleweed"]],
  ["Tyrannical Tinkerer", "Melee Power", 15, ["Legendary Tinkerer's Gloves", "Legendary Tinkerer's Goggles"]]
];

(async () => {
  const { dataset, highs } = await solveEnv();
  for (const [set, target, value, ids] of groups) {
    await test(set + " membership, threshold and Artifact maximum", async () => {
      const members = dataset.items.filter(item => item.parsed_set_bonuses.some(tier => tier.set === set));
      assert.deepStrictEqual(members.map(item => item.variant_id).sort(), ids.slice().sort());
      const tier = members[0].parsed_set_bonuses.find(t => t.set === set);
      assert.strictEqual(tier.pieces_required, 2);
      assert.ok(tier.wiki_url.includes("oldid=730838"));
      const stat = target === "Spell Focus Mastery" ? "Conjuration Focus" :
        target === "Sheltering" ? "Physical Sheltering" : target;
      for (const [count, declared] of [[1, 0], [2, 0], [2, value + 1]]) {
        const pool = members.slice(0, count);
        const slotConstraints = {};
        for (const item of pool) {
          const pin = slotConstraints[item.slot] ||= { type: "pin", variant_ids: [] };
          pin.variant_ids.push(item.variant_id);
        }
        const declaredCredits = declared ? {
          [stat + "||Artifact"]: { stat, bonus_type: "Artifact", value: declared },
        } : {};
        const result = await solveLexicographic(buildModel(pool, {
          mlCap: 36, targets: [stat], declaredCredits, slotConstraints,
          blocklist: pool.map(item => twinIdOf(item.variant_id)),
        }), highs);
        assert.strictEqual(result.status, "optimal");
        const artifact = (result.breakdown[stat] || []).filter(row => row.bonus_type === "Artifact");
        assert.deepStrictEqual(artifact.map(row => row.value), count === 1 ? [] : [declared || value]);
        if (count === 2 && !declared) assert.strictEqual(artifact[0].sourceKind, "set");
      }
    });
  }
})().catch(error => fail("Wiki set cohort setup", error));
