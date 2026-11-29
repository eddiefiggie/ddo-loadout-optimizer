"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("printed Tendon Slice duration and Insight tactical DCs take their respective maxima", async () => {
  const { dataset, highs } = await solveEnv();
  const heroic = "Belt of Whirling Blades";
  const legendary = "Legendary Belt of Whirling Blades";
  const admiral = "The Brass Admiral";
  for (const [names, duration, dc] of [[[heroic], 6, 3], [[legendary], 11, 6],
    [[admiral], 11, 6], [[legendary, admiral], 11, 6]]) {
    const pool = dataset.items.filter(i => names.includes(i.variant_id));
    assert.strictEqual(pool.length, names.length);
    const targets = ["Tendon Slice", "Stunning", "Vertigo", "Shatter"];
    const slotConstraints = Object.fromEntries(pool.map(i => [i.slot, { type: "pin", variant_id: i.variant_id }]));
    const result = await solveLexicographic(buildModel(pool, { mlCap: 36, targets, slotConstraints }), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), [duration, dc, dc, dc]);
  }
});
