"use strict";
const {test} = require("./_harness");
const {filterEligiblePool} = require("../web/model");
const assert = require("assert");
const {solveEnv} = require("./parity/capture_golden");
const {solveLexicographic} = require("../web/solver");
const {ownedHasCatalogName} = require("../web/import");
const {serializeCharacter, saveCharacter, loadCharacter} = require("../web/persist");
const {toPortableJSON, toMarkdown, mdEsc} = require("../web/exporters");
const {equippedEntries} = require("../web/farming");

test("Gianthold acquisition identity and Paladin qualification survive solve and export", async () => {
  const {dataset, highs} = await solveEnv();
  const get = id => dataset.items.find(v => v.variant_id === id);
  const solve = (variants, targets) => solveLexicographic({
    worn: [{slot: variants[0].slot, cardinality: 1, variants}], targets, mlCap: 36
  }, highs);
  for (const [id, qualifier] of [["Divinity, the Morninglord's Goal", "Paladin"],
                                ["Sanctity, the Morninglord's Keep", "20 Paladin levels"]]) {
    const weapon = get(id);
    const r = await solve([weapon], ["Holy", "Coruscating", "Metalline"]);
    assert(r.breakdown.Holy.length);
    for (const target of ["Coruscating", "Metalline"]) assert(!(r.breakdown[target] || []).length);
    assert(weapon.effect_note.includes("Coruscating 6 requires " + qualifier + "."));
    assert(weapon.effect_note.includes("Metalline requires 20 Paladin levels."));
  }
  for (const [base, stat, amount, route] of [
    ["Arkat's Cord (level 12)", "False Life", 20, "Chain end reward"],
    ["Jeweled Cloak (level 12)", "Magnetism", 66, "End chest"],
    ["Jeweled Cloak (level 23)", "Magnetism", 108, "End chest"]
  ]) {
    const unknown = get(base);
    const copies = ["End chest", "Chain end reward"].map(r => get(base + " [" + r + "]"));
    assert.deepStrictEqual(filterEligiblePool(copies, {blocklist:[base]}).elig, []);
    assert.deepStrictEqual(filterEligiblePool(copies, {blocklist:[copies[0].variant_id]}).elig, [copies[1]]);
    const owned = new Set([base.replace(/ \(level \d+\)$/, "")]);
    assert(ownedHasCatalogName(owned, unknown.source_item));
    for (const v of copies) assert(!ownedHasCatalogName(owned, v.source_item));
    const common = await solve([unknown], [stat]);
    assert(!(common.breakdown[stat] || []).length);
    const sharedSlots = unknown.ml === 23 ? ["Yellow"] : [];
    assert.deepStrictEqual(unknown.augment_slots, sharedSlots);
    const r = await solve(copies, [stat]);
    assert.strictEqual(Number(r.breakdown[stat][0].value), amount);
    const selected = r.chosen[0].variant;
    assert.strictEqual(selected.acquisition_origin, route);
    if (stat === "Magnetism") {
      assert.deepStrictEqual(selected.augment_slots, sharedSlots);
      assert.deepStrictEqual(copies[1].augment_slots, [...sharedSlots, "Colorless"]);
      assert(!copies[1].affixes.some(a => a.name === stat));
    }
    const rec = serializeCharacter("Origin", {}, {result:r}, "test");
    const values = new Map();
    const storage = {getItem: key => values.get(key), setItem: (key, value) => values.set(key, value)};
    saveCharacter(rec, storage);
    const reopened = loadCharacter("Origin", storage);
    assert(toMarkdown(reopened).includes(mdEsc(selected.variant_id)));
    const portable = JSON.parse(JSON.stringify(toPortableJSON(reopened)));
    assert.strictEqual(portable.core.snapshot.chosen[0].variant.variant_id, selected.variant_id);
    assert.strictEqual(equippedEntries(portable.core.snapshot)[0].source, selected.acquisition_source);
  }
});
