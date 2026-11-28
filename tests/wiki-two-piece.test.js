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
  ["Tyrannical Tinkerer", "Melee Power", 15, ["Legendary Tinkerer's Gloves", "Legendary Tinkerer's Goggles"]],
  ["Mroranon's Might", "Strength", 1, ["Belt of the Mroranon", "Helm of the Mroranon"]],
  ["Epic Mroranon's Might", "Strength", 2, ["Epic Belt of the Mroranon", "Epic Helm of the Mroranon"]],
  ["Legendary Mroranon's Might", "Strength", 3, ["Legendary Belt of the Mroranon", "Legendary Helm of the Mroranon"]],
  ["Silver Concord's Subtlety", "Armor-Piercing", 10, ["Cloak of the Silver Concord", "Ring of the Silver Concord"]],
  ["Epic Silver Concord's Subtlety", "Armor-Piercing", 20, ["Epic Cloak of the Silver Concord", "Epic Ring of the Silver Concord"]],
  ["Legendary Silver Concord's Subtlety", "Armor-Piercing", 30, ["Legendary Cloak of the Silver Concord", "Legendary Ring of the Silver Concord"]],
  ["Wards of House Kundarak", "Physical Sheltering", 10, ["Kundarak Warding Bracers", "Kundarak Warding Shield"]],
  ["Epic Wards of House Kundarak", "Physical Sheltering", 20, ["Epic Kundarak Warding Bracers", "Epic Kundarak Warding Shield"]],
  ["Legendary Wards of House Kundarak", "Physical Sheltering", 30, ["Legendary Kundarak Warding Bracers", "Legendary Kundarak Warding Shield"]],
  ["Shaman's Fury", "Fire Lore", 2, ["Shaman's Band", "Shaman's Beads"]],
  ["Epic Shaman's Fury", "Fire Lore", 4, ["Epic Shaman's Band", "Epic Shaman's Beads"]],
  ["Legendary Shaman's Fury", "Fire Lore", 6, ["Legendary Shaman's Band", "Legendary Shaman's Beads"]],
  ["Elder's Knowledge", "Ice Lore", 2, ["Elder's Cap", "Elder's Focus"]],
  ["Epic Elder's Knowledge", "Ice Lore", 4, ["Epic Elder's Cap", "Epic Elder's Focus"]],
  ["Legendary Elder's Knowledge", "Ice Lore", 6, ["Legendary Elder's Cap", "Legendary Elder's Focus"]],
  ["Divine Blessing", "Radiance Lore", 2, ["Sacred Helm", "Sacred Band"]],
  ["Legendary Divine Blessing", "Radiance Lore", 6, ["Legendary Sacred Helm", "Legendary Sacred Band"]],
  ["Draconic Prophecy", "Corrosion", 5, ["Dragon's Eye", "Azure Necklace of Prophecy", "Crimson Necklace of Prophecy", "Silver Necklace of Prophecy"]],
  ["Epic Draconic Prophecy", "Corrosion", 10, ["Epic Dragon's Eye", "Epic Azure Necklace of Prophecy", "Epic Crimson Necklace of Prophecy", "Epic Silver Necklace of Prophecy"]],
  ["Legendary Draconic Prophecy", "Corrosion", 15, ["Legendary Dragon's Eye", "Legendary Azure Necklace of Prophecy", "Legendary Crimson Necklace of Prophecy", "Legendary Silver Necklace of Prophecy", "Perfected Dragon's Eye"]],
  ["Heavy Warfare", "Melee Power", 5, ["Beacon of Day", "Beacon of Night"]],
  ["Heavy Warfare (Legendary)", "Melee Power", 15, ["Legendary Beacon of Day", "Legendary Beacon of Night"]],
  ["Seasons of Change", "Combustion", 10, ["Giant's Platter", "Wild Flame", "Wild Frost"]],
  ["Seasons of Change (Legendary)", "Combustion", 30, ["Legendary Giant's Platter", "Legendary Wild Flame", "Legendary Wild Frost"]]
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
        const pool = ids.slice(0, count).map(id => members.find(item => item.variant_id === id));
        const slotConstraints = {};
        const dualWield = pool.length === 2 && pool.every(item => item.slot === "Weapon");
        for (const item of pool) {
          const slot = dualWield && item === pool[1] ? "Off Hand" : item.slot;
          const pin = slotConstraints[slot] ||= { type: "pin", variant_ids: [] };
          pin.variant_ids.push(item.variant_id);
        }
        const declaredCredits = declared ? {
          [stat + "||Artifact"]: { stat, bonus_type: "Artifact", value: declared },
        } : {};
        const result = await solveLexicographic(buildModel(pool, {
          ...(dualWield ? { style: "one-hand", twoWeaponFighting: true } : {}),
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
