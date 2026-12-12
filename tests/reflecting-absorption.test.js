"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {migratePriorities} = require("../web/dataset");

test("#1323 ML10 Shield of Reflecting passively absorbs most petrification spells", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const passive = "Absorb Petrification";
  const clicky = passive + " clicky";
  const targets = [clicky, passive, "Petrification Immunity", "Stone Prison Guard"];
  assert.ok(vocab.presence.has(passive));
  assert.deepStrictEqual(migratePriorities([clicky, passive], vocab).priorities, [clicky, passive]);
  for (const id of ["Shield of Reflecting", "Legendary Shield of Reflecting"]) {
    const host = dataset.items.find(v => v.variant_id === id);
    const result = await solveLexicographic(buildModel([host], {mlCap: host.ml, race: "Human",
      targets, slotConstraints: {"Off Hand": {type: "pin", variant_id: id}}}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.ok(result.chosen.some(x => x.slot === "Off Hand" && x.variant.variant_id === id));
    if (id === "Shield of Reflecting") {
      assert.deepStrictEqual(targets.map(t => result.effective[t]), [0, 1, 0, 1]);
      assert.ok(affixText(host).some(t => t.includes("Absorb Petrification") && t.includes("passive, 5 charges, recharges 5 per day")));
      assert.ok(host.effect_note.includes("most petrification spells targeting the wielder"));
    } else {
      assert.deepStrictEqual(targets.slice(0, 3).map(t => result.effective[t]), [1, 0, 0]);
    }
  }
});
