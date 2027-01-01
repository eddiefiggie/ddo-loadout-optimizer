"use strict";
const historicalVariant = require("./_historicalVariant");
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
  ["Seasons of Change (Legendary)", "Combustion", 30, ["Legendary Giant's Platter", "Legendary Wild Flame", "Legendary Wild Frost"]],
  ["The Desert's Starless Nights", "Void Lore", 2, ["Bracers of the Demon's Consort", "Bramble-Casters", "Dusk Heart", "Hruvayah's Medallion", "Mummy Wrappings", "Ring of Baphomet", "Spectacles of Spirit Sight"]],
  ["The Desert's Writhing Storm", "Lightning Lore", 2, ["Cloak of the Zephyr", "Gloves of the Falcon", "Bow of the Elements (Air)", "Flint", "Golden Greaves", "Spiked Turban", "Storm", "Whirlwind", "Zephyr"]],
  ["Vulkoor's Chosen", "Poison Resistance", 10, ["Bracers of Deftness", "Pouch of Jerky", "Ancient Vulkoorim Dagger", "Collapsible Shortbow", "Shield of the Scorpion", "Silken Mail", "Spectral Gloves", "Sting", "The Blood Stone", "Vulkoorim Dervish Robe", "Vulkoorim Fighting Leathers", "Vulkoorim Pendant"]],
  ["Epic Oasis of Morality", "Healing Lore", 4, ["Epic Adherent's Pendant", "Epic Chainmail Coif", "Epic Bejeweled Letter Opener", "Epic Coronation Shield", "Epic Shining Crest of St. Markus", "Epic Vambraces of Inner Light", "Epic Ward of Undeath"]],
  ["Epic Vulkoor's Chosen", "Poison Resistance", 20, ["Epic Bloodstone", "Epic Bracers of Deftness", "Epic Ancient Vulkoorim Dagger", "Epic Collapsible Shortbow", "Epic Pouch of Jerky", "Epic Shield of the Scorpion", "Epic Silken Mail", "Epic Spectral Gloves", "Epic Sting", "Epic Vulkoorim Dervish Robe", "Epic Vulkoorim Fighting Leathers", "Epic Vulkoorim Pendant"]],
  ["Epic Menechtarun Scavenger", "Sheltering", 10, ["Epic Sandstorm Glasses", "Epic Demon Scale Armor", "Epic Dynastic Falcata", "Epic Seal of the Earth", "Epic Stinkpelt's Hide", "Epic Thornlord", "Epic Tourney Armor", "Epic Weathered Targe"]],
  ["Epic Soul of the Red Dragon", "Melee Power", 10, ["Epic Helm of the Red Dragon", "Epic Red Dragonhide Armor", "Epic Red Dragonplate Armor", "Epic Red Dragonscale Armor", "Epic Red Dragonscale Docent", "Epic Red Dragonscale Robe"]],
  ["The Epic Desert's Writhing Storm", "Lightning Lore", 4, ["Epic Cloak of the Zephyr", "Epic Gloves of the Falcon", "Epic Bow of the Elements (Air)", "Epic Flint", "Epic Golden Greaves", "Epic Spiked Turban", "Epic Storm", "Epic Whirlwind", "Epic Zephyr"]],
  ["Oasis of Morality", "Healing Lore", 2, ["Adherent's Pendant", "Chainmail Coif", "Bejeweled Letter Opener", "Coronation Shield", "Shining Crest of St. Markus", "Vambraces of Inner Light", "Ward of Undeath"]],
  ["The Epic Desert's Starless Nights", "Void Lore", 4, ["Epic Bracers of the Demon's Consort", "Epic Bramble-Casters", "Epic Dusk Heart", "Epic Hruvayah's Medallion", "Epic Mummy Wrappings", "Epic Ring of Baphomet", "Epic Spectacles of Spirit Sight"]],
  ["Windlasher's Ferocity", "Doublestrike", 5, ["Cape of the Roc", "Dustless Boots", "Chaosblade", "Hyena Claw Necklace", "Marilith Chain", "Mirage", "Unkor's Cleaver", "Wolf Whistle"]],
  ["Epic Windlasher's Ferocity", "Doublestrike", 10, ["Epic Cape of the Roc", "Epic Dustless Boots", "Epic Chaosblade", "Epic Hyena Claw Necklace", "Epic Marilith Chain", "Epic Mirage", "Epic Unkor's Cleaver", "Epic Wolf Whistle"]],
  ["Legendary Soul of the Red Dragon", "Melee Power", 15, ["Legendary Helm of the Red Dragon", "Legendary Red Dragonhide Armor", "Legendary Red Dragonplate Armor", "Legendary Red Dragonscale Armor", "Legendary Red Dragonscale Docent", "Legendary Red Dragonscale Robe", "Perfected Helm of the Red Dragon"]],
  ["Legendary Menechtarun Scavenger", "Sheltering", 15, ["Legendary Sandstorm Glasses", "Legendary Demon Scale Armor", "Legendary Dynastic Falcata", "Legendary Seal of the Earth", "Legendary Stinkpelt's Hide", "Legendary Thornlord", "Legendary Tourney Armor", "Legendary Weathered Targe"]],
  ["Legendary Windlasher's Ferocity", "Doublestrike", 15, ["Legendary Cape of the Roc", "Legendary Dustless Boots", "Legendary Chaosblade", "Legendary Hyena Claw Necklace", "Legendary Marilith Chain", "Legendary Mirage", "Legendary Unkor's Cleaver", "Legendary Wolf Whistle"]],
  ["The Legendary Desert's Starless Nights", "Void Lore", 6, ["Legendary Bracers of the Demon's Consort", "Legendary Bramble-Casters", "Legendary Dusk Heart", "Legendary Hruvayah's Medallion", "Legendary Mummy Wrappings", "Legendary Ring of Baphomet", "Legendary Spectacles of Spirit Sight", "Perfected Bracers of the Demon's Consort"]],
  ["Legendary Oasis of Morality", "Healing Lore", 6, ["Legendary Adherent's Pendant", "Legendary Chainmail Coif", "Legendary Bejeweled Letter Opener", "Legendary Coronation Shield", "Legendary Shining Crest of St. Markus", "Legendary Vambraces of Inner Light", "Legendary Ward of Undeath"]],
  ["Legendary Vulkoor's Chosen", "Poison Resistance", 30, ["Legendary Bloodstone", "Legendary Bracers of Deftness", "Legendary Ancient Vulkoorim Dagger", "Legendary Collapsible Shortbow", "Legendary Pouch of Jerky", "Legendary Shield of the Scorpion", "Legendary Silken Mail", "Legendary Spectral Gloves", "Legendary Sting", "Legendary Vulkoorim Dervish Robe", "Legendary Vulkoorim Fighting Leathers", "Legendary Vulkoorim Pendant", "Perfected Bloodstone", "Perfected Vulkoorim Pendant"]],
  ["The Legendary Desert's Writhing Storm", "Lightning Lore", 6, ["Legendary Cloak of the Zephyr", "Legendary Gloves of the Falcon", "Legendary Bow of the Elements (Air)", "Legendary Flint", "Legendary Golden Greaves", "Legendary Spiked Turban", "Legendary Storm", "Legendary Whirlwind", "Legendary Zephyr"]],
  ["Temple's Tempest", "Melee Power", 5, ["Eyes of the Howling Hatred", "Hurricane Insignia", "Docent of the Howling Hatred", "Heavy Armor of the Howling Hatred", "Light Armor of the Howling Hatred", "Medium Armor of the Howling Hatred", "Robes of the Howling Hatred", "The Earth and the Sky"]],
  ["Legendary Temple's Tempest", "Melee Power", 15, ["Legendary Eyes of the Howling Hatred", "Legendary Hurricane Insignia", "Legendary Docent of the Howling Hatred", "Legendary Heavy Armor of the Howling Hatred", "Legendary Light Armor of the Howling Hatred", "Legendary Medium Armor of the Howling Hatred", "Legendary Robes of the Howling Hatred", "Legendary The Earth and the Sky"]],
  ["Temple's Tide", "Melee Power", 5, ["Bracelets of Subtle Life", "Eyes of the Crushing Wave", "Docent of the Crushing Wave", "Heavy Armor of the Crushing Wave", "Light Armor of the Crushing Wave", "Medium Armor of the Crushing Wave", "Robes of the Crushing Wave", "The Flame and the Frost"]],
  ["Legendary Temple's Tide", "Melee Power", 15, ["Legendary Bracelets of Subtle Life", "Legendary Eyes of the Crushing Wave", "Legendary Docent of the Crushing Wave", "Legendary Heavy Armor of the Crushing Wave", "Legendary Light Armor of the Crushing Wave", "Legendary Medium Armor of the Crushing Wave", "Legendary Robes of the Crushing Wave", "Legendary The Flame and the Frost"]],
  ["Temple's Monolith", "Melee Power", 5, ["Black Earth Guardian's Lenses", "Pendant of Subtle Pain", "Docent of the Black Earth", "Eyes of the Black Earth", "Heavy Armor of the Black Earth", "Light Armor of the Black Earth", "Medium Armor of the Black Earth", "Robes of the Black Earth", "The Earth and the Sky"]],
  ["Temple's Inferno", "Melee Power", 5, ["Blazing Sniper's Sights", "Flame Priest's Focus", "Docent of the Eternal Flame", "Eternal Flameguard's Lenses", "Eyes of the Eternal Flame", "Heavy Armor of the Eternal Flame", "Light Armor of the Eternal Flame", "Medium Armor of the Eternal Flame", "Robes of the Eternal Flame", "The Flame and the Frost"]],
  ["Legendary Temple's Monolith", "Melee Power", 15, ["Legendary Black Earth Guardian's Lenses", "Legendary Pendant of Subtle Pain", "Legendary Docent of the Black Earth", "Legendary Eyes of the Black Earth", "Legendary Heavy Armor of the Black Earth", "Legendary Light Armor of the Black Earth", "Legendary Medium Armor of the Black Earth", "Legendary Robes of the Black Earth", "Legendary The Earth and the Sky"]],
  ["Legendary Temple's Inferno", "Melee Power", 15, ["Legendary Blazing Sniper's Sights", "Legendary Flame Priest's Focus", "Legendary Docent of the Eternal Flame", "Legendary Eternal Flameguard's Lenses", "Legendary Eyes of the Eternal Flame", "Legendary Heavy Armor of the Eternal Flame", "Legendary Light Armor of the Eternal Flame", "Legendary Medium Armor of the Eternal Flame", "Legendary Robes of the Eternal Flame", "Legendary The Flame and the Frost"]]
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
        const pool = ids.slice(0, count).map(id => {
          const member = members.find(item => item.variant_id === id);
          return member.source_pending ? historicalVariant(member) : member;
        });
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
