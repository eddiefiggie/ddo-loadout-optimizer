"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");

test("#911 recertified effects keep one contribution, neighbors and minimum levels", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  for (const [id, slot, ml, stat, type, neighbor, value] of [
    ["Flame Blade (level 10)", "Main Hand", 10, "Incineration", "Bool", "Flaming Blast", 1],
    ["Protector's Gloves", "Gloves", 1, "DR", "-", "Intimidate", 3],
  ]) {
    const host = dataset.items.find(i => i.variant_id === id);
    assert(vocab.known.has(stat));
    const effects = host.affixes.filter(a => a.name === stat);
    assert.deepStrictEqual(effects.map(a => [a.type, Number(a.value), a.eligible]), [[type, 1, true]]);
    const query = {mlCap: ml, race: "Human", targets: [stat, neighbor],
      slotConstraints: {[slot]: {type: "pin", variant_id: id}}};
    const solve = (item, q) => solveLexicographic(buildModel([item], q), highs);
    const masked = {...host, affixes: host.affixes.filter(a => a.name !== stat)};
    for (const item of [host, masked]) {
      const result = await solve(item, query);
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.chosen[0].variant.variant_id, id);
      assert.strictEqual(result.effective[stat], item === host ? 1 : 0);
      assert.strictEqual(result.effective[neighbor], value);
    }
    assert.strictEqual((await solve(host, {...query, mlCap: ml - 1})).status, "infeasible");
  }
});
