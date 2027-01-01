"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("node:assert/strict");
const { atest, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel, pinConflict } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { migratePriorities } = require("../web/dataset");
const { affixText } = require("../web/browse");

const stat = "Negative Energy Absorption";
const cases = [
  ["Belt of Thoughtful Rememberance", 13, "Human", 20],
  ["Carved Bone Shield", 12, "Human", 20],
  ["First Light (level 10)", 10, "Human", 20, 21],
  ["First Light (level 5)", 5, "Human", 16, 14],
  ["First Light (level 15)", 15, "Human", 24, 29],
  ["First Light (level 20)", 20, "Human", 27, 36],
  ["First Light (level 25)", 25, "Human", 31, 44],
  ["First Light (level 30)", 30, "Human", 35, 51],
  ["Fleshshaper's Brigandine", 14, "Human", 20],
  ["Fleshshaper's Docent", 14, "Warforged", 20],
  ["Ir'Kesslan's Most Prescient Lens", 29, "Human", 37],
];

(async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const get = id => dataset.items.find(v => v.variant_id === id);
  for (const [id, ml, race, amount, resistance = 0] of cases) {
    await atest((resistance && ml !== 10 ? "#1474" : "#1375") + " percent unit and unchanged numeric priority on " + id, async () => {
      const host = historicalVariant(get(id));
      const slot = host.slot === "Weapon" ? "Main Hand" : host.slot;
      const query = {mlCap: ml, race, targets: [stat, "Negative Resistance"],
        slotConstraints: {[slot]: {type: "pin", variant_id: id}}};
      assert.deepEqual(host.affixes.filter(a => a.name === stat).map(a => [a.type, a.value, a.unit, a.eligible]),
        [["Enhancement", amount, "pct", true]]);
      assert.ok(affixText(host).includes(stat + " +" + amount + "%"));
      assert.equal(pinConflict(host, query), null);
      assert.ok(pinConflict(host, {...query, mlCap: ml - 1}));
      if (slot === "Armor") assert.ok(pinConflict(host, {...query, race: race === "Human" ? "Warforged" : "Human"}));
      for (const remove of [false, true]) {
        const item = remove ? {...host, affixes: host.affixes.filter(a => a.name !== stat)} : host;
        const result = await solveLexicographic(buildModel([item], query), highs);
        assert.equal(result.status, "optimal");
        assert.equal(result.chosen[0].variant.variant_id, id);
        assert.equal(result.effective[stat], remove ? 0 : amount);
        assert.equal(result.effective["Negative Resistance"], resistance);
        if (!remove) assert.equal(result.breakdown[stat].length, 1);
      }
    });
  }
  await atest("#1375 saved priority, unreviewed ranks and charge markers stay distinct", async () => {
    assert.deepEqual(migratePriorities([stat], vocab), {priorities: [stat], retired: [], substitutions: []});
    assert.equal(get("Mummy Wrappings").affixes.find(a => a.name === stat).unit, "flat");
    for (const id of ["Death's Locket (level 23)", "Black Pearl Ring"]) {
      const affixes = get(id).affixes;
      assert.ok(!affixes.some(a => a.name === stat));
      assert.ok(affixes.some(a => a.name === stat + " clicky" && a.type === "Bool"));
    }
  });
})().catch(err => fail("#1375 native absorption checks", err));
