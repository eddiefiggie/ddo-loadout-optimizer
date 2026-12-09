"use strict";
const assert = require("assert");
const { atest, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

(async () => {
  const { dataset, highs } = await solveEnv();
  const set = "Legendary Wrath of Sora Kell";
  const item = name => dataset.items.find(v => v.variant_id === name);
  const ring = item("Legendary Katra's Razor Wit");
  const helmet = item("Legendary Teraza's Perfect Sight");
  const other = item("Legendary Katra's Wit");
  const pool = [ring, helmet];
  const unrelated = dataset.items.find(v => v.slot === "Ring" && v.ml <= 36 && !v.artifact && !v.set_bonus.length);
  const query = { mlCap: 36, targets: ["Imbue Dice"], pinnedSets: [set] };
  const pin = v => ({ type: "pin", variant_id: v.variant_id });
  for (const ownedMode of [false, true]) {
    await atest("required Legendary Wrath counts two physical rings in ownedMode=" + ownedMode, async () => {
      const m = buildModel(pool, { ...query, ownedMode });
      assert.deepStrictEqual(m.pinnedSets, [set]);
      const r = await solveLexicographic(m, highs);
      assert.strictEqual(r.status, "optimal");
      assert.strictEqual(r.perTarget["Imbue Dice"], 3);
      assert.deepStrictEqual(r.chosen.filter(c => c.slot === "Ring").map(c => c.variant.variant_id).sort(),
        [ring.variant_id, ring.variant_id + "::twin"]);
    });
  }
  await atest("ring set capacity respects exact pins, empty slots, filtered inventory and different rings", async () => {
    const available = (p, q) => buildModel(p, { ...query, ...q }).setPinReport[0];
    assert.strictEqual(available(pool, { slotConstraints: { Ring: pin(ring) } }).available, 2);
    assert.strictEqual(available(pool, { slotConstraints: { Ring: { type: "empty" } } }).available, 1);
    assert.strictEqual(available(pool, { slotConstraints: { Helmet: { type: "empty" } } }).available, 2);
    assert.strictEqual(available([...pool, unrelated], { slotConstraints: { Ring: pin(unrelated) } }).available, 2);
    assert.strictEqual(available(pool, { blocklist: [ring.variant_id + "::twin"] }).available, 2);
    assert.strictEqual(available(pool, { blocklist: [ring.variant_id] }).available, 1);
    assert.strictEqual(available([helmet], { ownedMode: true }).available, 1);
    assert.strictEqual(available([ring, other, helmet], { slotConstraints: {
      Ring: { type: "pin", variant_ids: [ring.variant_id, other.variant_id] },
    } }).verdict, "pinned");
  });
})().catch(e => fail("Required ring capacity", e));
