"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel, twinIdOf } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { browsableItems, filterVariants, setChipText } = require("../web/browse");
const { satisfiedSetDetail } = require("../web/projection");

test("Deadly Diabolist displays companion bonuses and never grants player abilities", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"];
  const rows = filterVariants(browsableItems(dataset), { query: "Deadly Diabolist" });
  assert.strictEqual(rows.length, 9);
  for (const [prefix, ml, value] of [["", 4, 4], ["Epic ", 20, 8], ["Legendary ", 30, 12]]) {
    const name = prefix + "Deadly Diabolist";
    const members = rows.filter(row => row.sets.includes(name));
    const detail = `Summons, charmed monsters and hirelings gain +${value} to all ability scores.`;
    assert.deepStrictEqual(members.map(row => row.source_item).sort(),
      ["Docent", "Ring", "Robe"].map(host => prefix + "Diabolist's " + host));
    for (const row of members) {
      assert.strictEqual(row.ml, ml);
      assert.strictEqual(setChipText(row._setGranted[0]), `Set: ${name} (with 2 pieces) — ${detail}`);
      assert.deepStrictEqual(row.parsed_set_bonuses[0].affixes, []);
    }
    const ring = members.find(row => row.slot === "Ring");
    assert.strictEqual(ring.duplicable_ring, undefined);
    for (const armor of members.filter(row => row.slot === "Armor")) {
      const race = armor.type === "Docents" ? "Warforged" : "Human";
      for (const pair of [false, true]) {
        const pool = pair ? [armor, ring] : [armor];
        const query = { race, mlCap: ml, targets, blocklist: [twinIdOf(ring.variant_id)],
          slotConstraints: Object.fromEntries(pool.map(row => [row.slot, { type: "pin", variant_id: row.variant_id }])) };
        const result = await solveLexicographic(buildModel(pool, query), highs);
        assert.strictEqual(result.status, "optimal");
        const active = satisfiedSetDetail(result).filter(s => s.set === name);
        assert.strictEqual(active.length, pair ? 1 : 0);
        if (pair) assert.deepStrictEqual(active[0].affixes, [{effect_detail: detail}]);
        const withoutSet = pool.map(row => ({ ...row, sets: [], parsed_set_bonuses: [], set_bonus: [] }));
        const control = await solveLexicographic(buildModel(withoutSet, query), highs);
        assert.strictEqual(control.status, "optimal");
        for (const stat of targets) assert.strictEqual(result.effective[stat], control.effective[stat]);
        if (!pair) {
          const blocked = await solveLexicographic(buildModel(pool, { ...query, race: race === "Human" ? "Warforged" : "Human" }), highs);
          assert.strictEqual(blocked.status, "infeasible");
        }
      }
    }
  }
});
