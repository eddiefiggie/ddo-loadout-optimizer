"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { migratePriorities } = require("../web/dataset");

test("#1267 Scoped turning descriptions preserve the saved target and scored contribution", async () => {
  const { dataset, highs, vocab } = await solveEnv();
  const targets = ["Turn Undead", "Hallowed", "Turning", "Turn Undead Charge", "Sacred"];
  assert.deepStrictEqual(migratePriorities(targets, vocab).priorities, targets);
  for (const [name, expected] of [
    ["The Dark Six-Fingered Glove", [9, 0, 0, 0, 0]],
    ["Legendary The Dark Six-Fingered Glove", [14, 0, 0, 0, 0]],
    ["Alaric's Grim Gauntlets", [14, 14, 0, 0, 0]],
    ["Epic Chainmail Coif", [9, 9, 3, 0, 0]],
    ["Legendary Chainmail Coif", [13, 13, 3, 0, 0]],
    ["Chainmail Coif", [6, 6, 3, 0, 0]],
  ]) {
    const item = dataset.items.find(i => i.variant_id === name);
    const result = await solveLexicographic(buildModel([item], {
      mlCap: 36, targets, slotConstraints: { [item.slot]: { type: "pin", variant_id: name } },
    }), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), expected);
    const [part] = result.breakdown["Turn Undead"];
    assert.deepStrictEqual([part.source, part.bonus_type, part.value], [name, "Enhancement", expected[0]]);
    const lines = affixText(item), html = equippedBody(result.chosen[0].variant, -1, null, new Map());
    const labels = [`Sacred: +${expected[0]} Enhancement to effective turning level for Turn Undead users`];
    if (expected[1]) labels.push(`Hallowed: +${expected[1]} Enhancement to maximum Hit Dice of undead turned for Turn Undead users`);
    if (expected[2]) labels.push("Turning: +3 Turn Undead attempts after resting");
    for (const label of labels) assert.ok(lines.includes(label) && html.includes(label), name + " " + label);
    const changed = { ...item, affixes: [{ name: "Turn Undead", type: "Insight", value: expected[0] }] };
    assert.ok(!affixText(changed).join(" ").includes("effective turning level"));
  }
  const unreviewed = dataset.items.find(i => i.variant_id === "Band of the Holy Way");
  for (const label of ["Turn Undead +7", "Hallowed +7"]) {
    assert.ok(affixText(unreviewed).includes(label));
    assert.ok(equippedBody(unreviewed, -1, null, new Map()).includes(label));
  }
});
