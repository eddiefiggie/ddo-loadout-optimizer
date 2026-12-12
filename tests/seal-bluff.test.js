"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {equippedBody} = require("../web/results");

test("Avithoul credits Bluff and describes its separate Improved Deception proc", async () => {
  const {dataset, highs} = await solveEnv();
  const ring = dataset.items.find(v => v.variant_id === "Seal of House Avithoul");
  const targets = ["Bluff", "Deception", "Improved Deception", "Sneak Attack Dice"];
  for (const n of [0, 7]) {
    const declaredCredits = n ? {"Bluff||Enhancement": {stat: "Bluff", bonus_type: "Enhancement", value: n}} : {};
    const result = await solveLexicographic(buildModel([ring], {targets, mlCap: 21, declaredCredits,
      slotConstraints: {Ring: {type: "pin", variant_id: ring.variant_id}}}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), [Math.max(5, n), 8, 0, 0]);
    const chosen = result.chosen.find(c => c.variant.variant_id === ring.variant_id);
    for (const text of [affixText(ring).join("\n"), equippedBody(chosen.variant, -1, null, new Map())]) {
      assert.ok(text.includes("briefly making it vulnerable to sneak attacks"));
      assert.ok(!text.includes("10% chance"));
    }
  }
});
