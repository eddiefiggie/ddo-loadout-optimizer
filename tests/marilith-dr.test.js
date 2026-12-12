"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { resolvePriorityAdd } = require("../web/wizard");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");
const { solveLexicographic } = require("../web/solver");

test("Marilith Chain exposes its full DR bypass in priorities, Browse and Results", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const targets = ["DR 5/Good or Lawful", "DR 5/Good", "DR 5/Lawful", "DR"];
  for (const [name, expected] of [["Marilith Chain", [1, 0, 0, 0]], ["Infested Chainmail", [0, 1, 0, 0]]]) {
    const host = dataset.items.find(item => item.variant_id === name);
    const result = await solveLexicographic({mlCap: 12, targets,
      worn: [{slot: host.slot, cardinality: 1, variants: [host]}]}, highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), expected);
    const label = targets[expected.indexOf(1)];
    assert.ok(resolvePriorityAdd(label, vocab, []).ok);
    assert.ok(affixText(host).includes("✓ " + label));
    assert.ok(equippedBody(host, -1, null, new Map()).includes(">" + label + "<"));
  }
});
