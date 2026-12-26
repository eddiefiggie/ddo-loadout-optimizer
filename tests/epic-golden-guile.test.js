"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { migratePriorities } = require("../web/dataset");
const { affixText } = require("../web/browse");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("#1043 Epic Golden Guile separates Bluff credit from its sneak-attack proc", async () => {
  const { dataset, highs, vocab } = await solveEnv();
  const item = dataset.items.find(i => i.variant_id === "Epic Golden Guile");
  const obsolete = "Improved Deception +17 (Bug: Provides +5 to bluff, not";
  for (const enhancement of [0, 7]) {
    const declaredCredits = enhancement ? {
      "Bluff||Enhancement": { stat: "Bluff", bonus_type: "Enhancement", value: enhancement },
    } : {};
    const targets = ["Bluff", "Diplomacy", "Sneak Attack Dice", "Sneak Attack Damage", "Deception", "Improved Deception", obsolete];
    const result = await solveLexicographic(buildModel([item], { mlCap: 20, targets, declaredCredits,
      slotConstraints: { Necklace: { type: "pin", variant_id: item.variant_id } } }), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), [25 + Math.max(5, enhancement), 25, 0, 0, 0, 0, 0]);
  }
  assert.deepStrictEqual(migratePriorities([obsolete, "Bluff"], vocab).priorities, ["Bluff"]);
  assert.ok(!vocab.known.has(obsolete));
  const credits = stat => item.affixes.filter(a => a.name === stat).map(a => [a.type, a.value]);
  assert.deepStrictEqual(credits("Bluff"), [["Competence", 17], ["Exceptional", 8], ["Enhancement", 5]]);
  assert.deepStrictEqual(credits("Diplomacy"), [["Competence", 17], ["Exceptional", 8]]);
  assert.ok(item.affixes.some(a => a.name === "Bluff" && a.type === "Enhancement" && a.value === 5 && a.via === "Epic Golden Guile’s Improved Deception"));
  assert.ok(affixText(item).some(line => line.includes("10%") && line.includes("vulnerable to sneak attacks")));
});
