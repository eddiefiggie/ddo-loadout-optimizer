"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const Store = require("../web/persist");

test("#911 saved block priorities retain individual ranks and eligibility", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  for (const [id, ml, slot, offset, rank, stats] of [
    ["Kobold Admiral's Tiller", 24, "Offhand", 3, 7, ["Axeblock", "Hammerblock"]],
    ["Guardian's Helmet (level 19)", 19, "Helm", 1, 5, ["Hammerblock"]],
    ["Guardian's Cloak (level 19)", 19, "Cloak", 0, 5, ["Axeblock", "Spearblock"]],
    ["Guardian's Cloak (level 27)", 27, "Cloak", 0, 6, ["Axeblock", "Spearblock"]],
  ]) {
    const host = dataset.items.find(h => h.variant_id === id);
    const targets = [...stats, "DR"];
    const query = {mlCap: ml, race: "Human", targets, slotConstraints: {[slot]: {type: "pin", variant_id: id}}};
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
    assert.strictEqual((await solve(host, {...query, mlCap: ml - 1})).status, "infeasible");
  }
});
