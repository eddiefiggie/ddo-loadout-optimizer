"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {equippedBody} = require("../web/results");
const {resolvePriorityAdd} = require("../web/wizard");

test("Cold of Night counts once as an individual priority and adds nothing to Utility", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const id = "Legendary The Cold of Night", stat = "Improved Cold Augmentation", utility = "Utility effects";
  const host = dataset.items.find(x => x.variant_id === id);
  assert.ok(resolvePriorityAdd(stat, vocab, []).ok && vocab.suggestions.includes(stat));
  assert.ok(vocab.presence.has(stat) && !vocab.magnitude.has(stat));
  assert.ok(vocab.utilityNotCounted.has(stat) && !vocab.utilityCounting.has(stat));
  const pool = {counting: vocab.utilityCounting, notCounted: vocab.utilityNotCounted, order: vocab.utilityOrder};
  async function solve(item, targets) {
    const model = buildModel([item], {mlCap: 33, targets, slotConstraints: {"Off Hand": {type: "pin", variant_id: id}}},
      [], [], [], [], {}, [], {}, pool);
    const result = await solveLexicographic(model, highs);
    assert.strictEqual(result.status, "optimal");
    return result;
  }
  const control = {...host, affixes: host.affixes.filter(a => a.name !== stat)};
  const ranked = await solve(host, [stat, utility]);
  assert.strictEqual(ranked.effective[stat], 1);
  assert.strictEqual((await solve(control, [stat])).effective[stat], 0);
  const onlyUtility = await solve(host, [utility]), without = await solve(control, [utility]);
  assert.deepStrictEqual(onlyUtility.utilityOrdered.secured, without.utilityOrdered.secured);
  assert.ok(!onlyUtility.utilityOrdered.secured.includes(stat));
  assert.strictEqual(onlyUtility.effective[stat], undefined);
  const picked = ranked.chosen.find(c => c.variant.variant_id === id);
  const note = "Improved Cold Augmentation IX: +3 caster levels when casting Cold spells of level 9 or lower.";
  for (const text of [affixText(host).join("\n"), equippedBody(picked.variant, -1, null, new Map())]) {
    assert.ok(text.includes(note));
    assert.ok(!text.includes(stat + " +9"));
  }
});
