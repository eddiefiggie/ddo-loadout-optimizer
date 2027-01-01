"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel, variantConflict} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {equippedBody} = require("../web/results");

test("Wretched Twilight tiers and Avithoul grant their printed qualifying damage", async () => {
  const {dataset, highs} = await solveEnv();
  const targets = ["Deception", "Sneak Attack Damage", "Accuracy", "Deadly", "Sneak Attack Dice"];
  const base = "Wretched Twilight", upgraded = base + " [Upgraded]", seal = "Seal of House Avithoul";
  for (const [ids, expected] of [
    [[base], [4, 6]], [[upgraded], [5, 8]], [[seal], [8, 13]],
    [[base, seal], [8, 13]], [[upgraded, seal], [8, 13]],
  ]) {
    const hosts = ids.map(id => dataset.items.find(v => v.variant_id === id));
    const slotConstraints = Object.fromEntries(hosts.map(h => [h.slot, {type: "pin", variant_id: h.variant_id}]));
    const result = await solveLexicographic(buildModel(hosts, {mlCap: 21, targets, slotConstraints}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), [...expected, 0, 0, 0]);
    for (const h of hosts) {
      const chosen = result.chosen.find(c => c.variant.variant_id === h.variant_id);
      assert.ok(chosen);
      const browse = affixText(h).join("\n");
      const equipped = equippedBody(chosen.variant, -1, null, new Map());
      const isBase = h.variant_id === base;
      assert.ok(browse.includes("Sneak Attack Damage +" + (isBase ? 6 : 8)));
      assert.ok(equipped.includes(isBase ? "Sneak Attack Bonus +4 +6" : "Sneak Attack Bonus +5 +8"));
      if (h.variant_id === seal) {
        assert.ok(browse.includes("Sneak Attack Damage +5 Insight"));
        assert.ok(equipped.includes("Insightful Sneak Attack Bonus +3 +5"));
      }
    }
  }
  const ring = dataset.items.find(v => v.variant_id === seal);
  const competing = {variant_id: "stack control", slot: "Feet", affixes:
    [["Enhancement", 7], ["Insight", 6]].map(([type, value]) =>
      ({name: "Sneak Attack Damage", stat: "Sneak Attack Damage", type, bonus_type: type, value, unit: "flat"})),
    scaling: [], set_bonus: [], augment_slots: []};
  const worn = [ring, competing].map(h => ({slot: h.slot, cardinality: 1, variants: [h]}));
  const stacked = await solveLexicographic({mlCap: 21, targets, worn}, highs);
  assert.strictEqual(stacked.status, "optimal");
  assert.deepStrictEqual(targets.map(t => stacked.effective[t]), [8, 14, 0, 0, 0]);
});

test("Named items keep their own qualifying damage and printed hit occurrences", async () => {
  const {dataset, highs} = await solveEnv();
  const targets = ["Deception", "Sneak Attack Damage", "Bluff", "Deadly", "Accuracy", "Sneak Attack Dice"];
  for (const [id, hit, damage, bluff = 0, rank = hit] of [["Drow Piwafwi", 5, 8], ["Rebellion", 5, 8], ["Bravo's Sword", 5, 8], ["Shard of the Shadowfell", 4, 6],
    ["Treason", 4, 5, 0, 3], ["Treason [Upgraded]", 5, 6, 0, 4], ["Tharne's Goggles", 5, 8],
    ["Goggles of Intuition", 2, 3], ["Lenses of Opportunity", 3, 5],
    ["Assassin Initiate's Leathers (level 13)", 2, 3], ["Assassin Initiate's Leathers (level 14)", 2, 3],
    ["Assassin Initiate's Leathers (level 15)", 3, 5],
    ["Backstabber's Gloves (level 12)", 4, 5, 10, 3], ["Backstabber's Gloves (level 13)", 5, 6, 11, 4],
    ["Backstabber's Gloves (level 14)", 5, 6, 13, 4]]) {
    const host = dataset.items.find(v => v.variant_id === id);
    if (id === "Shard of the Shadowfell") {
      assert.strictEqual(variantConflict(host, {mlCap: 15, race: "Shadar-Kai"}), null);
      assert.match(variantConflict(host, {mlCap: 15, race: "Human"}), /requires the Shadar-kai race/i);
    }
    for (const competitor of [0, 7, 9]) {
      const declaredCredits = competitor ? {"Sneak Attack Damage||Enhancement":
        {stat: "Sneak Attack Damage", bonus_type: "Enhancement", value: competitor}} : {};
      const result = await solveLexicographic(buildModel([host], {targets, mlCap: host.ml, declaredCredits, race: "Shadar-Kai",
        slotConstraints: {[host.slot === "Weapon" ? "Main Hand" : host.slot]: {type: "pin", variant_id: id}}}), highs);
      assert.strictEqual(result.status, "optimal");
      assert.deepStrictEqual(targets.map(t => result.effective[t]), [hit, Math.max(competitor, damage), bluff, 0, 0, 0]);
      const pick = result.chosen.find(c => c.variant.variant_id === id);
      assert.ok(affixText(host).includes("Sneak Attack Damage +" + damage));
      assert.ok(equippedBody(pick.variant, -1, null, new Map())
        .includes("Sneak Attack Bonus +" + rank + " +" + damage));
    }
  }
});

test("Epic gloves stack their separate Insight damage alongside the highest Enhancement", async () => {
  const {dataset, highs} = await solveEnv();
  for (const [ml, hit, bluff, insightHit, insightDamage] of [[23,6,17,1,2], [24,7,20,2,3], [25,8,20,3,5]]) {
    const id = "Backstabber's Gloves (level " + ml + ")";
    const host = dataset.items.find(v => v.variant_id === id);
    const targets = ["Deception", "Sneak Attack Damage", "Bluff", "Improved Deception", "Deadly", "Accuracy", "Sneak Attack Dice"];
    for (const [enh, ins] of [[0, 0], [7, 0], [9, 0], [0, 6], [9, 6]]) {
      const declaredCredits = {};
      for (const [bonus_type, value] of [["Enhancement", enh], ["Insight", ins]]) {
        if (value) declaredCredits["Sneak Attack Damage||" + bonus_type] = {stat: "Sneak Attack Damage", bonus_type, value};
      }
      const result = await solveLexicographic(buildModel([host], {targets, declaredCredits, mlCap: ml,
        slotConstraints: {Gloves: {type: "pin", variant_id: id}}}), highs);
      assert.strictEqual(result.status, "optimal");
      assert.deepStrictEqual(targets.map(t => result.effective[t]), [hit, Math.max(8, enh) + Math.max(insightDamage, ins), bluff, 5, 0, 0, 0]);
      const pick = result.chosen.find(c => c.variant.variant_id === id);
      const body = equippedBody(pick.variant, -1, null, new Map());
      assert.ok(body.includes("Sneak Attack Bonus +5 +8"));
      assert.ok(body.includes("Insightful Sneak Attack Bonus +" + insightHit + " +" + insightDamage));
      assert.ok(affixText(host).includes("Sneak Attack Damage +" + insightDamage + " Insight"));
    }
  }
});

for (const [ml, hit, damage, hp] of [
  [16, 1, 2, 20], [17, 1, 2, 20], [18, 2, 3, 30],
  [23, 3, 5, 40], [24, 4, 6, 40], [25, 5, 8, 40],
]) {
  test("#1338 Whisperchain ML" + ml + " keeps qualifying attack and damage independent", async () => {
    const {dataset, highs} = await solveEnv();
    const get = id => dataset.items.find(v => v.variant_id === id);
    const armor = historicalVariant(get("Whisperchain (level " + ml + ")"));
    const targets = ["Deception", "Sneak Attack Damage", "Accuracy", "Deadly",
      "Sneak Attack Dice", "Improved Deception", "Bluff", "False Life"];
    const query = {race: "Human", mlCap: ml, targets};
    const {pinConflict} = require("../web/model");
    assert.ok(pinConflict(armor, {...query, mlCap: ml - 1}));
    assert.ok(pinConflict(armor, {...query, race: "Warforged"}));
    async function solve(...hosts) {
      const slotConstraints = Object.fromEntries(hosts.map(v => [v.slot, {type: "pin", variant_id: v.variant_id}]));
      const result = await solveLexicographic(buildModel(hosts, {...query, slotConstraints}), highs);
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.chosen.length, hosts.length);
      return targets.map(k => result.effective[k]);
    }
    assert.deepStrictEqual(await solve(armor), [hit, damage, 0, 0, 0, 0, 0, hp]);
    assert.deepStrictEqual(armor.affixes.slice(5, 7).map(a => [a.name, a.type, a.value]),
      [["Deception", "Insight", hit], ["Sneak Attack Damage", "Insight", damage]]);
    assert.ok(affixText(armor).includes("Sneak Attack Damage +" + damage + " Insight"));
    assert.ok(equippedBody(armor, -1, null, new Map()).includes("Insightful Sneak Attack Bonus +" + hit + " +" + damage));
    const without = (...names) => ({...armor, affixes: armor.affixes.filter(a => !names.includes(a.name))});
    assert.deepStrictEqual(await solve(without(...targets.slice(0, 2))), [0, 0, 0, 0, 0, 0, 0, hp]);
    assert.deepStrictEqual(await solve(without(targets[1])), [hit, 0, 0, 0, 0, 0, 0, hp]);
    assert.deepStrictEqual(await solve(without(targets[0])), [0, damage, 0, 0, 0, 0, 0, hp]);
    // Stronger competing hit and weaker damage must select independent maxima.
    const control = {...get("Wretched Twilight"), affixes: [
      ...get("Wretched Twilight").affixes,
      {...armor.affixes[5], value: hit + 1}, {...armor.affixes[6], value: damage - 1},
    ]};
    assert.deepStrictEqual(await solve(armor, control), [4 + hit + 1, 6 + damage, 0, 0, 0, 0, 0, hp]);
  });
}
