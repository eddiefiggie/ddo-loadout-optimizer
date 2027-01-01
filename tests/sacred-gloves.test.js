"use strict";
const historicalVariant = require("./_historicalVariant");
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
    ["Epic Sacred Helm", [9, 9, 0, 0, 0]],
    ["Legendary Sacred Helm", [13, 13, 0, 0, 0]],
    ["Lolth's Protection", [7, 7, 0, 0, 0]],
    ["Legendary Lolth's Protection", [16, 16, 0, 0, 0]],
    ["Epic Pillar of Light", [11, 11, 0, 0, 0]],
    ["Glory's Guard", [1, 1, 0, 0, 0]],
    ["Hallowed Gauntlets", [10, 10, 0, 0, 0]],
    ["Tattered Scrolls of the Broken One", [13, 13, 0, 0, 0]],
    ["Storna's Pendant", [3, 0, 0, 0, 0]],
    ["Legendary Storna's Pendant", [14, 0, 0, 0, 0]],
    ["Band of the Holy Way", [7, 7, 0, 0, 0]],
    ["Legendary Band of the Holy Way", [14, 14, 0, 0, 0]],
    ["Chainmail Coif", [6, 6, 3, 0, 0]],
  ]) {
    const live = dataset.items.find(i => i.variant_id === name);
    const item = ["Chainmail Coif", "Epic Chainmail Coif", "Legendary Chainmail Coif", "Epic Sacred Helm",
      "Legendary Sacred Helm", "The Dark Six-Fingered Glove", "Legendary The Dark Six-Fingered Glove",
      "Band of the Holy Way", "Legendary Band of the Holy Way"].includes(name) ? historicalVariant(live) : live;
    const marker = name.includes("Band of the Holy Way") ? (expected[0] === 7 ? "Lesser Turning" : "Greater Turning") : null;
    const solveTargets = marker ? [...targets, marker] : targets;
    const result = await solveLexicographic(buildModel([item], {
      mlCap: 36, targets: solveTargets, slotConstraints: { [item.slot]: { type: "pin", variant_id: name } },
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
    if (marker) {
      const label = `${marker}: +${expected[0] === 7 ? 2 : 4} Turn Undead attempts after resting, lost on unequip`;
      assert.strictEqual(result.effective[marker], 1);
      assert.ok(lines.includes("✓ " + label) && html.includes(label), name + " " + label);
      for (const affix of [{name: marker, type: "Bool", value: 2}, {name: marker, type: "Enhancement", value: 1}])
        assert.ok(!affixText({...item, affixes: [affix]}).join(" ").includes("lost on unequip"));
    }
    const changed = { ...item, affixes: [{ name: "Turn Undead", type: "Insight", value: expected[0] }] };
    assert.ok(!affixText(changed).join(" ").includes("effective turning level"));
  }
  const pillar = dataset.items.find(i => i.variant_id === "Epic Pillar of Light");
  const unreviewed = {...pillar, source_item: "Different source item"};
  for (const label of ["Turn Undead +11", "Hallowed +11"]) {
    assert.ok(affixText(unreviewed).includes(label));
    assert.ok(equippedBody(unreviewed, -1, null, new Map()).includes(label));
  }
});
