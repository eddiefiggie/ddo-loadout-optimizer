"use strict";
const assert = require("node:assert/strict");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("52 fixed longsword enchantments score proficiency; the required weapon type alone scores zero", async () => {
  const { dataset, highs } = await solveEnv();
  const names = ["Entropic Edge", "Wild Blade"];
  for (const prefix of ["Blessed", "Booming", "Burning", "Caustic", "Deathly", "Freezing", "Gleaming", "Kinetic", "Mending", "Shocking"]) {
    for (const age of ["Fallen", "Golden", "Undying"]) {
      const name = prefix + " Longsword of the " + age + " Age";
      names.push(name);
      if (age !== "Undying") names.push("Legendary " + name);
    }
  }
  assert.equal(new Set(names).size, 52);
  const control = "Alchemical Longsword";
  const stat = "Proficiency: Longsword";
  for (const name of [...names, control]) {
    const item = dataset.items.find(row => row.variant_id === name);
    assert.equal(item.type, "Long Swords");
    const model = buildModel([item], {
      mlCap: 36, targets: [stat],
      slotConstraints: { "Main Hand": { type: "pin", variant_id: name } },
    });
    const result = await solveLexicographic(model, highs);
    assert.equal(result.status, "optimal", name);
    assert.equal(result.chosen[0].variant.variant_id, name);
    assert.equal(result.effective[stat], Number(name !== control), name);
  }
});
