"use strict";
const assert = require("node:assert/strict");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

const { saturationNoticeLines } = require("../web/projection");

const stat = "Arcane Casting Dexterity";
const env = solveEnv();
const ring = "Ring of the Black Abishai";
const gloves = ml => "Nether Grasps (level " + ml + ")";
async function pinned(ids, amount, query = {}, extra = []) {
  const { dataset, highs } = await env;
  const get = id => dataset.items.find(x => x.variant_id === id);
  const items = ids.map(get);
  if (extra.length) items[0] = {...items[0], affixes: items[0].affixes.concat(extra)};
  const pinnedAugments = [];
  if (amount) {
    items.push(get(ring));
    pinnedAugments.push("Sapphire of Spell Agility +" + amount + "%");
  }
  const slotConstraints = Object.fromEntries(items.map(x => [
    x.slot === "Weapon" ? "Main Hand" : x.slot, {type: "pin", variant_id: x.variant_id},
  ]));
  const result = await solveLexicographic(buildModel(items.concat(pinnedAugments.map(get)), {
    targets: [stat], mlCap: 36, race: "Human", slotConstraints, pinnedAugments, ...query,
  }), highs);
  assert.equal(result.status, "optimal");
  assert.deepEqual(result.augmentsPlaced.map(a => a.variant_id), pinnedAugments);
  return result;
}

for (const ml of [16, 17, 18, 23, 24, 25]) {
  atest("Nether Grasps ML" + ml + " and socketed Sapphire share the global ASF maximum", async () => {
    const expected = ml < 24 ? 5 : 10;
    assert.equal((await pinned([gloves(ml)], 0)).effective[stat], expected);
    const both = await pinned([gloves(ml)], 5);
    assert.equal(both.effective[stat], expected);
    assert.deepEqual(saturationNoticeLines(both), [
      `${stat} is at its ceiling of ${expected}%. Only the highest global item reduction applies.`,
    ]);
  });
}

atest("Sapphire removal, stronger sources and original receipt types", async () => {
  const {dataset} = await env;
  for (const [ids, stone, expected, type] of [
    [[], 5, 5, "Enhancement"],
    [[gloves(24)], 5, 10, "Untyped"],
    [[gloves(16)], 10, 10, "Enhancement"],
    [[gloves(25)], 15, 15, "Enhancement"],
    [[gloves(25), "Echo of the Artblade"], 5, 15, "Untyped"],
  ]) {
    const result = await pinned(ids, stone);
    assert.equal(result.perTarget[stat], expected);
    assert.equal(result.ceilingReport.find(r => r.stat === stat).ceiling, expected);
    assert.deepEqual(result.breakdown[stat].map(p => [p.bonus_type, p.value]), [[type, expected]]);
    for (const id of ids) {
      const a = dataset.items.find(x => x.variant_id === id).affixes.find(a => a.name === stat);
      assert.deepEqual([a.type, a.unit], ["Untyped", "pct"]);
    }
  }
});

atest("ASF caps, original-type exclusions and non-item declarations", async () => {
  const capped = await pinned([gloves(24)], 5, {targetCaps: {[stat]: 4}});
  assert.equal(capped.effective[stat], 4);
  assert.deepEqual(capped.breakdown[stat].map(p => p.value), [10]);
  for (const [bonus_type, expected] of [["Enhancement", 10], ["Untyped", 5]]) {
    const result = await pinned([gloves(24)], 5, {excludedTypes: [{stat, bonus_type}]});
    assert.equal(result.effective[stat], expected);
  }
  const credited = await pinned([gloves(24)], 15, {
    declaredCredits: [{stat, bonus_type: "Enhancement", value: 2}],
  });
  assert.equal(credited.effective[stat], 15);
  assert.equal(credited.ceilingReport[0].ceiling, 15);
  assert.match(saturationNoticeLines(credited)[0], /ceiling of 15%/);
  for (const [bonus_type, value, expected] of [["Enhancement", 12, 22], ["Untyped", 4, 19]]) {
    const declared = await pinned([gloves(24)], 15, {declaredCredits: [{stat, bonus_type, value}]});
    assert.equal(declared.effective[stat], expected);
    assert.equal(declared.ceilingReport[0].ceiling, expected);
    assert.equal(declared.breakdown[stat].reduce((sum, p) => sum + p.value, 0), expected);
  }
  const cappedCredit = await pinned([gloves(24)], 15, {
    declaredCredits: [{stat, bonus_type: "Enhancement", value: 2}], targetCaps: {[stat]: 14},
  });
  assert.equal(cappedCredit.effective[stat], 14);
  assert.deepEqual(cappedCredit.breakdown[stat].map(p => p.value), [15]);
});

atest("host-local Twilight stays separate and filigrees stay outside the item rule", async () => {
  for (const [id, flag] of [["Shadowmail (level 16)", "Twilight"], ["Shadowmail (level 25)", "Greater Twilight"]]) {
    const result = await pinned([gloves(24), id], 5, {targets: [stat, flag]});
    assert.equal(result.effective[stat], 10);
    assert.equal(result.effective[flag], 1);
  }
  // Synthetic channel sentinels only. Filigrees are outside the catalog.
  const other = "Accuracy";
  const result = await pinned([gloves(24)], 5, {targets: [stat, other]}, [
    {name: stat, type: "Filigree", value: 1, unit: "pct", eligible: true},
    ...["Untyped", "Enhancement"].map(type => ({name: other, type, value: 3, unit: "flat", eligible: true})),
  ]);
  assert.equal(result.effective[stat], 11);
  assert.equal(result.effective[other], 6);
});

atest("all existing Dexterity carriers preserve their rank and source type with each Sapphire", async () => {
  const {dataset} = await env;
  const hosts = dataset.items.filter(i => i.affixes.some(a => a.name === stat && a.type === "Untyped"));
  assert.equal(hosts.length, 17);
  for (const host of hosts) {
    const a = host.affixes.find(x => x.name === stat);
    assert.equal(a.unit, "pct");
    assert.ok([5, 10, 15].includes(a.value));
    for (const stone of [5, 10, 15]) {
      const result = await pinned([host.variant_id], stone);
      assert.ok(result.chosen.some(c => c.variant.variant_id === host.variant_id), host.variant_id);
      assert.equal(result.effective[stat], Math.max(a.value, stone), host.variant_id);
      assert.equal(result.breakdown[stat].length, 1);
      assert.equal(result.breakdown[stat][0].value, result.effective[stat]);
    }
  }
});

atest("the optimizer selects the strongest available global reduction without pins", async () => {
  const {dataset, highs} = await env;
  const pool = [gloves(16), gloves(24), ring, "Sapphire of Spell Agility +5%", "Sapphire of Spell Agility +15%"]
    .map(id => dataset.items.find(i => i.variant_id === id));
  const result = await solveLexicographic(buildModel(pool, {targets: [stat], mlCap: 36, race: "Human"}), highs);
  assert.equal(result.status, "optimal");
  assert.equal(result.effective[stat], 15);
  assert.deepEqual(result.augmentsPlaced.map(a => a.variant_id), ["Sapphire of Spell Agility +15%"]);
  assert.deepEqual(result.breakdown[stat].map(p => p.value), [15]);
});
