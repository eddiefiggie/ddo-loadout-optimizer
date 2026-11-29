"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("Charged robe spells grant presence while passive effects use typed maxima", async () => {
  const { dataset, highs } = await solveEnv();
  const cases = [
    ["Epic Ironweave Robe", 20, ["Blue"], {
      "Armor Class": 14, "Enhancement Bonus (Armor)": 6, Wizardry: 195,
      "Lightning Lore": 16, Magnetism: 111, "Greater Spark clicky": 1,
    }, "Armor Class", "Deflection", 10, 16],
    ["Regalia of the Phoenix", 18, [], {
      "Evocation Focus": 1, Combustion: 78, "Fire Lore": 13,
      "Feather Falling": 1, "Suppressed Power": 1, "Greater Inferno clicky": 1,
    }, "Fire Lore", "Equipment", 16, 16],
  ];
  for (const [name, ml, sockets, expected, stat, type, value, total] of cases) {
    const item = dataset.items.find(i => i.variant_id === name);
    assert.strictEqual(item.ml, ml);
    assert.deepStrictEqual(item.augment_slots_norm.colors, sockets);
    const query = { mlCap: ml, targets: Object.keys(expected), race: "Human",
      slotConstraints: { Armor: { type: "pin", variant_id: name } } };
    for (const overlap of [false, true]) {
      const declaredCredits = overlap ? { [stat + "||" + type]: {stat, bonus_type: type, value} } : {};
      const result = await solveLexicographic(buildModel([item], {...query, declaredCredits}), highs);
      assert.strictEqual(result.status, "optimal");
      for (const [target, score] of Object.entries(expected)) {
        assert.strictEqual(result.effective[target], overlap && target === stat ? total : score, target);
      }
    }
    const blocked = await solveLexicographic(buildModel([item], {...query, race: "Warforged"}), highs);
    assert.strictEqual(blocked.status, "infeasible");
  }
});
