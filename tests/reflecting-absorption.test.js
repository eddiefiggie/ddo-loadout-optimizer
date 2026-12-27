"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {migratePriorities} = require("../web/dataset");
const Store = require("../web/persist");
const X = require("../web/exporters");

test("#1323 both Shields of Reflecting passively absorb most petrification spells", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const passive = "Absorb Petrification";
  const clicky = passive + " clicky";
  assert.ok(vocab.presence.has(passive) && vocab.known.has(clicky));
  assert.deepStrictEqual(migratePriorities([clicky, passive], vocab).priorities, [clicky, passive]);
  for (const [id, ml, guard, legacy] of [
    ["Shield of Reflecting", 10, "Stone Prison Guard", 0],
    ["Legendary Shield of Reflecting", 31, "Legendary Stone Guard", 1],
  ]) {
    const host = dataset.items.find(v => v.variant_id === id);
    assert.strictEqual(host.ml, ml);
    assert.strictEqual(host.slot, "Off Hand");
    const query = targets => ({mlCap: ml, race: "Human", targets,
      slotConstraints: {"Off Hand": {type: "pin", variant_id: id}}});
    async function solve(q) {
      const result = await solveLexicographic(buildModel([host], q), highs);
      assert.strictEqual(result.status, "optimal");
      assert.ok(result.chosen.some(x => x.slot === "Off Hand" && x.variant.variant_id === id));
      return result;
    }
    const targets = [clicky, passive, "Petrification Immunity", guard, "Spell Absorption"];
    const result = await solve(query(targets));
    assert.deepStrictEqual(targets.map(t => result.effective[t]), [0, 1, 0, 1, 0]);
    assert.strictEqual((await solve(query([passive]))).effective[passive], 1);
    const old = Store.serializeCharacter(id, {priorities: [clicky]}, {query: query([clicky])});
    const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
    assert.ok(Store.saveCharacter(old, store).ok);
    const loaded = Store.loadCharacter(id, store);
    assert.deepStrictEqual(loaded.inputs.priorities, [clicky]);
    assert.strictEqual((await solve(loaded.query)).effective[clicky], legacy);
    const low = await solveLexicographic(buildModel([host], {...query([passive]), mlCap: ml - 1}), highs);
    assert.strictEqual(low.status, "infeasible");
    if (legacy) {
      assert.deepStrictEqual(host.augment_slots, ["Purple", "Blue"]);
      assert.deepStrictEqual(host.affixes.map(a => [a.name, a.type, a.value]), [
        ["Armor Class", "Shield", 22], ["Enhancement Bonus (Armor)", "Enhancement", 15],
        ["Armor Class", "Insight", 6], ["Physical Sheltering", "Insight", 17],
        [passive, "Bool", 1], [guard, "Bool", 1],
        ["Fortitude Save", "Insight", 6], ["Reflex Save", "Insight", 6], ["Will Save", "Insight", 6],
      ]);
    }
    const label = passive + " (passive, 5 charges, recharges 5 per day)";
    assert.ok(affixText(host).some(t => t.includes(label)));
    assert.ok(host.effect_note.includes("most petrification spells targeting the wielder"));
    const rec = Store.serializeCharacter(id, {priorities: targets}, {query: query(targets), result});
    // Only the legendary record carries the newer explicit activation field.
    if (legacy) for (const format of [X.toMarkdown, X.toCsv, X.toPrintHtml, X.toGearset, X.toBBCode]) {
      const text = format(rec);
      const printed = format === X.toMarkdown ? text.replace(/\\([()])/g, "$1") : text;
      assert.ok(printed.includes(label), format.name);
    }
    const row = X.toPortableJSON(rec).resolved.loadout.find(i => i.slot === host.slot);
    const matches = row.affixes.filter(a => [passive, clicky].includes(a.name));
    assert.deepStrictEqual(matches.map(a => [a.name, a.charges, a.recharge_per_day]), [[passive, 5, 5]]);
  }
});
