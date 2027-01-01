"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("node:assert/strict");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("engraved Seeker and four-element resistance use one Insight channel per target", async () => {
  const { dataset, highs } = await solveEnv();
  const elements = ["Acid", "Cold", "Fire", "Electric"].map(e => e + " Resistance");
  for (const [id, value] of [
    ["Iron Cloak of the Wolf", 3], ["Mithral Cloak of the Wolf", 4],
    ["Adamantine Cloak of the Wolf", 5], ["Helm of the Warblade", 3],
    ["Legendary Helm of the Warblade", 5], ["Slice", 3],
    ["Horseshoe Crab Shield (level 26)", 5], ["Barnacled Buckler", 10],
    ["Jeweled Cloak (level 23)", 10], ["Jeweled Cloak (level 24)", 10], ["Jeweled Cloak (level 25)", 10],
  ]) {
    const live = dataset.items.find(i => i.variant_id === id);
    const host = id.endsWith("Helm of the Warblade") ? historicalVariant(live) : live;
    const slot = host.slot === "Weapon" ? "Main Hand" : host.slot;
    const stats = value === 10 ? elements : ["Seeker"];
    const targets = [...stats, "Sonic Resistance"];
    for (const stat of stats) {
      const hits = host.affixes.filter(a => a.name === stat);
      assert.deepEqual(hits.map(a => [a.type, Number(a.value)]), [["Insight", value]], id);
    }
    const solve = async (item, mlCap, control) => {
      const slotConstraints = { [slot]: { type: "pin", variant_id: id } };
      if (control) slotConstraints.Boots = { type: "pin", variant_id: control.variant_id };
      return solveLexicographic(buildModel(control ? [item, control] : [item],
        { mlCap, race: "Human", targets, slotConstraints }), highs);
    };
    const check = (result, expected) => {
      assert.equal(result.status, "optimal", id);
      assert(result.chosen.some(c => c.slot === slot && c.variant.variant_id === id), id);
      assert.deepEqual(targets.map(t => result.effective[t] || 0), [...stats.map(() => expected), 0], id);
    };
    check(await solve(host, host.ml), value);
    assert.equal((await solve(host, host.ml - 1)).status, "infeasible", id);
    check(await solve({ ...host, affixes: host.affixes.filter(a => !stats.includes(a.name)) }, host.ml), 0);
    // Stronger Insight replaces the item. Enhancement stacks independently.
    const control = { slot: "Boots", ml: 1, category: "item", verification: "verified",
      variant_id: "stack control", source_item: "stack control", scaling: [],
      set_bonus: [], augment_slots: [], affixes: stats.flatMap(name =>
        [["Insight", value + 1], ["Enhancement", 2]].map(([type, amount]) =>
          ({ name, eligible: true, type, value: amount, unit: "flat" }))) };
    check(await solve(host, host.ml, control), value + 3);
  }
});

test("ML27 armor keeps five Enhancement resistances and only four Insight resistances", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Acid", "Cold", "Fire", "Electric", "Sonic"].map(e => e + " Resistance");
  for (const id of ["Epic Chain of Conviction", "Epic Death's Rampart"]) {
    const host = dataset.items.find(i => i.variant_id === id);
    for (const stat of targets) {
      const expected = [["Enhancement", 30]];
      if (stat !== "Sonic Resistance") expected.push(["Insight", 10]);
      assert.deepEqual(host.affixes.filter(a => a.name === stat).map(a => [a.type, a.value]), expected, id);
    }
    const solve = (remove, mlCap = 27) => {
      const affixes = host.affixes.filter(a => !targets.includes(a.name) || a.type !== remove);
      return solveLexicographic(buildModel([{ ...host, affixes }], { mlCap, race: "Human", targets,
        slotConstraints: { Armor: { type: "pin", variant_id: id } } }), highs);
    };
    assert.equal((await solve(null, 26)).status, "infeasible", id);
    for (const [remove, four, sonic] of [[null, 40, 30], ["Insight", 30, 30], ["Enhancement", 10, 0]]) {
      const result = await solve(remove);
      assert.equal(result.status, "optimal", id);
      assert.deepEqual(targets.map(t => result.effective[t] || 0), [four, four, four, four, sonic], id);
    }
  }
});
