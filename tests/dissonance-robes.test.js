"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("Dissonance robe spell power, Armor Class, presences and body-slot restrictions", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Armor Class", "Enhancement Bonus (Armor)", "Impulse", "Resonance",
    "Sonic Resistance", "Spell Resonance", "Soundproof", "Sonic Absorption"];
  for (const [name, ac, power, resist] of [
    ["Epic Robe of Dissonance", 6, 111, 36], ["Legendary Robe of Dissonance", 15, 146, 51],
  ]) {
    const item = dataset.items.find(i => i.variant_id === name);
    const query = { mlCap: item.ml, targets, race: "Human",
      slotConstraints: { Armor: { type: "pin", variant_id: name } } };
    for (const overlap of [false, true]) {
      const declaredCredits = overlap ? {
        "Resonance||Equipment": { stat: "Resonance", bonus_type: "Equipment", value: 120 },
        "Armor Class||Armor": { stat: "Armor Class", bonus_type: "Armor", value: 10 },
      } : {};
      const result = await solveLexicographic(buildModel([item], { ...query, declaredCredits }), highs);
      assert.strictEqual(result.status, "optimal");
      assert.deepStrictEqual(targets.map(t => result.effective[t]), [
        Math.max(ac, overlap ? 10 : 0), ac, power, Math.max(power, overlap ? 120 : 0), resist, 1, 1, 0,
      ]);
    }
    const blocked = await solveLexicographic(buildModel([item], { ...query, race: "Warforged" }), highs);
    assert.strictEqual(blocked.status, "infeasible");
  }
});
