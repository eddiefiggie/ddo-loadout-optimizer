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

test("Dolorous Focus grants five legendary DCs on both hosts and staff-only lore", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Evocation Focus", "Universal Spell Lore", "Universal Spell Power"];
  const options = dataset.viktranium.filter(o => o.name === "Dolorous Focus (legendary)");
  assert.strictEqual(options.length, 2);
  for (const [name, expected] of [
    ["Legendary Arcane Contraption", [5, 0, 34]],
    ["Legendary Calamitous Quarterstaff", [5, 5, 15]],
  ]) {
    const host = dataset.items.find(i => i.variant_id === name);
    const worn = [{ slot: host.slot, cardinality: 1, variants: [host] }];
    const r = await solveLexicographic({ mlCap: 36, targets, worn, viktranium: options }, highs);
    assert.deepStrictEqual(targets.map(t => r.effective[t]), expected);
    assert.strictEqual(r.vikPlaced.length, 1);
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
