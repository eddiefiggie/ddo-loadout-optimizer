"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");

test("Rahl's fixed Deception grants Bluff without changing the proc or its five-way roll", async () => {
  const {dataset, highs} = await solveEnv();
  const hosts = dataset.items.filter(item => item.source_item === "Rahl's Might");
  assert.strictEqual(hosts.length, 1);
  const [staff] = hosts;
  const options = ["Axiomatic", "Bleed", "Force", "Impact", "Shock"];
  assert.deepStrictEqual(staff.roll_groups.map(group => group.options.map(o => o.stat)), [options]);
  const targets = ["Bluff", "Deception", "Improved Destruction", "Accuracy", "Deadly",
    "Sneak Attack Damage", "Sneak Attack Dice", ...options];
  for (const [enhancement, insight, expected] of [[0, 0, 3], [7, 0, 7], [7, 5, 12]]) {
    const declaredCredits = {};
    for (const [type, value] of [["Enhancement", enhancement], ["Insight", insight]]) {
      if (value) declaredCredits["Bluff||" + type] = {stat: "Bluff", bonus_type: type, value};
    }
    const result = await solveLexicographic(buildModel([staff], {mlCap: 18, targets, declaredCredits,
      slotConstraints: {"Main Hand": {type: "pin", variant_id: staff.variant_id}}}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.ok(result.chosen.some(slot => slot.variant.variant_id === staff.variant_id));
    assert.deepStrictEqual(targets.map(k => result.effective[k]), [expected, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0]);
  }
});
