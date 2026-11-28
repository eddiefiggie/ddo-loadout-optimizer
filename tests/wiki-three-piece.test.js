"use strict";
const assert = require("assert");
const { test, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden.js");
const { buildModel, twinIdOf } = require("../web/model.js");
const { solveLexicographic } = require("../web/solver.js");

// Member populations and representative Artifact targets from the linked Wiki receipts.
const groups = [
  ["Beacon of Magic (Heroic)", "Combustion", 20, ["Barovian Nobles' Regalia", "Blurfingered Gloves", "Burnscar Sash", "Memory of Fine Regalia", "Silverthread Belt", "Thrummingspark Cord"]],
  ["Beacon of Magic (Legendary)", "Combustion", 25, ["Legendary Barovian Nobles' Regalia", "Legendary Blurfingered Gloves", "Legendary Burnscar Sash", "Legendary Memory of Fine Regalia", "Legendary Silverthread Belt", "Legendary Thrummingspark Cord", "Mantle of Escher"]],
  ["Esoteric Initiate", "Combustion", 25, ["Aetherband", "Dusk Lenses", "Enigma Core", "Order's Garb"]],
  ["Guardian of the Gates", "Physical Sheltering", 5, ["Ironheart", "Standard Issue Faceplate", "Standard Issue Sigil", "Watch Captain's Platemail"]],
  ["Hruit's Influence", "Combustion", 25, ["Bronze Dragonscale Plate", "Pendant of the Azure Sea", "Sunstone Gauntlets", "Pendant of the Azure Sky"]],
  ["Knight of the Shadows (Heroic)", "Physical Sheltering", 5, ["Feargaze", "Platemail of the Barovian Lord", "Plateshard Belt", "Rune-Sigiled Belt"]],
  ["Knight of the Shadows (Legendary)", "Physical Sheltering", 30, ["Legendary Feargaze", "Legendary Platemail of the Barovian Lord", "Legendary Plateshard Belt", "Legendary Rune-Sigiled Belt", "Platemail of Strahd", "The Masque"]],
  ["Legendary Esoteric Initiate", "Combustion", 25, ["Attunement's Gaze", "Legendary Aetherband", "Legendary Enigma Core", "Legendary Dusk Lenses", "Legendary Order's Garb"]],
  ["Legendary Guardian of the Gates", "Physical Sheltering", 30, ["Citadel's Gaze", "Legendary Ironheart", "Legendary Standard Issue Sigil", "Legendary Standard Issue Faceplate", "Legendary Watch Captain's Platemail"]],
  ["Legendary Hruit's Influence", "Combustion", 30, ["Crystalline Gauntlets", "Legendary Bronze Dragonscale Plate", "Legendary Pendant of the Azure Sea", "Legendary Pendant of the Azure Sky", "Legendary Sunstone Gauntlets"]],
  ["Legendary Part of the Family", "Doublestrike", 15, ["Legendary Enforcer's Coat", "Legendary Family Recruit Sigil", "Legendary Hammerfist", "Legendary Enforcer's Plate", "Legendary Platinum Knuckles", "Legendary Turncoat", "Legendary Umbral Soul", "Legendary Wildcard", "The Family's Blessing"]],
  ["Legendary Profane Experiment", "Doublestrike", 15, ["Legendary Experiment Garb", "Legendary Experimenter's Goggles", "Legendary Spectre Boots", "Legendary Lenses of the Dark Depths", "Legendary Researcher's Leathers"]],
  ["Legendary Wallwatch", "Sneak Attack Dice", 3, ["Helm of the Final Watcher", "Legendary Wildheart", "Legendary Wildwood Gauntlets", "Legendary Wallwatch Circlet", "Legendary Wildwood Outfit", "Legendary Wildwood Vest"]],
  ["Part of the Family", "Doublestrike", 10, ["Enforcer's Coat", "Family Recruit Sigil", "Hammerfist", "Enforcer's Plate", "Platinum Knuckles", "Turncoat", "Umbral Soul", "Wildcard"]],
  ["Profane Experiment", "Doublestrike", 10, ["Experiment Garb", "Experimenter's Goggles", "Spectre Boots", "Lenses of the Dark Depths", "Researcher's Leathers"]],
  ["Silent Avenger (Heroic)", "Doublestrike", 5, ["Braided Cutcord", "Disciple of the Dawn", "Shadowhail Cloak", "Memory of Hiding in Darkness", "Mist-laden Vestment"]],
  ["Silent Avenger (Legendary)", "Doublestrike", 15, ["Legendary Braided Cutcord", "Legendary Disciple of the Dawn", "Legendary Shadowhail Cloak", "Legendary Memory of Hiding in Darkness", "Legendary Mist-laden Vestment", "Patience Through Peril", "The Invisible Cloak of Strahd", "Vestments of Ravenloft"]],
  ["Wallwatch", "Sneak Attack Dice", 1, ["Wallwatch Circlet", "Wildheart", "Wildwood Gauntlets", "Wildwood Outfit", "Wildwood Vest"]]
];

(async () => {
  const { dataset, highs } = await solveEnv();
  for (const [set, stat, value, ids] of groups) {
    await test(set + " membership, threshold and Artifact maximum", async () => {
      const members = dataset.items.filter(item => item.parsed_set_bonuses.some(tier => tier.set === set));
      assert.deepStrictEqual(members.map(item => item.variant_id).sort(), ids.slice().sort());
      const tier = members[0].parsed_set_bonuses.find(t => t.set === set);
      assert.strictEqual(tier.pieces_required, 3);
      assert.ok(tier.wiki_url.includes("oldid=730838"));
      if (/Beacon of Magic|Esoteric Initiate|Profane Experiment/.test(set)) {
        const channels = ["Combustion", "Corrosion", "Devotion", "Glaciation", "Impulse",
          "Magnetism", "Nullification", "Radiance", "Reconstruction", "Resonance"];
        const power = tier.affixes.filter(a => channels.includes(a.stat));
        assert.deepStrictEqual(power.map(a => a.stat).sort(), channels);
        assert.ok(power.every(a => a.bonus_type === "Artifact" && a.value === (set === "Beacon of Magic (Heroic)" ? 20 : 25)));
        assert.ok(!tier.affixes.some(a => a.stat === "Universal Spell Power"));
      }
      for (const [count, declared] of [[2, 0], [3, 0], [3, value + 1]]) {
        const pool = ids.slice(0, count).map(id => members.find(item => item.variant_id === id));
        const slotConstraints = {};
        for (const item of pool) slotConstraints[item.slot] = { type: "pin", variant_id: item.variant_id };
        const declaredCredits = declared ? {
          [stat + "||Artifact"]: { stat, bonus_type: "Artifact", value: declared },
        } : {};
        const result = await solveLexicographic(buildModel(pool, {
          mlCap: 36, targets: [stat], declaredCredits, slotConstraints,
          blocklist: pool.map(item => twinIdOf(item.variant_id)),
        }), highs);
        assert.strictEqual(result.status, "optimal");
        const artifact = (result.breakdown[stat] || []).filter(row => row.bonus_type === "Artifact");
        assert.deepStrictEqual(artifact.map(row => row.value), count === 2 ? [] : [declared || value]);
        if (count === 3 && !declared) assert.strictEqual(artifact[0].sourceKind, "set");
      }
    });
  }
})().catch(error => fail("Wiki set cohort setup", error));
