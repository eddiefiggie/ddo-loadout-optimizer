"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");

test("#1365 Lion's Mane stacks with Enhancement and competes with Insight", async () => {
  const {dataset, highs} = await solveEnv();
  const hp = "False Life";
  const item = id => dataset.items.find(i => i.variant_id === id);
  const mane = item("Lion's Mane");
  const solve = async (hosts, mlCap) => {
    const slotConstraints = Object.fromEntries(hosts.map(h => [
      h.slot, {type: "pin", variant_id: h.variant_id},
    ]));
    const result = await solveLexicographic(buildModel(hosts, {
      targets: [hp], race: "Human", mlCap, slotConstraints,
    }), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id).sort(), hosts.map(h => h.variant_id).sort());
    return result.effective[hp];
  };
  const cap = historicalVariant(item("Mushroom Cap"));
  const removed = {...mane, affixes: mane.affixes.slice(1)};
  const totals = [
    await solve([mane], 14),
    await solve([mane, cap], 14),
    await solve([removed, cap], 14),
    await solve([mane, item("Bronze Dragonscale Belt")], 15),
    await solve([mane, item("Belt of Blind Devotion")], 21),
    await solve([item("Epic Lion's Mane"), cap], 28),
  ];
  assert.deepStrictEqual(totals, [10, 20, 10, 14, 48, 30]);
  for (const [host, amount] of [[mane, 10], [item("Epic Lion's Mane"), 20]]) {
    const a = host.affixes[0];
    assert.deepStrictEqual([a.name, a.type, a.value, a.eligible], [hp, "Insight", amount, true]);
    assert.strictEqual(host.affixes.filter(f => f.name === hp).length, 1);
  }
});
