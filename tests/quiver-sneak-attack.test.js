"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

test("Epic Quiver of Alacrity grants qualifying attack and damage in separate Insight channels", async () => {
  const { dataset, highs } = await solveEnv();
  const host = dataset.items.find(i => i.variant_id === "Epic Quiver of Alacrity");
  const targets = ["Deception", "Sneak Attack Damage", "Accuracy", "Deadly", "Sneak Attack Dice"];
  const worn = [{ slot: host.slot, cardinality: 1, variants: [host] }];
  const solve = async () => {
    const result = await solveLexicographic({ mlCap: 20, targets, worn }, highs);
    assert.strictEqual(result.status, "optimal");
    return targets.map(t => result.effective[t]);
  };
  assert.deepStrictEqual(await solve(), [4, 6, 0, 0, 0]);
  const control = { variant_id: "stack control", slot: "Feet", affixes:
    [["Deception", "Insight", 2], ["Sneak Attack Damage", "Insight", 8],
      ["Sneak Attack Damage", "Enhancement", 3]].map(([name, type, value]) =>
      ({ name, stat: name, type, bonus_type: type, value, unit: "flat" })),
    scaling: [], set_bonus: [], augment_slots: [] };
  worn.push({ slot: "Feet", cardinality: 1, variants: [control] });
  assert.deepStrictEqual(await solve(), [4, 11, 0, 0, 0]);
});
