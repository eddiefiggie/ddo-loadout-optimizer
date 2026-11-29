"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("Chaos bottles keep Potency per channel and conditional effects as presences", async () => {
  const { dataset, highs } = await solveEnv();
  const powers = ["Combustion", "Corrosion", "Devotion", "Glaciation", "Impulse",
    "Magnetism", "Nullification", "Radiance", "Reconstruction", "Resonance"];
  const other = ["Wizardry", "Magical Sheltering", "Spell Turmoil", "Taint of Chaos"];
  for (const [name, power, wizardry, sheltering] of [
    ["Chaos in a Bottle", 52, 129, 16], ["Legendary Chaos in a Bottle", 98, 269, 33],
  ]) {
    const item = dataset.items.find(i => i.variant_id === name);
    for (const overlap of [0, 60]) {
      const declaredCredits = overlap ? {
        "Combustion||Equipment": { stat: "Combustion", bonus_type: "Equipment", value: overlap },
      } : {};
      const result = await solveLexicographic(buildModel([item], {
        targets: [...powers, ...other], mlCap: item.ml, declaredCredits,
        slotConstraints: { Trinket: { type: "pin", variant_id: name } },
      }), highs);
      assert.strictEqual(result.status, "optimal");
      for (const channel of powers) {
        assert.strictEqual(result.effective[channel], channel === "Combustion" ? Math.max(power, overlap) : power);
        assert.deepStrictEqual(result.breakdown[channel].map(row => row.bonus_type), ["Equipment"]);
      }
      assert.deepStrictEqual(other.map(k => result.effective[k]), [wizardry, sheltering, 1, 1]);
    }
  }
});
