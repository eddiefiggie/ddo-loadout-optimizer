"use strict";
const assert = require("assert");
const { test, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden.js");
const { buildModel, twinIdOf } = require("../web/model.js");
const { solveLexicographic } = require("../web/solver.js");

// Member populations and representative Artifact targets from the linked Wiki receipts.
const groups = [
  ["Date With a Mind Flayer", "Artifact", 3, "Conjuration Focus", 1, ["Charm Bracelet", "Fancy Flayer's Cape", "Fancy Flayer's Date Night Duds", "Fancy Flayer's Headpiece", "Pair of Mind Flayer Nickels"]],
  ["Double Helix", "Insight", 2, "Physical Sheltering", 2, ["Ivy Helix", "Laurel Helix"]],
  ["Epic Kundarak Delving Equipment", "Artifact", 3, "Sneak Attack Dice", 2, ["Epic Kundarak Delving Boots", "Epic Kundarak Delving Goggles", "Epic Kundarak Delving Suit"]],
  ["Epic Raven's Eye", "Artifact", 2, "Accuracy", 3, ["Epic Raven's Sight", "Epic Raven's Talons"]],
  ["Epic Vulkoor's Might", "Artifact", 2, "Incite", 20, ["Epic Bracers of the Claw", "Epic Gloves of the Claw"]],
  ["Kundarak Delving Equipment", "Artifact", 3, "Sneak Attack Dice", 1, ["Kundarak Delving Boots", "Kundarak Delving Goggles", "Kundarak Delving Suit"]],
  ["Legendary Date With a Mind Flayer", "Artifact", 3, "Conjuration Focus", 3, ["Legendary Charm Bracelet", "Legendary Fancy Flayer's Cape", "Legendary Fancy Flayer's Date Night Duds", "Legendary Fancy Flayer's Headpiece", "Legendary Pair of Mind Flayer Nickels"]],
  ["Legendary Kundarak Delving Equipment", "Artifact", 3, "Sneak Attack Dice", 3, ["Legendary Kundarak Delving Boots", "Legendary Kundarak Delving Goggles", "Legendary Kundarak Delving Suit"]],
  ["Legendary Remodeling Renegade", "Artifact", 3, "Armor-Piercing", 30, ["Legendary Architect's Cloak", "Legendary Demolition Maul", "Legendary Home Renovation Hat", "Legendary Renovation Regalia", "Legendary The Renovator"]],
  ["Raven's Eye", "Artifact", 2, "Accuracy", 3, ["Raven's Sight", "Raven's Talons"]],
  ["Remodeling Renegade", "Artifact", 3, "Armor-Piercing", 10, ["Architect's Cloak", "Demolition Maul", "Home Renovation Hat", "Renovation Regalia", "The Renovator"]],
  ["Siren's Ward", "Artifact", 2, "Armor Class", 3, ["Siren's Belt", "Siren's Charm"]],
  ["Vulkoor's Might", "Artifact", 2, "Incite", 20, ["Bracers of the Claw", "Gloves of the Claw"]],
  ["Wayward Warrior", "Artifact", 2, "Armor Class", 2, ["Scales of the Exile", "Giant's Platter", "Tail of the Scorpion", "Vulkoor's Edge"]],
  ["Wayward Warrior (Legendary)", "Artifact", 2, "Armor Class", 5, ["Legendary Scales of the Exile", "Legendary Giant's Platter", "Legendary Tail of the Scorpion", "Legendary Vulkoor's Edge"]]
];
(async () => {
  const { dataset, highs } = await solveEnv();
  for (const [set, type, threshold, stat, value, ids] of groups) {
    await test(set + " membership, threshold and same-type maximum", async () => {
      const members = dataset.items.filter(item => item.parsed_set_bonuses.some(tier => tier.set === set));
      assert.deepStrictEqual(members.map(item => item.variant_id).sort(), ids.slice().sort());
      const tier = members[0].parsed_set_bonuses.find(t => t.set === set);
      assert.strictEqual(tier.pieces_required, threshold);
      assert.ok(tier.wiki_url.includes("oldid=730838"));
      const checks = [[threshold - 1, 0, stat, value], [threshold, 0, stat, value],
        [threshold, value + 1, stat, value]];
      if (set.includes("Remodeling Renegade")) {
        const power = set.startsWith("Legendary") ? 15 : 5;
        checks.push([3, 0, "Melee Power", 0], [4, 0, "Melee Power", power], [4, power + 1, "Melee Power", power]);
      }
      for (const [count, declared, target, amount] of checks) {
        const pool = ids.slice(0, count).map(id => members.find(item => item.variant_id === id));
        const slotConstraints = {};
        for (const item of pool) {
          const pin = slotConstraints[item.slot] ||= {type: "pin", variant_ids: []};
          pin.variant_ids.push(item.variant_id);
        }
        const declaredCredits = declared ? {
          [target + "||" + type]: { stat: target, bonus_type: type, value: declared },
        } : {};
        const result = await solveLexicographic(buildModel(pool, {
          mlCap: 36, targets: [target], declaredCredits, slotConstraints,
          blocklist: pool.map(item => twinIdOf(item.variant_id)),
        }), highs);
        assert.strictEqual(result.status, "optimal");
        const artifact = (result.breakdown[target] || []).filter(row => row.bonus_type === type);
        assert.deepStrictEqual(artifact.map(row => row.value), count < threshold || !amount ? [] : [declared || amount]);
        if (count >= threshold && amount && !declared) assert.strictEqual(artifact[0].sourceKind, "set");
      }
    });
  }
})().catch(error => fail("Wiki set cohort setup", error));
