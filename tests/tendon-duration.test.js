"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const Store = require("../web/persist");

test("#911 numeric duration carriers preserve saved priorities and independent grants", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const stat = "Tendon Slice";
  assert(vocab.known.has(stat));
  for (const [id, ml, slot, pos, seconds, neighbor, value] of [
    ["Legendary Wallwatch Circlet", 29, "Helm", 0, 10, "Accuracy", 20],
    ["Cloak of the Forest's Arrow", 13, "Cloak", 2, 6, "Doubleshot", 3],
    ["Cloak of the Forest's Blade", 13, "Cloak", 2, 6, "Doublestrike", 4],
    ["Legendary Cloak of the Forest's Arrow", 33, "Cloak", 2, 12, "Doubleshot", 8],
    ["Legendary Cloak of the Forest's Blade", 33, "Cloak", 2, 12, "Doublestrike", 10],
    ["Ludendorf Class Ring", 8, "Ring", 1, 4, "Doublestrike", 2],
    ["Legendary Ludendorf Class Ring", 34, "Ring", 1, 12, "Doublestrike", 8],
    ["Memories of the Mighty", 6, "Helm", 2, 3, "Strength", 4],
    ["Epic Memories of the Mighty", 23, "Helm", 2, 9, "Strength", 11],
    ["Bottle o' Rum", 7, "Main Hand", 3, 4, "Bleeding", 1],
    ["Legendary Bottle o' Rum", 31, "Main Hand", 3, 11, "Bleeding", 1],
  ]) {
    const host = dataset.items.find(h => h.variant_id === id);
    const field = host.affixes[pos];
    assert.deepStrictEqual([field.name, field.type, field.value, field.eligible], [stat, "Untyped", seconds, true]);
    assert.strictEqual(host.affixes.filter(f => f.name === stat).length, 1);
    const targets = [stat, neighbor];
    const query = {mlCap: ml, race: "Human", targets, slotConstraints: {[slot]: {type: "pin", variant_id: id}}};
    const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
    assert(Store.saveCharacter(Store.serializeCharacter(id, {priorities: targets}, {query}), store).ok);
    const loaded = Store.loadCharacter(id, store);
    assert.deepStrictEqual(loaded.inputs.priorities, targets);
    const solve = (item, q) => solveLexicographic(buildModel([item], q), highs);
    const pinned = await solve(host, loaded.query);
    assert.strictEqual(pinned.status, "optimal");
    assert.strictEqual(pinned.chosen[0].variant.variant_id, id);
    assert.deepStrictEqual(targets.map(t => pinned.effective[t]), [seconds, value]);
    assert.strictEqual(pinned.breakdown[stat].length, 1);
    const removed = await solve({...host, affixes: host.affixes.filter(f => f.name !== stat)}, query);
    assert.deepStrictEqual(targets.map(t => removed.effective[t]), [0, value]);
    assert.strictEqual((await solve(host, {...query, mlCap: ml - 1})).status, "infeasible");
  }
});

test("Heroic Wallwatch keeps its saved pin and neighbors without rewarding the reported broken proc", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const name = "Wallwatch Circlet";
  const stat = "Tendon Slice";
  const targets = [stat, "Accuracy", "Reflex Save", "Doubleshot"];
  const host = dataset.items.find(h => h.variant_id === name);
  assert(require("../web/wizard").resolvePriorityAdd(stat, vocab, []).ok);
  const query = {mlCap: 15, race: "Human", targets,
    slotConstraints: {Helm: {type: "pin", variant_id: name}}};
  const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
  assert(Store.saveCharacter(Store.serializeCharacter(name, {priorities: targets}, {query}), store).ok);
  const saved = Store.loadCharacter(name, store);
  assert.deepStrictEqual(saved.inputs.priorities, targets);
  const result = await solveLexicographic(buildModel([host], saved.query), highs);
  assert.strictEqual(result.status, "optimal");
  assert.strictEqual(result.chosen[0].variant.variant_id, name);
  assert.deepStrictEqual(targets.map(t => result.effective[t]), [0, 12, 7, 5]);
  assert.deepStrictEqual(result.breakdown[stat], []);
  assert.deepStrictEqual(host.augment_slots_norm.colors, ["Blue"]);
  assert.deepStrictEqual(host.sets, ["Wallwatch"]);
  assert.strictEqual(host.location_quest, "Ruinous Schemes");
  assert.strictEqual(host.eligible_affix_count, 3);
  for (const text of [require("../web/browse").affixText(host).join(" "),
    require("../web/results").equippedBody(host, -1, null, new Map())]) {
    assert.match(text, /Tendon Slice.*Wiki reports.*does not proc.*not scored/i);
  }
  assert(!dataset.items.find(h => h.variant_id === "Legendary Wallwatch Circlet").printed_effect_note);
});
