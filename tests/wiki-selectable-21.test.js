"use strict";
const assert = require("assert");
const { test, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

(async () => {
  const { dataset, highs } = await solveEnv();
  const item = name => dataset.items.find(v => v.variant_id === name);
  const slots = items => items.map(v => ({slot: v.slot, cardinality: 1, variants: [v]}));
  const solve = (items, targets, more = {}) => solveLexicographic({
    worn: slots(items), targets, mlCap: 36, ...more,
  }, highs);
  await test("Verified station choices activate only on selected distinct hosts", async () => {
    const defs = Object.entries(dataset.membership_set_defs).filter(([, d]) =>
      /\/(Lost_Purpose|Slave_Lords_Crafting)$/.test(d.wiki_url));
    assert.equal(defs.length, 24);
    for (const [name, def] of defs) {
      const hosts = dataset.items.filter(v => v.set_membership_slot?.pool.includes(name));
      assert.equal(hosts.length, def.wiki_url.endsWith("Lost_Purpose") ? (name.startsWith("Legendary") ? 24 : 20) : 15);
      const used = new Set();
      const distinct = hosts.filter(v => !used.has(v.slot) && used.add(v.slot));
      for (const tier of def.tiers) {
        const count = tier.pieces_required;
        const target = tier.affixes[0].stat;
        const choices = {membershipSetDefs: {[name]: def}, pinnedSets: [name]};
        const result = await solve(distinct.slice(0, count), [target], choices);
        assert.equal(result.status, "optimal");
        assert.ok(result.setsActive.some(t => t.set === name && t.pieces_required === count));
        assert.equal(new Set(result.membershipPlaced.map(p => p.host)).size, count);
        const short = await solve(distinct.slice(0, count - 1), [target], {membershipSetDefs: {[name]: def}});
        assert.ok(!short.setsActive.some(t => t.set === name && t.pieces_required === count));
      }
    }
  });
  await test("Winter seven-piece AC scores in the percentage bucket", async () => {
    const winter = ["Adamantine Bracers", "Chainmail of the First Snow", "Direwolf Belt", "Hyrsam's Fiddle",
      "Icon of the Bitterwind", "Legendary Cloak of Winter", "Legendary Crown of Snow"].map(item);
    const targets = ["Armor Class (%)", "Armor Class"];
    for (const count of [6, 7]) {
      const result = await solve(winter.slice(0, count), targets);
      const setAC = stat => (result.breakdown[stat] || []).filter(r => r.sourceKind === "set");
      assert.deepStrictEqual(setAC("Armor Class"), []);
      assert.deepStrictEqual(setAC("Armor Class (%)").map(r => r.value), count === 7 ? [15] : []);
    }
    const overlap = { variant_id: "AC overlap", slot: "Necklace",
      affixes: [{name: "Armor Class (%)", type: "Artifact", value: 20, eligible: true}] };
    const stronger = await solve([...winter, overlap], targets);
    assert.equal(stronger.effective["Armor Class (%)"], 20);
  });
  await test("#1279 heroic Cooking awards only the reviewed bonuses on legal pins", async () => {
    const { buildModel } = require("../web/model");
    const set = "Cooking by the Book", marker = "Cooking By the Book";
    const powers = ["Combustion", "Corrosion", "Devotion", "Glaciation", "Impulse",
      "Magnetism", "Nullification", "Radiance", "Reconstruction", "Resonance"];
    const category = require("../data/seed/compendium/cooking_category_receipts.json")[marker];
    assert.strictEqual(category.revision, 569985);
    const members = dataset.items.filter(v => v.sets?.includes(set));
    assert.deepStrictEqual(members.map(v => v.variant_id).sort(), category.names.slice().sort());
    for (const v of members) {
      assert.strictEqual(v.ml, 18);
      assert.ok(!v.source_pending);
      assert.deepStrictEqual(v.parsed_set_bonuses.filter(t => t.set === set).map(t =>
        [t.pieces_required, t.affixes.map(a => [a.stat, a.bonus_type, a.value])]), [
        [3, [...powers.map(stat => [stat, "Artifact", 20]), ["Imbue Dice", "Artifact", 1]]],
        [4, [["Melee Power", "Artifact", 5], ["Ranged Power", "Artifact", 5]]],
      ]);
    }
    const targets = ["Imbue Dice", "Melee Power", "Ranged Power", marker, ...powers, "Fire Lore", "Fire Intensity"];
    const gear = ["Sword Fish", "Cook's Coat", "Hat of the Head Chef", "Capelet of Cuisine"].map(item);
    for (const count of [2, 3, 4]) {
      const pool = gear.slice(0, count);
      const slotConstraints = Object.fromEntries(pool.map(v =>
        [v.slot === "Weapon" ? "Main Hand" : v.slot, { type: "pin", variant_id: v.variant_id }]));
      const result = await solveLexicographic(buildModel(pool, {
        targets, race: "Human", mlCap: 18, style: "one-hand", weaponTypes: ["Long Swords"], slotConstraints,
      }), highs);
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.perTarget[marker], 1);
      const values = stat => (result.breakdown[stat] || []).filter(a => a.source === set).map(a => a.value);
      for (const stat of powers) assert.deepStrictEqual(values(stat), count >= 3 ? [20] : [], stat);
      assert.deepStrictEqual(values("Fire Lore"), []);
      assert.deepStrictEqual(values("Fire Intensity"), []);
      assert.deepStrictEqual(values("Imbue Dice"), count >= 3 ? [1] : []);
      for (const stat of ["Melee Power", "Ranged Power"]) assert.deepStrictEqual(values(stat), count === 4 ? [5] : []);
    }
    const overlap = { variant_id: "Power overlap", slot: "Necklace", affixes: [
      { name: "Combustion", type: "Artifact", value: 25, eligible: true },
      { name: "Combustion", type: "Equipment", value: 7, eligible: true },
    ] };
    const stronger = await solve([...gear.slice(0, 3), overlap], ["Imbue Dice", "Combustion"]);
    assert.strictEqual(stronger.effective["Imbue Dice"], 1);
    assert.strictEqual(stronger.effective.Combustion, 32);
  });
  await test("Legendary Cooking covers all eight Wiki members and preserves both sword sets", async () => {
    const set = "Legendary Cooking by the Book";
    const names = ["Capelet of Cuisine", "Cook's Coat", "Feast of the Four Fighters Commemorative Cookbook",
      "First Course Finder", "Fried Sword Fish", "Frozen Sword Fish", "Hat of the Head Chef", "Sword Fish"];
    const members = names.map(n => item("Legendary " + n));
    assert.deepStrictEqual(dataset.items.filter(v => v.sets?.includes(set)).map(v => v.variant_id).sort(),
      members.map(v => v.variant_id).sort());
    assert.ok(members.slice(4, 6).every(v => v.sets.includes("Legendary Fried & Frozen Frenzy")));
    const pool = [members[0], members[1], members[2], members[6]];
    for (const count of [2, 3, 4]) {
      const result = await solve(pool.slice(0, count), ["Fire Intensity", "Combustion", "Melee Power"]);
      const values = stat => (result.breakdown[stat] || []).filter(r => r.sourceKind === "set").map(r => r.value);
      assert.deepStrictEqual(values("Fire Intensity"), count === 4 ? [15] : []);
      assert.deepStrictEqual(values("Combustion"), count >= 3 ? [25] : []);
      assert.deepStrictEqual(values("Melee Power"), count === 4 ? [15] : []);
    }
  });
})().catch(e => fail("Wiki station and set setup", e));
