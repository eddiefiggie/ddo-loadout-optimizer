"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const Store = require("../web/persist");

test("#911 Ruler of Ruin retains one typed Intensity grant and independent neighbors", async () => {
  const {dataset, highs} = await solveEnv();
  const item = id => dataset.items.find(v => v.variant_id === id);
  const ring = item("Ruler of Ruin"), stat = "Kinetic Intensity";
  assert.deepStrictEqual(ring.affixes.map(a => [a.name, a.type, a.value]), [
    [stat, "Enhancement", 12], ["Kinetic Lore", "Equipment", 12], ["Force Absorption", "Enhancement", 12],
  ]);
  assert.strictEqual(ring.nearly_complete, "Spell Focus");
  assert.deepStrictEqual(ring.augment_slots, ["Blue"]);
  const targets = [stat, "Kinetic Lore", "Force Absorption", "Fire Intensity"];
  const query = {mlCap: 11, race: "Human", targets,
    slotConstraints: {Ring: {type: "pin", variant_id: ring.variant_id}}};
  const saved = Store.serializeCharacter("Ruler", {priorities: targets}, {query});
  const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
  assert.ok(Store.saveCharacter(saved, store).ok);
  const loaded = Store.loadCharacter("Ruler", store);
  assert.deepStrictEqual(loaded.inputs.priorities, targets);
  const solve = (pool, q) => solveLexicographic(buildModel(pool, q), highs);
  const result = await solve([ring], loaded.query);
  assert.strictEqual(result.status, "optimal");
  assert.deepStrictEqual(targets.map(t => result.effective[t]), [12, 12, 12, 0]);
  assert.strictEqual(result.breakdown[stat].length, 1);
  assert.strictEqual((await solve([ring], {...query, mlCap: 10})).status, "infeasible");
  const removed = await solve([{...ring, affixes: ring.affixes.slice(1)}], query);
  assert.deepStrictEqual(targets.map(t => removed.effective[t]), [0, 12, 12, 0]);
  // Regression controls for the existing optimizer's typed buckets.
  const legendary = item("Legendary Ruler of Ruin"), quality = item("The Butcher's Mind");
  const pair = await solve([ring, legendary], {...query, mlCap: 35,
    slotConstraints: {Ring: {type: "pin", variant_ids: [ring.variant_id, legendary.variant_id]}}});
  assert.strictEqual(pair.effective[stat], 24);
  const separate = await solve([ring, quality], {...query, mlCap: 35,
    slotConstraints: {...query.slotConstraints, "Off Hand": {type: "pin", variant_id: quality.variant_id}}});
  assert.strictEqual(separate.effective[stat], 19);
});
