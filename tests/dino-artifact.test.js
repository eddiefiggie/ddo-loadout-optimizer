"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { assignDinoInserts } = require("../web/projection");
const { stripResult, migrateResult } = require("../web/persist");

test("#1069: artifact and ordinary Dino capacities, scores and saved placements", async () => {
  const { dataset, highs } = await solveEnv();
  const cloak = dataset.items.find(i => i.variant_id === "Dinosaur Bone Cloak");
  const belt = dataset.items.find(i => i.variant_id === "Dinosaur Bone Belt");
  const pool = dataset.dino_inserts;
  async function solve(hosts, targets, { blocklist = [], pin = true } = {}) {
    const slotConstraints = pin ? Object.fromEntries(hosts.map(i =>
      [i.slot, { type: "pin", variant_id: i.variant_id }])) : {};
    const model = buildModel(hosts, { mlCap: 31, includeArtifact: true, craftingRung: "everything",
      targets, blocklist, slotConstraints }, pool);
    const r = await solveLexicographic(model, highs);
    assert.strictEqual(r.status, "optimal");
    return r;
  }
  const targets = ["Intelligence", "Physical Sheltering"];
  for (const [host, expected] of [[cloak, [14, 35]], [belt, [15, 38]]]) {
    const r = await solve([host], targets);
    assert.deepStrictEqual(targets.map(t => r.effective[t]), expected);
    assert(r.dinoPlaced.every(p => p.hostId === host.variant_id));
  }
  const both = await solve([cloak, belt], [...targets, "Constitution", "Magical Sheltering"]);
  assert.deepStrictEqual(Object.values(both.effective), [15, 38, 14, 35]);
  const snapshot = JSON.parse(JSON.stringify(stripResult(both)));
  const saved = migrateResult(snapshot);
  const part = saved.breakdown.Intelligence.find(p => p.sourceKind === "dino");
  assert.strictEqual(part.source, "Scale: Intelligence");
  assert.strictEqual(part.slot, belt.slot);
  assert.deepStrictEqual(part.hostIds, [belt.variant_id]);
  const chosen = saved.chosen.slice().reverse();
  const assignment = assignDinoInserts(chosen, saved.dinoPlaced);
  assert.strictEqual(assignment.unplaced.length, 0);
  assert.strictEqual(saved.dinoPlaced.length, 4);
  for (const [index, inserts] of assignment.byIndex) {
    assert.strictEqual(inserts.length, 2);
    assert(inserts.every(i => i.hostId === chosen[index].variant.variant_id));
  }
  const legacy = { ...saved.dinoPlaced[0], affixes: [{stat:"Intelligence", bonus_type:"Enhancement", value:14}] };
  delete legacy.hostId;
  delete legacy.hostSlot;
  assert.strictEqual(assignDinoInserts([ {slot: belt.slot, variant: belt} ], [legacy])
    .byIndex.get(0)[0].affixes[0].value, 14);
  const blocked = await solve([cloak, belt], targets, {
    blocklist: [pool.find(r => r.name === "Scale: Intelligence").block_key],
  });
  assert.strictEqual(blocked.effective.Intelligence, 0);
  assert.strictEqual(blocked.effective["Physical Sheltering"], 38);
  const best = await solve([cloak, belt], targets, {pin:false});
  assert.deepStrictEqual(targets.map(t => best.effective[t]), [15, 38]);
  assert(best.dinoPlaced.every(i => i.hostId === belt.variant_id));
});

test("Wiki Fang and Horn values follow the physical ordinary or artifact host", async () => {
  const { dataset, highs } = await solveEnv();
  const cases = [
    ["Fang: Deception", ["Deception", "Sneak Attack Damage"], [11, 17], [12, 18]],
    ["Fang: Accuracy", ["Accuracy"], [21], [23]],
    ["Horn: Armor Piercing", ["Armor-Piercing"], [22], [24]],
    ["Horn: Enhanced Ghostly", ["Enhanced Ghostly", "Hide", "Move Silently"], [1, 5, 5], [1, 5, 5]],
  ];
  for (const [name, targets, ordinary, artifact] of cases) {
    const insert = dataset.dino_inserts.find(row => row.name === name);
    for (const [id, values] of [["Dinosaur Bone Cloak", ordinary], ["Dinosaur Bone Belt", artifact]]) {
      const base = dataset.items.find(i => i.variant_id === id);
      for (const overlap of [false, true]) {
        const host = { ...base, affixes: overlap ? insert.affixes.map((a, i) => ({
          name: a.stat, type: a.bonus_type, value: values[i] + 1, eligible: true, unit: a.unit,
        })) : [] };
        const model = buildModel([host], { mlCap: 31, craftingRung: "everything", targets,
          slotConstraints: { [host.slot]: { type: "pin", variant_id: id } } }, [insert]);
        const result = await solveLexicographic(model, highs);
        assert.strictEqual(result.status, "optimal");
        assert.deepStrictEqual(targets.map(t => result.effective[t]), values.map(v => v + Number(overlap)));
      }
    }
  }
});

test("Dinosaur Bone weapon recipes use the worn weapon's caster grants", async () => {
  const { dataset, highs } = await solveEnv();
  for (const id of ["Dinosaur Bone Longsword", "Dinosaur Bone Quarterstaff"]) {
    const staff = id === "Dinosaur Bone Quarterstaff";
    const host = dataset.items.find(row => row.variant_id === id);
    for (const [name, stat, amount, implement, focus] of [
      ["Shadowscale", "Magical Efficiency", 10, 31, 2],
      ["Brightscale", "Spell Penetration", 9, 15, 2],
      ["Iridiscent Scale", "Combustion", 102, 15, 2],
      ["Iridiscent Fang", "Universal Spell Lore", 5, 15, 7],
    ]) {
      const targets = [stat, "Universal Spell Power", "Evocation Focus"];
      const inserts = dataset.dino_inserts.filter(row => row.name === name);
      const model = buildModel([host], { mlCap: 31, craftingRung: "everything", targets,
        slotConstraints: { [host.slot]: { type: "pin", variant_id: id } } }, inserts);
      const result = await solveLexicographic(model, highs);
      assert.strictEqual(result.status, "optimal");
      const placed = result.dinoPlaced.find(row => row.name === name);
      assert.ok(placed, name);
      const grant = stat => placed.affixes.find(a => a.stat === stat);
      assert.strictEqual(grant("Universal Spell Power")?.value || 0, staff ? implement : 0);
      assert.strictEqual(grant("Evocation Focus")?.value || 0, staff || name === "Iridiscent Fang" ? focus : 0);
      assert.strictEqual(grant(stat)?.value || 0, !staff && name === "Iridiscent Fang" ? 0 : amount);
      if (grant(stat) && ["Magical Efficiency", "Universal Spell Lore"].includes(stat)) {
        assert.strictEqual(grant(stat).unit, "pct");
      }
    }
  }
});

test("#1481: name the selected Fang but attribute only a uniquely compatible hand", async () => {
  const { dataset, highs } = await solveEnv();
  const stat = "Good Aligned";
  const flame = dataset.dino_inserts.find(i => i.name === "Flamefang");
  const orb = "Dinosaur Bone Orb";
  async function pinned(main, inserts) {
    const items = dataset.items.filter(i => [main, orb].includes(i.variant_id));
    const query = { mlCap: 34, race: "Human", targets: [stat], slotConstraints: {
      "Main Hand": { type: "pin", variant_id: main },
      "Off Hand": { type: "pin", variant_id: orb },
    } };
    const result = await solveLexicographic(buildModel(items, query, inserts), highs);
    assert.strictEqual(result.status, "optimal");
    return result;
  }
  const sword = "Legendary Cataclysmic Longsword";
  const empty = await pinned(sword, []);
  assert.strictEqual(empty.effective[stat], 0);
  assert.deepStrictEqual(empty.breakdown[stat], []);
  const unique = await pinned(sword, [flame]);
  const ambiguous = await pinned("Dinosaur Bone Longsword", [flame]);
  for (const r of [unique, ambiguous]) {
    assert.strictEqual(r.effective[stat], 1);
    assert.deepStrictEqual(r.dinoPlaced.map(p => p.name), ["Flamefang"]);
    assert.deepStrictEqual(r.breakdown[stat].map(p => p.source), ["Flamefang"]);
  }
  assert.strictEqual(unique.breakdown[stat][0].slot, "Off Hand");
  assert.deepStrictEqual(unique.breakdown[stat][0].hostIds, [orb]);
  assert.strictEqual(ambiguous.breakdown[stat][0].slot, null);
  assert.strictEqual(ambiguous.breakdown[stat][0].hostIds, null);
});
