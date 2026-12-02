"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");
const { retireMetadataTargets, retiredLabelMessage } = require("../web/dataset");
const { displayedItemAffixes, affixLabel } = require("../web/projection");
const { applySavedBundle } = require("../web/wizard");
const marker = "Upgradeable - Tier";

test("upgrade headings survive on every host without entering the optimizer", async () => {
  const { highs, dataset, vocab } = await solveEnv();
  const hosts = dataset.items.filter(item => item.upgrade_tiers);
  assert.strictEqual(hosts.length, 121);
  assert.strictEqual(hosts.flatMap(item => item.upgrade_tiers).length, 273);
  assert(!vocab.known.has(marker));
  assert(!vocab.suggestions.includes(marker));
  assert(retiredLabelMessage(vocab, marker).includes("cannot be ranked"));
  for (const host of hosts) {
    assert(host.affixes.every(a => a.name !== marker));
    const labels = displayedItemAffixes(host).filter(a => a.effect_detail).map(a => affixLabel(a));
    for (const tier of host.upgrade_tiers) assert(labels.includes(marker + " " + tier));
    const result = await solveLexicographic({targets: [marker], mlCap: 36,
      worn: [{slot: host.slot, cardinality: 1, variants: [host]}]}, highs);
    assert.strictEqual(result.status, "optimal", host.variant_id);
    assert.strictEqual((result.effective || {})[marker] || 0, 0);
  }
});

test("retiring a saved priority removes its own bounds and credit even when orphaned", () => {
  const credit = {stat: marker, value: 2, bonus_type: "Untyped"};
  const real = {stat: "Strength", value: 2, bonus_type: "Insight"};
  const snapshot = {effective: {[marker]: 3}, chosen: [{variant_id: "Glass Cannon"}]};
  const base = {targetFloors: {[marker]: 4, Strength: 1}, targetCaps: {[marker]: 8},
    declaredCredits: {a: credit, b: real}, snapshot, slotConstraints: {"Off Hand": {type: "pin"}}};
  for (const priorities of [[marker], [marker, "Strength"], ["Strength"]]) {
    const saved = {...base, priorities};
    const original = JSON.stringify(saved);
    const {changes, notice} = retireMetadataTargets(saved);
    const active = {...saved, ...changes};
    assert.deepStrictEqual(active.priorities, priorities.filter(s => s !== marker));
    assert.deepStrictEqual(active.targetFloors, {Strength: 1});
    assert.deepStrictEqual(active.targetCaps, {});
    assert.deepStrictEqual(active.declaredCredits, {b: real});
    assert.strictEqual(active.snapshot, snapshot);
    assert.strictEqual(active.slotConstraints, base.slotConstraints);
    assert.strictEqual(JSON.stringify(saved), original);
    assert(notice.includes("minimum") && notice.includes("maximum") && notice.includes("credit"));
    assert.strictEqual(retireMetadataTargets(active).notice, null);
  }
  const bundle = applySavedBundle({affixes: [marker, "Strength"], floors: {[marker]: 6, Strength: 1}},
    [], {known: new Set(["Strength"])}, base.declaredCredits);
  assert.deepStrictEqual(bundle.priorities, ["Strength"]);
  assert.deepStrictEqual(bundle.declaredCredits, {b: real});
  assert.deepStrictEqual(bundle.targetFloors, {Strength: 1});
});

test("legacy saves and backups keep the original result while active controls can be healed", () => {
  const store = require("../web/persist");
  const backup = require("../web/backup");
  const exporters = require("../web/exporters");
  const name = "Tier compatibility";
  const slotConstraints = {"Off Hand": {type: "pin", variant_ids: ["Glass Cannon (legacy) (tier 3)"]}};
  const inputs = {priorities: [marker, "VotAU", "Strength"], targetFloors: {[marker]: 2, VotAU: 1}, slotConstraints};
  const query = {targets: inputs.priorities, slotConstraints};
  const result = {status: "optimal", effective: {[marker]: 3, VotAU: 1}, chosen: []};
  const saved = store.serializeCharacter(name, inputs, {query, result}, "12022026.11");
  const records = new Map();
  const storage = {getItem: k => records.get(k), setItem: (k, v) => records.set(k, v)};
  assert(store.saveCharacter(saved, storage).ok);
  const restored = store.loadCharacter(name, storage);
  const imported = backup.parseBackup(JSON.stringify(backup.serializeAll({[name]: restored}, {})));
  assert(imported.ok);
  const record = imported.characters[name];
  const active = {...record.inputs, ...retireMetadataTargets(record.inputs).changes};
  assert.deepStrictEqual(active.priorities, ["Strength"]);
  assert.deepStrictEqual(active.slotConstraints, slotConstraints);
  assert.deepStrictEqual(record.snapshot, saved.snapshot);
  assert.deepStrictEqual(record.query.targets, [marker, "VotAU", "Strength"]);
  for (const format of ["toMarkdown", "toCsv", "toPrintHtml", "toBBCode", "toGearset"]) {
    assert.strictEqual(exporters[format](record), exporters[format](saved), format);
  }
});

test("every verified Vaults host rejects VotAU as a direct objective and retains its location", async () => {
  const fs = require("fs"), path = require("path");
  const {highs, dataset, vocab} = await solveEnv();
  const rows = fs.readFileSync(path.join(__dirname, "../docs/wiki-evidence/upgrade-metadata.tsv"), "utf8")
    .trim().split("\n").slice(1).map(line => line.split("\t"));
  assert.strictEqual(new Set(rows.map(row => row[0])).size, 52);
  assert(!vocab.known.has("VotAU"));
  for (const [url, level] of rows) {
    const host = dataset.items.find(v => v.wiki_url && v.wiki_url.endsWith(url) && Number(v.ml) === Number(level));
    assert(host, url);
    assert.strictEqual(host.location_quest, "Vaults of the Artificers");
    assert(host.affixes.every(a => a.name !== "VotAU"));
    const r = await solveLexicographic({targets: ["VotAU"], mlCap: 36,
      worn: [{slot: host.slot, cardinality: 1, variants: [host]}]}, highs);
    assert.strictEqual(r.status, "optimal");
    assert.strictEqual((r.effective || {}).VotAU || 0, 0);
  }
  const settings = {priorities: [marker, "VotAU", "Strength"], targetFloors: {VotAU: 1},
    targetCaps: {VotAU: 2}, declaredCredits: {a: {stat: "VotAU", value: 1}}};
  const {changes, notice} = retireMetadataTargets(settings);
  assert.deepStrictEqual(changes, {priorities: ["Strength"], targetFloors: {}, targetCaps: {}, declaredCredits: {}});
  assert(notice.includes("VotAU") && notice.includes(marker));
});
