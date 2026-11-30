const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

atest("verified stones retain their units and stack by type in a pinned socket", async () => {
  const { dataset, highs } = await solveEnv();
  for (const [name, stat, type, value, unit, color] of [
    ["Sapphire of Snowpeaks Speed", "Movement Speed", "Enhancement", 30, "pct", "Blue"],
    ["Sapphire of Heroism", "Bluff", "Morale", 2, "flat", "Blue"],
    ["Sapphire of Greater Heroism", "Accuracy", "Morale", 4, "flat", "Blue"],
    ["Topaz of Minor Rage", "Rage Charges", "Enhancement", 1, "flat", "Yellow"],
    ["Topaz of Minor Smiting", "Smite Evil charges", "Enhancement", 1, "flat", "Yellow"],
    ["Topaz of Lesser Dragonmarks", "Lesser Dragonmark Charges", "Enhancement", 1, "flat", "Yellow"],
    ["Arrowbound Topaz", "Doubleshot", "Enhancement", 4, "pct", "Yellow"],
    ["Legendary Arrowbound Topaz", "Doubleshot", "Enhancement", 8, "pct", "Yellow"],
    ["Swordcrossed Topaz", "Doublestrike", "Enhancement", 6, "pct", "Yellow"],
    ["Legendary Swordcrossed Topaz", "Doublestrike", "Enhancement", 15, "pct", "Yellow"],
    ["The Art of Sabotage, Vol. 1", "Armor-Piercing", "Enhancement", 14, "pct", "Yellow"],
    ["The Art of Sabotage, Vol. 3", "Armor-Piercing", "Enhancement", 22, "pct", "Yellow"],
    ["Moment to Moment", "Action Boost Charges", "Enhancement", 1, "flat", "Yellow"],
    ["Legendary Moment to Legendary Moment", "Action Boost Charges", "Enhancement", 3, "flat", "Yellow"],
    ["Undying Sapphire", "Unconsciousness Range", "Enhancement", 65, "flat", "Blue"],
    ["Legendary Undying Sapphire", "Unconsciousness Range", "Enhancement", 225, "flat", "Blue"],
    ["Sapphire of Riposte", "Reflex Save", "Insight", 2, "flat", "Blue"],
    ["Legendary Sapphire of Riposte", "Armor Class", "Insight", 6, "flat", "Blue"],
    ["Sapphire of Dodge +16%", "Dodge", "Enhancement", 16, "pct", "Blue"],
    ["Facet of Condensed Power", "Magical Efficiency", "Enhancement", 10, "pct", "Green"],
    ["Essence of Pomura's Memento", "Acid Lore", "Insight", 5, "pct", "Green"],
    ["Diamond of Balance +22", "Balance", "Competence", 22, "flat", "Colorless"],
    ["Topaz of Damage +12", "Deadly", "Competence", 12, "flat", "Yellow"],
    ["Ruby of Nullification 166", "Nullification", "Equipment", 166, "flat", "Red"],
  ]) {
    const stone = dataset.items.find(row => row.variant_id === name);
    const base = dataset.items.find(row => row.category !== "augment" && row.augment_slots_norm?.colors.includes(color));
    assert.ok(base && stone, name);
    assert.strictEqual(stone.affixes.find(a => a.name === stat).unit, unit, name);
    for (const other of [0, value + 1]) {
      const host = { ...base, affixes: [{ name: stat, type, value: other, unit, eligible: true }] };
      const model = buildModel([stone, host], { mlCap: 36, targets: [stat], pinnedAugments: [name] });
      const result = await solveLexicographic(model, highs);
      assert.strictEqual(result.status, "optimal", name);
      assert.ok(result.augmentsPlaced.some(a => a.variant_id === name), name);
      assert.strictEqual(result.perTarget[stat], Math.max(value, other), name);
    }
  }
});

atest("Sun and Moon gems respect source units, matching sockets and same-type maxima", async () => {
  const { dataset, highs } = await solveEnv();
  for (const [name, color, stat, type, value, unit] of [
    ["Solar Gem of Critical Confirmation (Heroic)", "Sun", "Seeker", "Artifact", 2, "flat"],
    ["Solar Gem of Critical Confirmation (Legendary)", "Sun", "Seeker", "Artifact", 4, "flat"],
    ["Lunar Gem of Magical Protection (Epic)", "Moon", "Magical Sheltering", "Profane", 20, "flat"],
    ["Lunar Gem of Spell Difficulty (Epic)", "Moon", "Evocation Focus", "Profane", 2, "flat"],
    ["Lunar Gem of Spellpower (Epic)", "Moon", "Combustion", "Profane", 20, "flat"],
    ["Lunar Gem of Weapon Damage (Heroic)", "Moon", "Deadly", "Profane", 2, "flat"],
    ["Lunar Gem of Natural Armor (Heroic)", "Moon", "Armor Class", "Profane", 5, "flat"],
    ["Solar Gem of Threat Increase (Heroic)", "Sun", "Incite", "Artifact", 50, "pct"],
    ["Solar Gem of Threat Decrease (Legendary)", "Sun", "Mystic Diversion", "Artifact", 20, "pct"],
    ["Solar Gem of Heal and Listen (Legendary)", "Sun", "Concentration", "Artifact", 6, "flat"],
  ]) {
    const stone = dataset.items.find(row => row.variant_id === name);
    const affix = stone.affixes.find(a => a.name === stat);
    assert.deepStrictEqual([affix.type, affix.value, affix.unit], [type, value, unit]);
    const allowed = color === "Sun" ? ["Armor", "Helmet", "Cloak", "Goggles", "Trinket"]
      : ["Gloves", "Bracers", "Belt", "Necklace", "Boots"];
    const hosts = dataset.items.filter(row => row.augment_slots_norm?.colors.includes(color));
    assert.ok(hosts.length && hosts.every(row => allowed.includes(row.slot)));
    for (const overlap of [0, value + 1]) {
      const host = {...hosts[0], affixes: [{ name: stat, type, value: overlap, unit, eligible: true }]};
      const result = await solveLexicographic(buildModel([host, stone], {
        mlCap: 36, targets: [stat], pinnedAugments: [name],
      }), highs);
      assert.strictEqual(result.status, "optimal");
      assert.ok(result.augmentsPlaced.some(row => row.variant_id === name));
      assert.strictEqual(result.perTarget[stat], Math.max(value, overlap));
    }
  }
});

atest("standard stones keep typed maxima and the two distinct Swiftness attack scopes", async () => {
  const { dataset, highs } = await solveEnv();
  for (const [name, color, grants] of [
    ["Topaz of Striding 10%", "Yellow", {"Movement Speed": 10}],
    ["Topaz of Swiftness 5%", "Yellow", {"Movement Speed": 30, "Melee Alacrity": 5, "Ranged Alacrity": 0}],
    ["Topaz of Swiftness 10%", "Yellow", {"Movement Speed": 30, "Melee Alacrity": 10, "Ranged Alacrity": 0}],
    ["Topaz of Swiftness 15%", "Yellow", {"Movement Speed": 30, "Melee Alacrity": 15, "Ranged Alacrity": 15}],
    ["Sapphire of Dodge +1%", "Blue", {Dodge: 1}],
    ["Sapphire of Light Fortification", "Blue", {Fortification: 25}],
    ...[5, 10, 15].map(value => ["Sapphire of Spell Agility +" + value + "%", "Blue", {"Arcane Casting Dexterity": value}]),
  ]) {
    const gem = dataset.items.find(row => row.variant_id === name);
    const base = dataset.items.find(row => row.augment_slots_norm?.colors.includes(color));
    const targets = Object.keys(grants);
    for (const [stat, amount] of Object.entries(grants)) {
      const affix = gem.affixes.find(a => a.name === stat);
      if (amount === 0) assert.ok(!affix, name);
      else assert.deepStrictEqual([affix.type, affix.unit, affix.value], ["Enhancement", "pct", amount], name);
    }
    for (const bonus of [0, 40]) {
      const host = {...base, affixes: bonus ? targets.map(stat => ({
        name: stat, type: "Enhancement", unit: "pct", value: bonus, eligible: true,
      })) : []};
      const result = await solveLexicographic(buildModel([host, gem], {mlCap: 36, targets, pinnedAugments: [name]}), highs);
      assert.strictEqual(result.status, "optimal");
      assert.ok(result.augmentsPlaced.some(row => row.variant_id === name));
      for (const stat of targets) assert.strictEqual(result.perTarget[stat], Math.max(bonus, grants[stat]), name);
    }
  }
});

atest("pinned named procs retain presence without granting permanent HP or spell power", async () => {
  const {dataset, highs} = await solveEnv();
  for (const [id, stat] of [["Crystallized Unicorn Tear", "False Life"],
                            ["Golem's Heart", "Magnetism"], ["Meteoric Star Ruby", "Combustion"],
                            ["Ruby Eye of Force", "Impulse"], ["Crystallized Drop of Tea", "Universal Spell Power"]]) {
    const stone = dataset.items.find(r => r.variant_id === id);
    const base = dataset.items.find(r => r.category !== "augment" && r.augment_slots_norm?.colors.includes(stone.slot));
    const priority = stone.affixes[0].name;
    const result = await solveLexicographic(buildModel([stone, {...base, affixes: []}], {
      mlCap: 36, targets: [priority, stat], pinnedAugments: [id],
    }), highs);
    assert.strictEqual(result.status, "optimal", id);
    assert.ok(result.augmentsPlaced.some(r => r.variant_id === id), id);
    assert.strictEqual(result.perTarget[priority], id === "Crystallized Drop of Tea" ? 4 : 1, id);
    assert.strictEqual(result.perTarget[stat], 0, id);
  }
});
