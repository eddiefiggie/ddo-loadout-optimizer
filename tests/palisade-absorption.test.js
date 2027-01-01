"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");

test("#1322 Palisade absorbs curses passively in its off-hand slot", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const passive = "Curse Absorption";
  const clicky = passive + " clicky";
  const targets = [clicky, passive, "Conditioning", "Feat: Mobility"];
  assert.ok(vocab.presence.has(passive));
  const cases = [
    ["Palisade, the Ward of Karliath", "Off Hand", [0, 1, 15, 1]],
    ["Demogorgon's Reign", "Trinket", [0, 1, 0, 0]], // #1432 neutral presence, activation unspecified
    ["Reflection of the Artblade", "Main Hand", [1, 0, 0, 0]]
  ];
  for (const [name, slot, expected] of cases) {
    const live = dataset.items.find(i => i.variant_id === name);
    const host = name === "Reflection of the Artblade" ? historicalVariant(live) : live;
    const result = await solveLexicographic(buildModel([host], {mlCap: host.ml, race: "Human",
      targets, slotConstraints: {[slot]: {type: "pin", variant_id: name}}}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.ok(result.chosen.some(x => x.slot === slot && x.variant.variant_id === name));
    assert.deepStrictEqual(targets.map(k => result.effective[k]), expected);
    if (slot === "Off Hand") {
      assert.strictEqual(host.slot, slot);
      assert.ok(!host.alt_slots?.length);
      assert.ok(affixText(host).some(t => t.includes("passive, 10 charges, recharges 10 per day")));
      assert.ok(host.effect_note.includes("curses targeting the wearer"));
    }
  }
});
