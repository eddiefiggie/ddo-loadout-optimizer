"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { resolvePriorityAdd } = require("../web/wizard");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");
const { buildModel, pinConflict } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { farmingPlan, farmingMarkdown } = require("../web/farming");
const I = require("../web/import");
const Store = require("../web/persist");
const B = require("../web/browse");

const tier = "Maximum Charge Tier";
const fragment = "Glacial Mint Bon Bon (Cone of Cold, CL";
const rows = [
  ["Coronach (historic)", tier, /Maximum Charge Tier.*undefined/i],
  ["Enchanted Chocolates by Fabiano & Zelda", fragment, /Glacial Mint Bon Bon.*CL 10.*may deal no damage/i],
];

for (const [name, stat, warning] of rows) {
  test("#1464 unsupported occurrence is disclosed without credit on " + name, async () => {
    const { dataset, highs, vocab } = await solveEnv();
    const owned = I.parseTroveCsv("Name,Quantity\n" + name + ",1");
    const pool = I.filterItemsToOwned(dataset.items, owned.ownedNames);
    assert.deepStrictEqual(pool.map(i => i.variant_id), [name]);
    const [item] = pool;
    const query = { mlCap: item.ml, targets: [stat] };
    const auto = await solveLexicographic(buildModel(pool, query), highs);
    assert.equal(auto.effective[stat], 0);
    const pin = { ...query, slotConstraints: { [item.slot]: {type: "pin", variant_id: name} } };
    assert.equal(pinConflict(item, pin), null);
    const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
    assert.ok(Store.saveCharacter(Store.serializeCharacter(name, {priorities: [stat]}, {query: pin}), store).ok);
    const saved = Store.loadCharacter(name, store);
    const result = await solveLexicographic(buildModel(pool, saved.query), highs);
    assert.equal(result.status, "optimal");
    assert.equal(result.effective[stat], 0);
    assert.deepStrictEqual(result.breakdown[stat], []);
    assert.equal(result.chosen[0].variant.variant_id, name);
    assert.equal(item.eligible_affix_count, 3);
    assert.ok(!item.affixes.some(a => a.name === stat));
    for (const text of [affixText(item).join(" "), equippedBody(item, -1, null, new Map())]) {
      assert.match(text, warning);
    }
    const plan = farmingPlan({snapshot: {chosen: result.chosen}});
    if (stat === tier) {
      assert.ok(pinConflict(item, {...pin, mlCap: 6}));
      assert.match(B.noDropBadge(item), /no known live drop source/i);
      assert.deepStrictEqual(plan.sources, []);
      assert.deepStrictEqual(plan.unsourced.map(v => [v.item, v.noDropSource]), [[name, true]]);
      assert.ok(farmingMarkdown(plan).includes(name));
      assert.deepStrictEqual(item.essence_slots.map(s => s.menu), ["Prefix", "Suffix", "Extra"]);
      assert.deepStrictEqual(item.affixes.map(a => a.name), ["Rune Arm Imbue: Light", "Disrupt Undead", "Life Shield"]);
    } else {
      assert.ok(!resolvePriorityAdd(fragment, vocab, []).ok);
      assert.equal(plan.sources[0].name, "DDO Store");
      assert.ok(farmingMarkdown(plan).includes("https://ddowiki.com/page/DDO_Store"));
      assert.match(item.printed_effect_note, /10 charges shared/i);
      assert.ok(item.affixes.every(a => a.type === "Bool"));
    }
  });
}

test("#1464 ordinary rune arms still offer and score Maximum Charge Tier", async () => {
  const { dataset, highs, vocab } = await solveEnv();
  assert.ok(resolvePriorityAdd(tier, vocab, []).ok);
  for (const [name, value] of [["Acid Rune Arm", 3], ["Animus", 5]]) {
    const arm = dataset.items.find(i => i.variant_id === name);
    const result = await solveLexicographic(buildModel([arm], {mlCap: 35, targets: [tier]}), highs);
    assert.equal(result.effective[tier], value);
  }
});
