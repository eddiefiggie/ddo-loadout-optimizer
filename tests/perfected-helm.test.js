"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {equippedBody} = require("../web/results");

test("Red dragon helms keep their conditional fire caster levels in Browse and Results", async () => {
  const {dataset, highs} = await solveEnv();
  const target = "Improved Fire Augmentation";
  for (const [id, strength] of [["Perfected Helm of the Red Dragon", 14],
    ["Legendary Helm of the Red Dragon", 14], ["Epic Helm of the Red Dragon", 9]]) {
    const host = historicalVariant(dataset.items.find(x => x.variant_id === id));
    const result = await solveLexicographic(buildModel([host], {mlCap: 30, includeArtifact: true,
      targets: [target, "Strength"], slotConstraints: {Helmet: {type: "pin", variant_id: id}}}), highs);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.effective[target], 0);
    assert.deepStrictEqual(result.breakdown[target], []);
    assert.strictEqual(result.effective.Strength, strength);
    const picked = result.chosen.find(c => c.variant.variant_id === id);
    const note = "Improved Fire Augmentation IX: +3 caster levels when casting spells of level 9 or lower that produce fire effects.";
    for (const text of [affixText(host).join("\n"), equippedBody(picked.variant, -1, null, new Map())]) {
      assert.ok(text.includes(note));
      assert.ok(!text.includes(target + " +9"));
    }
  }
});
