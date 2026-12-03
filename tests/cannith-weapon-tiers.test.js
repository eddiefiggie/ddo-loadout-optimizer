"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const entries = require("../data/seed/compendium/cannith_challenge_tiers.json").items;

test("all Cannith weapons score their verified tier in the weapon channel", async () => {
  const {dataset, highs} = await solveEnv();
  const weapons = Object.entries(entries).filter(([, e]) => e.slot === "Weapon");
  assert.strictEqual(weapons.length, 80);
  for (const [id, entry] of weapons) {
    const host = dataset.items.find(i => i.variant_id === id);
    const targets = ["Enhancement Bonus (Weapon)", "Enhancement Bonus (Armor)", "Enhancement Bonus"];
    const resistance = entry.final.find(a => a.name.endsWith(" Resistance"));
    if (resistance) targets.push(resistance.name);
    const result = await solveLexicographic(buildModel([host], {mlCap: host.ml, targets,
      slotConstraints: {"Main Hand": {type: "pin", variant_id: id}}}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id), [id]);
    const expected = {[targets[0]]: {4:1, 8:3, 12:4, 16:5, 20:6}[host.ml],
      [targets[1]]: 0, [targets[2]]: 0};
    if (resistance) expected[resistance.name] = id === "Epic Elemental Longbow of Earth" ? 36 :
      {4:11, 8:22, 12:29, 16:35, 20:41}[host.ml];
    assert.deepStrictEqual(result.effective, expected, id);
    assert.deepStrictEqual(host.augment_slots_norm.colors, host.ml === 4 ? [] :
      host.ml === 20 ? ["Colorless", "Purple"] : ["Purple"]);
  }
});

test("fully upgraded Cold Resistance takes the strongest equipped Enhancement bonus", async () => {
  const {dataset, highs} = await solveEnv();
  const axe = dataset.items.find(i => i.variant_id === "Elemental Greataxe of Fire (level 8)");
  for (const [id, expected] of [["The Flame and the Frost", 22], ["Band of Seasons' Warding", 26]]) {
    const ring = dataset.items.find(i => i.variant_id === id);
    const r = await solveLexicographic(buildModel([axe, ring], {targets: ["Cold Resistance"], mlCap: 36,
      slotConstraints: {"Main Hand": {type: "pin", variant_id: axe.variant_id},
                        Ring: {type: "pin", variant_id: id}}}), highs);
    assert.deepStrictEqual(r.chosen.map(c => c.variant.variant_id).sort(), [axe.variant_id, id].sort());
    assert.strictEqual(r.status, "optimal");
    assert.strictEqual(r.effective["Cold Resistance"], expected);
  }
});
