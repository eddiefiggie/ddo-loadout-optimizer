"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { resolvePriorityAdd } = require("../web/wizard");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("Reviewed fixed Power suffixes grant their SP amounts and share Enhancement stacking", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const robe = historicalVariant(dataset.items.find(item => item.variant_id === "Necromantic Robe"));
  const goggles = dataset.items.find(item => item.variant_id === "Arcane Goggles");
  async function power(items) {
    const slotConstraints = Object.fromEntries(items.map(x => [x.slot, {type: "pin", variant_id: x.variant_id}]));
    const result = await solveLexicographic(buildModel(items, {
      mlCap: 35, targets: ["Power"], slotConstraints,
    }), highs);
    assert.strictEqual(result.status, "optimal");
    return result.effective.Power;
  }
  assert.ok(resolvePriorityAdd("Power", vocab, []).ok);
  const expected = [
    [10, ["Arcane Goggles", "Archivist's Goggles", "Devoted Goggles", "Discarded Ring"]],
    [20, ["Flicker", "Necromantic Robe", "Tattered Gloves", "Witchdoctor's Mantle"]],
    [30, ["Vibrant Purple Ioun Stone"]], [100, ["Crystallized Widow's Eye"]],
    ..."I II III IV V VI VII VIII IX X".split(" ").map((rank, i) =>
      [(i + 1) * 10, ["Pearl of Power " + rank]]),
  ];
  for (const [amount, names] of expected) {
    for (const name of names) {
      const item = name === robe.variant_id ? robe : dataset.items.find(x => x.variant_id === name);
      assert.strictEqual(await power([item]), amount, name);
      assert.ok(affixText(item).includes("Power +" + amount), name);
      assert.ok(equippedBody(item, -1, null, new Map()).includes(">Power +" + amount + "<"), name);
    }
  }
  assert.strictEqual(await power([robe]), 20);
  assert.strictEqual(await power([goggles]), 10);
  assert.strictEqual(await power([robe, goggles]), 20);
  assert.ok(affixText(robe).includes("Power +20"));
  assert.ok(equippedBody(robe, -1, null, new Map()).includes(">Power +20<"));
});
