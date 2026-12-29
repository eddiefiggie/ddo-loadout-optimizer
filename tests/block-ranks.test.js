"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const Store = require("../web/persist");

test("#911 saved block priorities retain individual ranks and eligibility", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  for (const [id, ml, slot, offset, rank, stats, race = "Human"] of [
    ["Kobold Admiral's Tiller", 24, "Offhand", 3, 7, ["Axeblock", "Hammerblock"]],
    ["Guardian's Helmet (level 19)", 19, "Helm", 1, 5, ["Hammerblock"]],
    ["Guardian's Cloak (level 19)", 19, "Cloak", 0, 5, ["Axeblock", "Spearblock"]],
    ["Guardian's Cloak (level 27)", 27, "Cloak", 0, 6, ["Axeblock", "Spearblock"]],
    ["Guardian's Helmet (level 27)", 27, "Helm", 1, 7, ["Hammerblock"]],
    ["Slave Master's Cloak", 8, "Cloak", 2, 2, ["Spearblock"]],
    ["Legendary Slave Master's Cloak", 28, "Cloak", 2, 8, ["Spearblock"]],
    ["Guardian Mantle", 6, "Offhand", 2, 3, ["Spearblock"]],
    ["Mantle of Stria", 5, "Cloak", 0, 3, ["Axeblock"]],
    ["Furor's Hide", 1, "Cloak", 0, 2, ["Axeblock"]],
    ["Ring of the Mire", 7, "Ring", 0, 3, ["Spearblock"]],
    ["Epic Ring of the Mire", 20, "Ring", 0, 10, ["Spearblock"]],
    ["Bramble-Casters", 11, "Gloves", 6, 5, ["Spearblock"]],
    ["Epic Bramble-Casters", 20, "Gloves", 6, 5, ["Spearblock"]],
    ["Legendary Bramble-Casters", 30, "Gloves", 6, 5, ["Spearblock"]],
    ["Silken Mail", 10, "Armor", 5, 5, ["Axeblock"]],
    ["Widow Weave Cloak", 9, "Cloak", 0, 3, ["Spearblock"]],
    ["The Falling Darkness", 27, "Offhand", 5, 7, ["Spearblock"]],
    ["Kobold Admiral's Uniform", 4, "Armor", 2, 3, ["Axeblock", "Spearblock"]],
    ["Fencer's Garb", 8, "Armor", 2, 3, ["Spearblock"]],
    ["Axe Bane", 1, "Bracers", 0, 2, ["Axeblock"]],
    ["Spear Bane", 1, "Bracers", 0, 2, ["Spearblock"]],
    ["Lost Docent of the Mastermind", 2, "Armor", 1, 2, ["Axeblock"], "Warforged"],
    ["Stonedust Chain", 2, "Armor", 2, 2, ["Axeblock"]],
    ["Stonedust Leather", 2, "Armor", 2, 2, ["Axeblock"]],
    ["Spider Silk Robe", 6, "Armor", 2, 2, ["Axeblock"]],
    ["Epic Silken Mail", 20, "Armor", 5, 10, ["Axeblock"]],
    ["Legendary Silken Mail", 30, "Armor", 9, 10, ["Axeblock"]],
  ]) {
    const host = dataset.items.find(h => h.variant_id === id);
    const targets = [...stats, "DR"];
    const query = {mlCap: ml, race, targets, slotConstraints: {[slot]: {type: "pin", variant_id: id}}};
    const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
    assert(Store.saveCharacter(Store.serializeCharacter(id, {priorities: targets}, {query}), store).ok);
    const loaded = Store.loadCharacter(id, store);
    assert.deepStrictEqual(loaded.inputs.priorities, targets);
    const solve = (item, q) => solveLexicographic(buildModel([item], q), highs);
    const pinned = await solve(host, loaded.query);
    assert.strictEqual(pinned.status, "optimal");
    assert.strictEqual(pinned.chosen[0].variant.variant_id, id);
    assert.strictEqual(pinned.effective.DR, 0);
    for (const [index, stat] of stats.entries()) {
      const a = host.affixes[offset + index];
      assert(vocab.known.has(stat));
      assert.deepStrictEqual([a.name, a.type, a.value, a.eligible], [stat, "Untyped", rank, true]);
      assert.strictEqual(pinned.effective[stat], rank);
      assert.strictEqual(pinned.breakdown[stat].length, 1);
      const removed = await solve({...host, affixes: host.affixes.filter(f => f.name !== stat)}, query);
      assert.deepStrictEqual(stats.map(t => removed.effective[t]), stats.map(t => t === stat ? 0 : rank));
    }
    assert.strictEqual(host.ml, ml);
    if (slot === "Armor") {
      assert.strictEqual((await solve(host, {...query, race: race === "Human" ? "Warforged" : "Human"})).status, "infeasible");
    }
    if (ml > 1) assert.strictEqual((await solve(host, {...query, mlCap: ml - 1})).status, "infeasible");
  }
});

test("#911 recertified armor keeps existing block ranks and race restrictions", async () => {
  const {dataset, highs} = await solveEnv();
  for (const [id, ml, race, stats, rank] of [
    ["Kobold Admiral's Uniform", 4, "Human", ["Axeblock", "Spearblock"], 3],
    ["Fencer's Garb", 8, "Human", ["Spearblock"], 3],
    ["Lost Docent of the Mastermind", 2, "Warforged", ["Axeblock"], 2],
  ]) {
    const host = dataset.items.find(h => h.variant_id === id);
    const solve = r => solveLexicographic(buildModel([host], {
      mlCap: ml, race: r, targets: stats, slotConstraints: {Armor: {type: "pin", variant_id: id}},
    }), highs);
    const result = await solve(race);
    assert.strictEqual(result.status, "optimal");
    for (const stat of stats) assert.strictEqual(result.effective[stat], rank);
    assert.strictEqual((await solve(race === "Human" ? "Warforged" : "Human")).status, "infeasible");
  }
});
