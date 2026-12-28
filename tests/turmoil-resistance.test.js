"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const Store = require("../web/persist");

test("#911 ML25 Turmoil Within keeps both Acid Resistance types and the rune arm qualifications", async () => {
  const {dataset, highs} = await solveEnv();
  const id = "The Turmoil Within (level 25)", stat = "Acid Resistance";
  const arm = dataset.items.find(v => v.variant_id === id);
  assert.deepStrictEqual([arm.ml, arm.type, arm.slot, arm.location_quest],
    [25, "Rune Arms", "Off Hand", "Return to Gianthold Tor"]);
  assert.deepStrictEqual(arm.augment_slots, ["Green", "Yellow"]);
  assert.deepStrictEqual(arm.affixes.map(a => [a.name, a.type, a.value]), [
    ["Maximum Charge Tier", "Untyped", 5], ["Rune Arm Imbue: Acid", "Untyped", 5], ["Acid Shot", "Bool", 1],
    ["Accuracy", "Competence", 4], [stat, "Competence", 5], [stat, "Insight", 10],
  ]);
  const targets = [stat, "Accuracy", "Cold Resistance"];
  const query = {mlCap: 25, race: "Human", targets,
    slotConstraints: {"Off Hand": {type: "pin", variant_id: id}}};
  const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
  assert.ok(Store.saveCharacter(Store.serializeCharacter(id, {priorities: targets}, {query}), store).ok);
  const loaded = Store.loadCharacter(id, store);
  assert.deepStrictEqual(loaded.inputs.priorities, targets);
  const solve = (variant, q = loaded.query) => solveLexicographic(buildModel([variant], q), highs);
  const result = await solve(arm);
  assert.strictEqual(result.status, "optimal");
  assert.ok(result.chosen.some(x => x.variant.variant_id === id));
  assert.deepStrictEqual(targets.map(t => result.effective[t]), [15, 4, 0]);
  assert.strictEqual(result.breakdown[stat].length, 2);
  for (const change of [{mlCap: 24}, {oath: "druid"}]) {
    assert.strictEqual((await solve(arm, {...query, ...change})).status, "infeasible");
  }
  // In-memory removals and same-type competitors isolate the existing stacking behavior.
  const [competence, insight] = arm.affixes.slice(4);
  for (const [extra, total] of [
    [[], 0], [[competence], 5], [[insight], 10], [[competence, insight, competence, insight], 15],
    [[competence, insight, {...competence, value: 8}], 18],
    [[competence, insight, {...insight, value: 13}], 18],
  ]) {
    const r = await solve({...arm, affixes: [...arm.affixes.slice(0, 4), ...extra]});
    assert.deepStrictEqual(targets.map(t => r.effective[t]), [total, 4, 0]);
  }
});
