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

test("Slaver's crafted proc chance and worn duration score independently; percent recipes retain their keys", async () => {
  const { dataset, highs } = await solveEnv();
  const { craftOptionIndex } = require("../web/wizard");
  const { stripResult, migrateResult } = require("../web/persist");
  const { farmingPlan } = require("../web/farming");
  const { toPortableJSON } = require("../web/exporters");
  const index = craftOptionIndex(dataset);
  for (const [tier, hostName, chance, lore, fort] of [
    ["heroic", "Chains", 4, 10, 87], ["legendary", "Legendary Chains", 10, 21, 177],
  ]) {
    const hosts = [hostName, "Belt of Whirling Blades", "Seal of House Dun'Robar"].map(name => dataset.items.find(i => i.variant_id === name));
    const targets = ["Tendon Slice", "Tendon Slice Proc Chance", "Acid Lore", "Fortification", "Tendon Slice (on hit)"];
    const slotConstraints = Object.fromEntries(hosts.map(i => [i.slot, { type: "pin", variant_id: i.variant_id }]));
    async function solve(blocklist) {
      const model = buildModel(hosts, { mlCap: 34, targets, slotConstraints, blocklist, craftingRung: "everything" },
        [], [], [], [], {}, [], {}, null, {}, [], dataset.slavers);
      return solveLexicographic(model, highs);
    }
    const result = await solve([]);
    assert.equal(result.status, "optimal");
    assert.deepStrictEqual(targets.map(k => result.effective[k]), [6, chance, lore, fort, 1]);
    const key = "craft:slavers:Extra|" + tier + ":Tendon Slice +" + chance + " (Enhancement)";
    assert.equal(index.find(row => row.id === key).name, "Tendon Slice Proc Chance +" + chance + "%");
    assert.equal((await solve([key])).effective["Tendon Slice Proc Chance"], 0);
    const snapshot = migrateResult(JSON.parse(JSON.stringify(stripResult(result))));
    const rec = { name: "Slaver", inputs: {}, snapshot };
    for (const label of ["Tendon Slice Proc Chance +" + chance + "%", "Acid Lore +" + lore + "%"]) {
      assert(JSON.stringify(farmingPlan(rec)).includes(label));
      assert(JSON.stringify(toPortableJSON(rec).resolved.loadout).includes(label));
    }
  }
});
