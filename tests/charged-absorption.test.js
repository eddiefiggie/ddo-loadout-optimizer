"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const M = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const Store = require("../web/persist");
const X = require("../web/exporters");
const R = require("../web/results");

const spell = "Spell Absorption", curse = "Curse Absorption";
const env = solveEnv();
const cases = [
  ["Dream of the Worldshaper", spell, 5, 1],
  ["Legendary Dream of the Worldshaper", spell, 20, 5],
  ["Crystalline Gauntlets", spell, 20, 10],
  ["Demogorgon's Reign", curse, 10, 10],
];

function pinned(hosts, targets) {
  return {mlCap: 36, race: "Human", includeArtifact: true, targets,
    slotConstraints: Object.fromEntries(hosts.map(v => [v.slot, {type: "pin", variant_id: v.variant_id}]))};
}

async function solve(hosts, query) {
  const {highs} = await env;
  const result = await solveLexicographic(M.buildModel(hosts, query), highs);
  assert.strictEqual(result.status, "optimal");
  assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id).sort(), hosts.map(v => v.variant_id).sort());
  return result;
}

for (const [name, stat, charges, daily] of cases) {
  test("#1432 neutral priority, charges and legacy save on " + name, async () => {
    const {dataset, vocab} = await env;
    const host = dataset.items.find(i => i.variant_id === name);
    const legacy = stat + " clicky";
    assert.ok(vocab.presence.has(stat) && vocab.suggestions.includes(stat));
    assert.ok(!vocab.suggestions.includes(legacy) && vocab.known.has(legacy));
    assert.strictEqual(vocab.canonical(legacy), legacy);
    const query = pinned([host], [stat]);
    const result = await solve([host], query);
    assert.strictEqual(result.effective[stat], 1);
    const detail = (stat === spell ? "passive, " : "") + charges + " charges, recharges " + daily + " per day";
    const label = stat + " (" + detail + ")";
    assert.ok(affixText(host).includes("✓ " + label));
    const rec = Store.serializeCharacter(name, {priorities: [stat]}, {query, result});
    for (const format of [X.toMarkdown, X.toCsv, X.toPrintHtml, X.toGearset, X.toBBCode]) {
      const text = format(rec);
      const printed = format === X.toMarkdown ? text.replace(/\\([()])/g, "$1") : text;
      assert.ok(printed.includes(label), format.name);
      if (format === X.toGearset) assert.ok(printed.split("\n").find(line => line.includes(label)).startsWith("#"));
      assert.ok(!text.includes(legacy));
    }
    const row = X.toPortableJSON(rec).resolved.loadout.find(i => i.slot === host.slot);
    const affix = row.affixes.find(a => a.name === stat);
    assert.deepStrictEqual([affix.charges, affix.recharge_per_day], [charges, daily]);
    assert.ok(!row.affixes.some(a => a.name === legacy));

    const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
    const old = Store.serializeCharacter(name, {priorities: [legacy]}, {query: pinned([host], [legacy])});
    assert.ok(Store.saveCharacter(old, store).ok);
    const loaded = Store.loadCharacter(name, store);
    assert.deepStrictEqual(loaded.inputs.priorities, [legacy]);
    const restored = await solve([host], loaded.query);
    assert.strictEqual(restored.effective[legacy], 1);
    const ctx = {result: restored, attr: R.attributionByTarget(restored), targets: [legacy]};
    const card = R.equippedBody(host, 0, null, null, false, null, ctx);
    assert.ok(card.includes(label));
    assert.ok(!card.includes(legacy), "legacy lookup must not add a second effect to the card");
    assert.ok(M.slotReachabilityFor(legacy, [host]).length);
    assert.ok(M.poolStatNames(M.buildModel([host], loaded.query)).has(legacy));
    for (const order of [[legacy, stat], [stat, legacy]]) {
      const both = await solve([host], pinned([host], order));
      assert.deepStrictEqual([both.effective[legacy], both.effective[stat]], [0, 1]);
    }
  });
}

test("#1432 separate spell and curse presence, no addition and no global clicky alias", async () => {
  const {dataset} = await env;
  const item = name => dataset.items.find(i => i.variant_id === name);
  const hosts = [cases[0], cases[2], cases[3]].map(([name]) => item(name));
  const pair = await solve(hosts, pinned(hosts, [spell, curse]));
  assert.deepStrictEqual([pair.effective[spell], pair.effective[curse]], [1, 1]);
  for (const [name, stat, value] of [
    ["Jeweled Cloak (level 12)", spell, 1], ["Palisade, the Ward of Karliath", curse, 1],
    ["Mantle of the Worldshaper", spell, 0], ["Reflection of the Artblade", curse, 0],
  ]) {
    const v = item(name), legacy = stat + " clicky";
    const r = await solve([v], pinned([v], [stat, legacy]));
    assert.deepStrictEqual([r.effective[stat], r.effective[legacy]], [value, 1 - value]);
    assert.strictEqual((await solve([v], pinned([v], [legacy]))).effective[legacy], 1 - value);
  }
});

test("#1432 unpinned choices keep unrelated activations and reviewed hosts separate", async () => {
  const {dataset, highs} = await env;
  const hosts = ["Dream Cloak", "Dream of the Worldshaper"].map(
    id => dataset.items.find(v => v.variant_id === id));
  const other = "Deep Slumber clicky";
  for (const [first, second, winner] of [[other, spell, 0], [spell, other, 1], [spell + " clicky", other, 1]]) {
    const query = {mlCap: 36, race: "Human", targets: [first, second]};
    const result = await solveLexicographic(M.buildModel(hosts, query), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id), [hosts[winner].variant_id]);
    assert.deepStrictEqual([result.effective[first], result.effective[second]], [1, 0]);
  }
  assert.ok(affixText(hosts[0]).includes("✓ " + other));
});
