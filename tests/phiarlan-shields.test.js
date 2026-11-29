"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { migratePriorities } = require("../web/dataset");
const { affixText } = require("../web/browse");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("#1041 passive charged absorption is discoverable and scores one presence", async () => {
  const { dataset, highs, vocab } = await solveEnv();
  const effect = "Absorb Enchantment Spells";
  const old = effect + " clicky";
  assert.ok(vocab.suggestions.includes(effect));
  assert.ok(vocab.presence.has(effect));
  assert.ok(!vocab.suggestions.includes(old));
  const migrated = migratePriorities([old, effect], vocab);
  assert.deepStrictEqual(migrated.priorities, [effect]);
  const carriers = dataset.items.filter(i => i.affixes.some(a => a.name === effect));
  const names = ["Battered Phiarlan Shield", "Enhanced Phiarlan Veil Shield"]
    .flatMap(n => ["angular", "round"].map(shape => n + " (" + shape + ")"));
  assert.deepStrictEqual(carriers.map(i => i.variant_id).sort(), names.sort());
  for (const item of carriers) {
    assert.ok(affixText(item).some(t => t.includes(effect) && t.includes("passive") && t.includes("5 charges") && t.includes("5 per day")));
    assert.ok(!item.affixes.some(a => a.name === old));
    const targets = [...migrated.priorities, "Acid Absorption"];
    const result = await solveLexicographic(buildModel([item], { mlCap: 4, targets }), highs);
    assert.equal(result.status, "optimal");
    assert.equal(result.effective[effect], 1);
    assert.equal(result.effective["Acid Absorption"] || 0, item.variant_id.startsWith("Battered") ? 15 : 0);
  }
});
