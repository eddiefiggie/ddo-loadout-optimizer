"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

test("Dolorous Deception grants paired qualifying hit and damage with independent stacking", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Deception", "Sneak Attack Damage", "Sneak Attack Dice", "Deadly"];
  for (const [tier, name, hit, damage] of [
    ["heroic", "Agony's Eyes", 3, 5], ["legendary", "Legendary Agony's Eyes", 12, 18],
  ]) {
    const host = dataset.items.find(i => i.variant_id === name);
    const option = dataset.viktranium.find(o => o.name === "Dolorous Deception (" + tier + ")");
    assert.strictEqual(option.block_key, "craft:viktranium:Dolorous|Accessory:" + option.name);
    const worn = [{ slot: host.slot, cardinality: 1, variants: [host] }];
    const solve = () => solveLexicographic({ mlCap: 36, targets, worn, viktranium: [option] }, highs);
    const actual = await solve();
    assert.strictEqual(actual.vikPlaced.length, 1);
    assert.deepStrictEqual(targets.map(t => actual.effective[t]), [hit, damage, 0, 0]);
    const control = { variant_id: "stack control", source_item: "stack control", slot: "Feet", affixes:
      [["Enhancement", 7], ["Insight", 2]].map(([type, value]) => ({
        name: "Sneak Attack Damage", stat: "Sneak Attack Damage", type, bonus_type: type, value, unit: "flat",
      })), scaling: [], set_bonus: [], augment_slots: [] };
    worn.push({ slot: "Feet", cardinality: 1, variants: [control] });
    const stacked = await solve();
    assert.deepStrictEqual(targets.map(t => stacked.effective[t]), [hit, Math.max(damage, 7) + 2, 0, 0]);
  }
});

test("Dolorous Focus grants eight legendary DCs to all seven schools on both hosts and staff-only lore", async () => {
  const { dataset, highs } = await solveEnv();
  const schools = ["Abjuration", "Conjuration", "Enchantment", "Evocation", "Illusion",
    "Necromancy", "Transmutation"].map(s => s + " Focus");
  const targets = [...schools, "Universal Spell Lore", "Universal Spell Power"];
  const options = dataset.viktranium.filter(o => o.name === "Dolorous Focus (legendary)");
  assert.strictEqual(options.length, 2);
  for (const [name, expected] of [
    ["Legendary Arcane Contraption", [0, 34]],
    ["Legendary Calamitous Quarterstaff", [5, 15]],
  ]) {
    const host = dataset.items.find(i => i.variant_id === name);
    const worn = [{ slot: host.slot, cardinality: 1, variants: [host] }];
    const r = await solveLexicographic({ mlCap: 36, targets, worn, viktranium: options }, highs);
    assert.deepStrictEqual(targets.map(t => r.effective[t]), [...schools.map(() => 8), ...expected]);
    assert.strictEqual(r.vikPlaced.length, 1);
    const control = {variant_id: "DC overlap", slot: "Feet", affixes: [
      {name: schools[0], type: "Equipment", value: 9, unit: "flat"},
      {name: schools[1], type: "Equipment", value: 7, unit: "flat"},
      {name: schools[1], type: "Insight", value: 2, unit: "flat"},
    ], scaling: [], set_bonus: [], augment_slots: []};
    const stacked = await solveLexicographic({mlCap: 36, targets, viktranium: options,
      worn: [...worn, {slot: "Feet", cardinality: 1, variants: [control]}]}, highs);
    assert.deepStrictEqual(schools.map(s => stacked.effective[s]), [9, 10, 8, 8, 8, 8, 8]);
  }
});

test("heroic Dolorous Acid retains its on-critical effect rank only", async () => {
  const { dataset, highs } = await solveEnv();
  const host = dataset.items.find(i => i.variant_id === "Calamitous Quarterstaff");
  const option = dataset.viktranium.find(o => o.name === "Dolorous Acid (heroic)");
  const targets = ["Corroding", "Deadly"];
  const result = await solveLexicographic({mlCap: 8, targets, viktranium: [option],
    worn: [{slot: host.slot, cardinality: 1, variants: [host]}]}, highs);
  assert.strictEqual(result.status, "optimal");
  assert.deepStrictEqual(targets.map(t => result.effective[t]), [6, 0]);
});

test("Woeful Enhanced Ghostly grants the same two skills as worn Ghostly", async () => {
  const { dataset, highs } = await solveEnv();
  const cloak = dataset.items.find(i => i.variant_id === "Cloak of Invisibility");
  for (const [name, tier] of [["Downcast Robe", "heroic"], ["Legendary Downcast Robe", "legendary"]]) {
    const robe = dataset.items.find(i => i.variant_id === name);
    const recipe = dataset.viktranium.find(o => o.name === "Woeful Enhanced Ghostly (" + tier + ")");
    const targets = ["Hide", "Move Silently", "Enhanced Ghostly"];
    const worn = [robe, cloak].map(item => ({slot: item.slot, cardinality: 1, variants: [item]}));
    const overlap = {...cloak, affixes: [
      {name: "Hide", type: "Enhancement", value: 7, unit: "flat"},
      {name: "Move Silently", type: "Insight", value: 2, unit: "flat"},
    ]};
    const overlapSlot = {slot: cloak.slot, cardinality: 1, variants: [overlap]};
    for (const [items, options, expected] of [
      [[worn[0], overlapSlot], [recipe], [7, 7, 1]], [[worn[0]], [recipe], [5, 5, 1]], [[worn[1]], [], [5, 5, 0]], [worn, [recipe], [5, 5, 1]],
    ]) {
      const result = await solveLexicographic({mlCap: Math.max(robe.ml, cloak.ml), targets,
        worn: items, viktranium: options}, highs);
      assert.strictEqual(result.status, "optimal");
      assert.deepStrictEqual(targets.map(t => result.effective[t]), expected);
    }
    assert.deepStrictEqual(recipe.affixes.map(a => [a.stat, a.bonus_type, a.value]), [
      ["Enhanced Ghostly", "Bool", 1], ["Hide", "Enhancement", 5], ["Move Silently", "Enhancement", 5],
    ]);
  }
});
