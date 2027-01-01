"use strict";
const historicalVariant = require("./_historicalVariant");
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

const name = "Legendary Conduit of the Soul";
const stat = "Divine Augmentation";

test("#1462 saved and owned Conduit pins retain the other grants and socket without rank credit", async () => {
  const { dataset, highs } = await solveEnv();
  const owned = I.parseTroveCsv("Name,Quantity\n" + name + ",1");
  const pool = I.filterItemsToOwned(dataset.items, owned.ownedNames);
  assert.deepStrictEqual(pool.map(i => i.variant_id), [name]);
  const [neck] = pool;
  const query = { mlCap: 29, targets: [stat] };
  const auto = await solveLexicographic(buildModel(pool, query), highs);
  assert.equal(auto.effective[stat], 0);
  const pin = { ...query, targets: [stat, "Wizardry", "Healing Lore", "Devotion"],
    slotConstraints: { Necklace: { type: "pin", variant_id: name } } };
  assert.ok(pinConflict(neck, { ...pin, mlCap: 28 }));
  assert.equal(pinConflict(neck, pin), null);
  const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
  assert.ok(Store.saveCharacter(Store.serializeCharacter(name, {priorities: [stat]}, {query: pin}), store).ok);
  const saved = Store.loadCharacter(name, store);
  const result = await solveLexicographic(buildModel(pool, saved.query), highs);
  assert.equal(result.status, "optimal");
  assert.deepStrictEqual(result.effective, {[stat]: 0, Wizardry: 269, "Healing Lore": 21, Devotion: 35});
  assert.deepStrictEqual(result.breakdown[stat], []);
  assert.equal(result.chosen[0].variant.variant_id, name);
  assert.deepStrictEqual(neck.augment_slots_norm.colors, ["Yellow"]);
  assert.equal(neck.eligible_affix_count, 3);
  const gem = dataset.items.find(i => i.variant_id === "Topaz of Acid Resistance 10");
  const filled = await solveLexicographic(buildModel([...pool, gem],
    { ...saved.query, pinnedAugments: [gem.variant_id] }), highs);
  assert.equal(filled.status, "optimal");
  assert.deepStrictEqual(filled.augmentsPlaced.map(a => a.variant_id), [gem.variant_id]);
  assert.equal(filled.effective[stat], 0);
  const plan = farmingPlan({snapshot: {chosen: result.chosen}});
  assert.equal(plan.sources[0].name, "House of Pain");
  assert.ok(farmingMarkdown(plan).includes("https://ddowiki.com/page/House_of_Pain"));
});

test("#1462 shared rank stays selectable and only the Conduit warns", async () => {
  const { dataset, vocab, highs } = await solveEnv();
  assert.ok(resolvePriorityAdd(stat, vocab, []).ok);
  const neck = dataset.items.find(i => i.variant_id === name);
  for (const id of ["Gilded Gloves of Sanctity", "Breath of Vitality"]) {
    const item = historicalVariant(dataset.items.find(i => i.variant_id === id));
    const result = await solveLexicographic(buildModel([item],
      {mlCap: 35, includeArtifact: true, targets: [stat]}), highs);
    assert.equal(result.effective[stat], 9);
    assert.ok(!item.printed_effect_note);
  }
  for (const text of [affixText(neck).join(" "), equippedBody(neck, -1, null, new Map())]) {
    assert.match(text, /Divine Augmentation IX.*Wiki reports.*reduction.*not scored/i);
  }
});
