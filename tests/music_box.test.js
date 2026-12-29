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

const name = "Broken Music Box";
const marker = "Cacophonic Guard, when all augments slots are filled.";

test("#1460 saved and owned Music Box pins keep three sockets without guard credit", async () => {
  const { dataset, highs } = await solveEnv();
  const owned = I.parseTroveCsv("Name,Quantity\nBroken Music Box,1");
  const pool = I.filterItemsToOwned(dataset.items, owned.ownedNames);
  assert.deepStrictEqual(pool.map(i => i.variant_id), [name]);
  const [box] = pool;
  const query = { mlCap: 24, targets: [marker] };
  const auto = await solveLexicographic(buildModel(pool, query), highs);
  assert.equal(auto.effective[marker], 0);
  const pin = { ...query, slotConstraints: { Trinket: { type: "pin", variant_id: name } } };
  assert.ok(pinConflict(box, { ...pin, mlCap: 23 }));
  assert.equal(pinConflict(box, pin), null);
  const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
  assert.ok(Store.saveCharacter(Store.serializeCharacter(name, {priorities: [marker]}, {query: pin}), store).ok);
  const saved = Store.loadCharacter(name, store);
  const result = await solveLexicographic(buildModel(pool, saved.query), highs);
  assert.equal(result.status, "optimal");
  assert.equal(result.effective[marker], 0);
  assert.deepStrictEqual(result.breakdown[marker], []);
  assert.equal(result.chosen[0].variant.variant_id, name);
  assert.deepStrictEqual(box.augment_slots_norm.colors, ["Yellow", "Blue", "Colorless"]);
  assert.equal(box.eligible_affix_count, 0);
  assert.equal(box.verification, "verified");
  const pins = ["Sapphire of Protection +1", "Topaz of Acid Resistance 10", "Diamond of Strength +1"];
  const augments = dataset.items.filter(v => pins.includes(v.variant_id));
  const filled = await solveLexicographic(buildModel([...pool, ...augments],
    { ...saved.query, pinnedAugments: pins }), highs);
  assert.equal(filled.status, "optimal");
  assert.deepStrictEqual(filled.augmentsPlaced.map(a => a.variant_id).sort(), [...pins].sort());
  assert.equal(filled.effective[marker], 0);
  assert.deepStrictEqual(filled.breakdown[marker], []);
  const plan = farmingPlan({snapshot: {chosen: result.chosen}});
  assert.equal(plan.sources[0].name, "Precious Cargo");
  assert.ok(farmingMarkdown(plan).includes("https://ddowiki.com/page/Precious_Cargo"));
});

test("#1460 disclose the disabled guard and keep the independent Legendary guard", async () => {
  const { dataset, vocab, highs } = await solveEnv();
  const box = dataset.items.find(i => i.variant_id === name);
  const guard = "Legendary Cacophonic Guard";
  const ring = dataset.items.find(i => i.variant_id === "Perfected Salt-Pearl Ring");
  assert.ok(resolvePriorityAdd(guard, vocab, []).ok);
  const result = await solveLexicographic(buildModel([ring], {mlCap: 35, includeArtifact: true, targets: [guard]}), highs);
  assert.equal(result.effective[guard], 1);
  assert.ok(!resolvePriorityAdd(marker, vocab, []).ok);
  for (const text of [affixText(box).join(" "), equippedBody(box, -1, null, new Map())]) {
    assert.match(text, /Cacophonic Guard.*no longer works.*U48/i);
  }
});
