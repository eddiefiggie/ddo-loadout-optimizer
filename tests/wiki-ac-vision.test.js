"use strict";
const assert = require("assert");
const {test, fail} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {solveLexicographic} = require("../web/solver");

const paths = [
  ["Wards of House Kundarak", 2, 5], ["Epic Wards of House Kundarak", 2, 10],
  ["Legendary Wards of House Kundarak", 2, 15], ["Guardian of the Gates", 3, 10],
  ["Legendary Guardian of the Gates", 3, 15], ["Knight of the Shadows (Heroic)", 3, 10],
  ["Knight of the Shadows (Legendary)", 3, 15], ["Epic Siren's Ward", 2, 10],
  ["Legendary Siren's Ward", 2, 15], ["Legacy of Levikk", 2, 15],
  ["Devotion of the Firemouth", 3, 15], ["Devotion of the Firemouth", 3, 15, true],
  ["Armaments of the Archons", 3, 5, true], ["Legendary Armaments of the Archons", 3, 15, true],
];
(async () => {
  const {dataset, highs} = await solveEnv();
  const get = id => dataset.items.find(i => i.variant_id === id);
  const worn = pool => pool.map(i => ({slot: i.slot, cardinality: 1, variants: [i]}));
  const solve = (pool, targets, more = {}) =>
    solveLexicographic({mlCap: 36, worn: worn(pool), targets, ...more}, highs);
  for (const [name, threshold, amount, selectable] of paths) {
    await test(name + (selectable ? " selected" : " ordinary") + " AC threshold and overlap", async () => {
      const candidates = dataset.items.filter(i => selectable ? i.set_membership_slot?.pool.includes(name)
        : i.parsed_set_bonuses.some(t => t.set === name));
      const used = new Set();
      const members = candidates.filter(i => !used.has(i.slot) && used.add(i.slot)).slice(0, threshold);
      assert.equal(members.length, threshold);
      const options = selectable ? {membershipSetDefs: {[name]: dataset.membership_set_defs[name]}} : {};
      const targets = ["Armor Class (%)", "Armor Class"];
      for (const n of [threshold - 1, threshold]) {
        const r = await solve(members.slice(0,n), targets, options);
        assert.equal(r.status, "optimal");
        const credit = stat => (r.breakdown[stat] || []).filter(b => b.sourceKind === "set").map(b => b.value);
        assert.deepStrictEqual(credit(targets[0]), n === threshold ? [amount] : []);
        assert.deepStrictEqual(credit(targets[1]), []);
      }
      const overlap = {variant_id: "Independent AC control", slot: "Control",
        affixes: [{name: targets[0], type: "Artifact", value: 20, eligible: true}]};
      const stronger = await solve([...members, overlap], targets, options);
      assert.equal(stronger.effective[targets[0]], 20);
    });
  }
  await test("Station and Winter maximum HP keep their Legendary percentage channel", async () => {
    for (const [name, hp] of [["Armaments of the Archons", 5], ["Legendary Armaments of the Archons", 10]]) {
      const def = dataset.membership_set_defs[name];
      const used = new Set();
      const hosts = dataset.items.filter(v => v.set_membership_slot?.pool.includes(name)
        && !used.has(v.slot) && used.add(v.slot));
      const r = await solve(hosts, ["Conditioning", "Physical Sheltering", "Magical Sheltering"],
        {membershipSetDefs: {[name]: def}, pinnedSets: [name]});
      for (const [stat, expected] of [["Conditioning", hp], ["Physical Sheltering", hp === 5 ? 10 : 30],
        ["Magical Sheltering", hp === 5 ? 10 : 30]]) {
        assert.deepStrictEqual(r.breakdown[stat].filter(b => b.sourceKind === "set").map(b => b.value), [expected]);
      }
    }
    const tier = get("Adamantine Bracers").parsed_set_bonuses.find(t => t.set === "Eminence of Winter" && t.pieces_required === 4);
    assert.deepStrictEqual(tier.affixes.map(a => [a.stat, a.bonus_type, a.value]), [["Conditioning", "Legendary", 10]]);
  });
  await test("DM's Vision requires the Mantle and either Voice for one True Seeing presence", async () => {
    const names = ["Mantle of the Worldshaper", "Voice of the Master", "Epic Voice of the Master"];
    assert.deepStrictEqual(dataset.items.filter(i => i.sets?.includes("DM's Vision")).map(i => i.variant_id).sort(),
      names.slice().sort());
    const [m, v, e] = names.map(get);
    const independent = get("Bracelets of Flourishing Fauna");
    for (const [pool, value] of [[[m],0], [[v],0], [[e],0], [[v,e],0], [[m,v],1], [[m,e],1],
      [[m,v,independent],1]]) {
      const r = await solve(pool, ["True Seeing"]);
      assert.equal(r.status, "optimal");
      assert.equal(r.effective["True Seeing"] || 0, value);
      if (value && !pool.includes(independent)) {
        assert.equal(r.breakdown["True Seeing"][0].bonus_type, "Bool");
        assert.equal(r.breakdown["True Seeing"][0].sourceKind, "set");
      }
    }
  });
})().catch(e => fail("Wiki AC and Vision setup", e));
