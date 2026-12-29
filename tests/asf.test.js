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

atest("capped ASF uses the equipped winner in projection and all six exports", async () => {
  const snapshot = await pinned([gloves(24)], 15, {
    declaredCredits: [{stat, bonus_type: "Enhancement", value: 2}], targetCaps: {[stat]: 12},
  });
  const rec = {name: "ASF", inputs: {ml: 36, race: "Human", priorities: [stat]}, snapshot};
  const out = require("../web/exporters");
  const attr = require("../web/projection").project(rec).attribution[stat];
  assert.equal(attr.total, 12);
  assert.deepEqual(attr.sources.map(p => [p.bonusType, p.value]), [["Enhancement", 15]]);
  assert.equal(snapshot.creditReport[0].won, false);
  assert.equal(snapshot.creditReport[0].gearInLoadout, 15);
  assert.equal(snapshot.ceilingReport[0].allFilled, true);
  for (const format of ["toMarkdown", "toPrintHtml", "toBBCode"]) {
    assert.match(out[format](rec), /capped at 12 · raw 15/);
  }
  assert.match(out.toCsv(rec), /Arcane Casting Dexterity,12,capped at 12 \(raw 15\),Enhancement \+15 — Sapphire of Spell Agility/);
  const portable = JSON.parse(JSON.stringify(out.toPortableJSON(rec)));
  assert.deepEqual(portable.resolved.attribution[stat], attr);
  assert.deepEqual(portable.core.snapshot.breakdown[stat].map(p => p.value), [15]);
  const gearset = out.toGearset(rec);
  assert.match(gearset, /Arcane Casting Dexterity  12 \(capped at 12\)/);
  assert.match(gearset, /enhancement arcane casting dexterity 15/);
  assert.doesNotMatch(gearset, /beat your best/);
});

atest("shared ASF chooses the largest gain over credit floors across caps and ties", async () => {
  for (const [enh, untyped, raw] of [[0, 0, 15], [2, 0, 15], [5, 0, 15], [9, 0, 19], [0, 4, 19],
                                     [7, 4, 19], [12, 1, 22], [17, 11, 28]]) {
    for (const cap of [4, 10, 12, 14, 15, 30]) {
      const result = await pinned([gloves(24)], 15, {
        targetCaps: {[stat]: cap}, declaredCredits: [
          {stat, bonus_type: "Enhancement", value: enh}, {stat, bonus_type: "Untyped", value: untyped},
        ].filter(c => c.value),
      });
      const parts = result.breakdown[stat];
      assert.equal(result.effective[stat], Math.min(cap, raw));
      assert.equal(parts.reduce((s, p) => s + p.value, 0), raw, JSON.stringify({enh, untyped, cap}));
      assert.ok(parts.filter(p => p.sourceKind !== "declared").length <= 1);
      for (const c of result.creditReport) {
        assert.ok(c.beatGear == null || c.beatGear <= c.value);
        assert.equal(c.won, parts.some(p => p.sourceKind === "declared" && p.bonus_type === c.bonus_type));
      }
    }
  }
});

atest("capped ASF raw, credit and breakdown agree even at a forced weaker LP vertex", async () => {
  const {encodeStage, rawTotalOf, breakdownByTarget, buildCreditReport, solveConstrained} = require("../web/solver");
  const {highs} = await env;
  const {program} = await pinned([gloves(24)], 15, {
    targetCaps: {[stat]: 12}, declaredCredits: [{stat, bonus_type: "Enhancement", value: 2}],
  });
  const weaker = program.zByBucket.get(stat + "||Untyped").find(z => z.value === 10);
  const options = {objectiveStat: stat, sense: "max", extra: [weaker.name + " = 1"]};
  const lp = highs.solve(encodeStage(program, options));
  assert.equal(lp.Status, "Optimal");
  const prim = name => lp.Columns[name]?.Primal || 0;
  assert.equal(prim(weaker.name), 1);
  assert.equal(rawTotalOf(program, prim, stat), 15);
  assert.deepEqual(breakdownByTarget(program, prim)[stat].map(p => p.value), [15]);
  assert.equal(buildCreditReport(program, prim, program.model, [])[0].gearInLoadout, 15);
  for (const tieBreak of [true, false]) {
    const alt = solveConstrained(program, highs, {...options, tieBreak});
    assert.equal(alt.effective[stat], 12);
    assert.deepEqual(alt.breakdown[stat].map(p => p.value), [15]);
  }
});

atest("capped ASF respects exclusions and ignores an unplaced stronger Sapphire", async () => {
  const query = {targetCaps: {[stat]: 6}, declaredCredits: [{stat, bonus_type: "Enhancement", value: 2}]};
  for (const [bonus_type, raw] of [["Enhancement", 10], ["Untyped", 15]]) {
    const result = await pinned([gloves(24)], 15, {...query, excludedTypes: [{stat, bonus_type}]});
    assert.deepEqual(result.breakdown[stat].map(p => p.value), [raw]);
    const low = await pinned([gloves(24)], 15, {...query, targetCaps: {[stat]: 2}, excludedTypes: [{stat, bonus_type}]});
    assert.deepEqual(low.breakdown[stat].map(p => p.value), [raw]);
  }
  const {dataset, highs} = await env;
  const items = [gloves(24), ring, "Sapphire of Spell Agility +15%"].map(id => dataset.items.find(i => i.variant_id === id));
  const result = await solveLexicographic(buildModel(items, {...query, targets: [stat], mlCap: 36, race: "Human",
    slotConstraints: {Gloves: {type: "pin", variant_id: gloves(24)}, Ring: {type: "pin", variant_id: ring}},
  }), highs);
  assert.equal(result.status, "optimal");
  assert.deepEqual(result.augmentsPlaced, []);
  assert.deepEqual(result.breakdown[stat].map(p => p.value), [10, 2]);
});

atest("historical armor and quiver keep one global ACD winner across saved pins", async () => {
  const {dataset, vocab} = await env;
  const {pinConflict} = require("../web/model");
  const {makeVersion} = require("../web/versions");
  const {migratePriorities, migrateLoadout} = require("../web/dataset");
  const armor = "Mythic Arcane Armor", quiver = "Seeker Tap of Spellsight";
  for (const [name, ml, value] of [[armor, 26, 15], [quiver, 16, 10]]) {
    const host = dataset.items.find(v => v.variant_id === name);
    assert.equal(host.no_drop_source, true);
    assert.equal(pinConflict(host, {mlCap: ml, race: "Human"}), null);
    assert.ok(pinConflict(host, {mlCap: ml - 1, race: "Human"}));
    if (name === armor) assert.ok(pinConflict(host, {mlCap: ml, race: "Warforged"}));
    const solo = await pinned([name], 0, {mlCap: ml});
    assert.equal(solo.effective[stat], value);
    assert.equal(solo.breakdown[stat].length, 1);
  }
  const result = await pinned([armor, quiver], 0, {mlCap: 26});
  assert.equal(result.effective[stat], 15);
  assert.deepEqual(result.breakdown[stat].map(p => [p.source, p.value]), [[armor, 15]]);
  const saved = JSON.parse(JSON.stringify(makeVersion({
    id: "acd", name: "ACD", inputs: {priorities: [stat]}, result,
  })));
  assert.deepEqual(migratePriorities(saved.inputs.priorities, vocab),
    {priorities: [stat], substitutions: [], retired: []});
  const restored = migrateLoadout(saved.snapshot);
  assert.deepEqual(restored.chosen.map(c => c.variant.variant_id).sort(), [armor, quiver]);
  assert.equal(restored.effective[stat], 15);
});
