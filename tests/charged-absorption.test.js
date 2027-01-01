"use strict";
const historicalVariant = require("./_historicalVariant");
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
  ["Epic Phiarlan Mirror Cloak", spell, 5, 1],
  ["Legendary Phiarlan Mirror Cloak", spell, 20, 5],
  ["Jeweled Cloak (level 13)", spell, 5, 5],
  ["Jeweled Cloak (level 14)", spell, 8, 8],
  ["Jeweled Cloak (level 23)", spell, 20, 10],
  ["Jeweled Cloak (level 23) [End chest]", spell, 20, 10],
  ["Jeweled Cloak (level 23) [Chain end reward]", spell, 20, 10],
  ["Jeweled Cloak (level 24)", spell, 20, 10],
  ["Jeweled Cloak (level 25)", spell, 25, 10],
  ["The Two-Headed Platinum Piece", spell, 50, 10],
  ["Mantle of the Worldshaper", spell, 5, 1],
];

function pinned(hosts, targets) {
  return {mlCap: 36, race: "Human", includeArtifact: true, targets,
    slotConstraints: Object.fromEntries(hosts.map(v => [
      v.slot === "Weapon" ? "Main Hand" : v.slot, {type: "pin", variant_id: v.variant_id},
    ]))};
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
    ["Pale Lavender Ioun Stone (unsuppressed)", spell, 0], ["Reflection of the Artblade", curse, 0],
  ]) {
    const v = value ? item(name) : historicalVariant(item(name)), legacy = stat + " clicky";
    if (!value) {
      assert.ok(affixText(v).includes("✓ " + legacy));
      assert.strictEqual((await solve([v], pinned([v], [stat]))).effective[stat], 0);
    }
    const r = await solve([v], pinned([v], [stat, legacy]));
    assert.deepStrictEqual([r.effective[stat], r.effective[legacy]], [value, 1 - value]);
    const query = pinned([v], [legacy]);
    const previous = await solve([v], query);
    assert.strictEqual(previous.effective[legacy], 1 - value);
    if (!value) {
      const saved = Store.serializeCharacter(name, {priorities: [legacy]}, {query, result: previous});
      const row = X.toPortableJSON(saved).resolved.loadout.find(i => i.item === name);
      const held = row.affixes.find(a => a.name === legacy);
      assert.ok(held && !("charges" in held) && !("activation" in held));
      assert.ok(!row.affixes.some(a => a.name === stat));
    }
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

test("Spell Absorption credits one presence across the cloak and artifact", async () => {
  const {dataset} = await env;
  const hosts = ["Mantle of the Worldshaper", "The Two-Headed Platinum Piece"].map(
    name => dataset.items.find(v => v.variant_id === name));
  const query = pinned(hosts, [spell]);
  const result = await solve(hosts, query);
  assert.strictEqual(result.effective[spell], 1);
  assert.strictEqual(R.attributionByTarget(result)[spell].length, 1);
  const text = X.toCsv(Store.serializeCharacter("Combined", {priorities: [spell]}, {query, result}));
  assert.ok(text.includes("5 charges, recharges 1 per day"));
  assert.ok(text.includes("50 charges, recharges 10 per day"));
  assert.ok(!text.includes("55 charges"));
});

test("#1437 epic cloak acquisition copies keep independent sockets and Magnetism", async () => {
  const {dataset} = await env;
  const copies = dataset.items.filter(v => /^Jeweled Cloak \(level 2[345]\)/.test(v.variant_id));
  assert.strictEqual(copies.length, 5);
  for (const [suffix, origin, slots, magnetism] of [
    ["23)", "Unknown", ["Yellow"], 0],
    ["23) [End chest]", "End chest", ["Yellow"], 108],
    ["23) [Chain end reward]", "Chain end reward", ["Yellow", "Colorless"], 0],
    ["24)", undefined, ["Green"], 114],
    ["25)", undefined, ["Green", "Yellow"], 0],
  ]) {
    const v = copies.find(i => i.variant_id === "Jeweled Cloak (level " + suffix);
    assert.strictEqual(v.acquisition_origin, origin);
    assert.deepStrictEqual(v.augment_slots, slots);
    const result = await solve([v], pinned([v], [spell, "Magnetism"]));
    assert.deepStrictEqual([result.effective[spell], result.effective.Magnetism], [1, magnetism]);
  }
});

test("#911 ML12 Jeweled Cloak preserves neutral-only credit across all three origins", async () => {
  const {dataset, highs} = await env;
  const base = "Jeweled Cloak (level 12)", legacy = spell + " clicky";
  const hosts = dataset.items.filter(v => v.variant_id === base || v.acquisition_base === base);
  assert.deepStrictEqual(hosts.map(v => v.acquisition_origin).sort(), ["Chain end reward", "End chest", "Unknown"]);
  for (const host of hosts) {
    const id = host.variant_id, origin = host.acquisition_origin;
    assert.strictEqual(host.ml, 12);
    assert.deepStrictEqual(host.augment_slots, origin === "Chain end reward" ? ["Colorless"] : []);
    const grants = host.affixes.filter(a => a.name === spell || a.name === legacy);
    assert.strictEqual(grants.length, 1);
    assert.strictEqual(grants[0], host.affixes[4]);
    assert.deepStrictEqual([grants[0].name, grants[0].charges, grants[0].recharge_per_day], [spell, 5, 5]);
    assert.ok(!("activation" in grants[0]) && !grants[0].legacy_clicky);
    for (const priorities of [[spell], [legacy], [spell, legacy], [legacy, spell]]) {
      const targets = [...priorities, "Magnetism", "Acid Resistance", "Sonic Resistance"];
      const query = {...pinned([host], targets), mlCap: 12};
      const rec = Store.serializeCharacter(id, {priorities: targets}, {query});
      const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
      assert.ok(Store.saveCharacter(rec, store).ok);
      const saved = Store.loadCharacter(id, store);
      assert.deepStrictEqual(saved.inputs.priorities, targets);
      const result = await solve([host], saved.query);
      if (priorities.includes(spell)) {
        assert.strictEqual(result.effective[spell], 1);
        assert.strictEqual(result.breakdown[spell].length, 1);
      }
      if (priorities.includes(legacy)) assert.strictEqual(result.effective[legacy], 0);
      assert.strictEqual(result.effective.Magnetism, origin === "End chest" ? 66 : 0);
      assert.strictEqual(result.effective["Acid Resistance"], 5);
      assert.strictEqual(result.effective["Sonic Resistance"], 0);
    }
    const q = pinned([host], [spell]);
    assert.strictEqual((await solveLexicographic(M.buildModel([host], {...q, mlCap: 11}), highs)).status, "infeasible");
    const removed = {...host, affixes: host.affixes.filter(a => a.name !== spell)};
    assert.strictEqual((await solve([removed], q)).effective[spell], 0);
  }
});
