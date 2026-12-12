"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { resolvePriorityAdd } = require("../web/wizard");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("#1299 Epic Locus of Vol discloses nonfunctional Manslayer and grants no target credit", async () => {
  const { dataset, vocab, highs } = await solveEnv();
  const locus = dataset.items.find(item => item.variant_id === "Epic Locus of Vol");
  const control = dataset.items.find(item => item.variant_id === "Dagger of the Liturgist");
  const query = { mlCap: 35, targets: ["Manslayer"] };
  const result = await solveLexicographic(buildModel([locus], {
    ...query, slotConstraints: { Necklace: { type: "pin", variant_id: locus.variant_id } },
  }), highs);
  assert.strictEqual(result.status, "optimal");
  assert.strictEqual(result.effective.Manslayer, 0);
  assert.deepStrictEqual(result.breakdown.Manslayer, []);
  const note = "Manslayer — No effect on this necklace.";
  assert.ok(affixText(locus).includes(note));
  assert.ok(equippedBody(locus, -1, null, new Map()).includes(note));
  assert.ok(resolvePriorityAdd("Manslayer", vocab, []).ok);
  const weapon = await solveLexicographic(buildModel([control], query), highs);
  assert.strictEqual(weapon.effective.Manslayer, 1);
});
