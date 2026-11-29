"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { buildPickerVocabulary, migratePriorities } = require("../web/dataset");
const { stripResult, migrateResult } = require("../web/persist");
const { farmingPlan } = require("../web/farming");
const { toPortableJSON } = require("../web/exporters");

test("LGS equipment guards and periodic healing retain recipe identity through solve and export", async () => {
  const { dataset, highs } = await solveEnv();
  const pool = dataset.legendary_green_steel;
  const vocab = buildPickerVocabulary(dataset);
  const old = ". Only the highest value of each Autoheal type applies";
  assert(!vocab.suggestions.includes(old));
  assert.deepStrictEqual(migratePriorities([old], vocab).priorities, ["Positive Autoheal"]);
  const belt = dataset.items.find(i => i.variant_id === "Legendary Green Steel Belt");
  const bracers = dataset.items.find(i => i.variant_id === "Legendary Green Steel Bracers");
  async function solve(hosts, targets, blocklist = []) {
    const slotConstraints = Object.fromEntries(hosts.map(i => [i.slot, { type:"pin", variant_id:i.variant_id }]));
    const m = buildModel(hosts, { targets, mlCap: 34, slotConstraints, blocklist, craftingRung:"everything" },
      [], [], [], [], {}, pool);
    const r = await solveLexicographic(m, highs);
    assert.equal(r.status, "optimal");
    return r;
  }
  const guards = ["Lightning Guard", "Acid Guard", "Fire Guard", "Ice Guard", "Evil Guard", "Good Guard"];
  for (const tier of [1, 2, 3]) {
    const onlyTier = { ...belt, legendary_green_steel_tiers: belt.legendary_green_steel_tiers.filter(t => t.tier === tier) };
    for (const stat of ["Lightning", "Acid", "Fire", "Ice", "Void", "Healing"].map(s => s + " Intensity")) {
      const result = await solve([onlyTier], [stat]);
      const affix = result.lgsPlaced[0].affixes[0];
      assert.equal(affix.unit, "pct");
      assert.equal(result.effective[stat], [20, 10, 5][tier-1]);
      assert(require("../web/projection").affixLabel(affix).includes(affix.value + "%"));
      const key = "craft:legendary_green_steel:" + tier + "|:" + stat;
      assert.equal((await solve([onlyTier], [stat], [key])).effective[stat], 0);
    }
    for (const [primary, skill] of [["False Life", "Balance"], ["False Life", "Concentration"],
      ["False Life", "Jump"], ["Wizardry", "Use Magic Device"], ["Wizardry", "Spot"], ["Wizardry", "Spellcraft"]]) {
      const result = await solve([onlyTier], [primary, skill]);
      const expectedPrimary = primary === "False Life" ? [28,28,14] : [151,151,75];
      assert.equal(result.effective[primary], expectedPrimary[tier-1]);
      assert.equal(result.effective[skill], (skill === "Use Magic Device" ? [6,3,1] : [22,11,6])[tier-1]);
    }
    if (tier < 3) {
      const pair = tier === 1 ? ["Blindness Immunity", "Proof Against Disease"] : ["Immunity to Fear", "Proof Against Poison"];
      const result = await solve([onlyTier], pair);
      assert.equal(result.effective[pair[0]], 1);
      assert.equal(result.effective[pair[1]], 4);
    }
    {
      for (const stat of ["Fortitude Save", "Reflex Save", "Will Save", "Acid Resistance",
                          "Cold Resistance", "Electric Resistance", "Fire Resistance"]) {
        const save = stat.endsWith(" Save");
        const expected = tier === 1 ? (save ? 13 : 50) : tier === 2 ? (save ? 7 : 25) : (save ? 2 : 17);
        const result = await solve([onlyTier], [stat]);
        assert.equal(result.effective[stat], expected);
        assert.equal(result.lgsPlaced[0].affixes[0].bonus_type,
          tier === 1 ? (save ? "Resistance" : "Enhancement") : tier === 2 ? "Insight" : (save ? "Quality" : "Competence"));
      }
    }
    for (const stat of [...guards, "Positive Autoheal"]) {
      const healing = stat === "Positive Autoheal";
      const value = healing ? [16, 8, 4][tier-1] : 1;
      const r = await solve([onlyTier], [stat]);
      assert.equal(r.effective[stat], value);
      const pick = r.lgsPlaced[0];
      assert.equal(pick.tier, tier);
      const detail = pick.effect_detail;
      assert(detail.includes(healing ? value + " HP every 10 seconds" : [10, 14, 15][tier-1] + "d6"));
      const snapshot = migrateResult(JSON.parse(JSON.stringify(stripResult(r))));
      const rec = { name:"LGS", inputs:{}, snapshot };
      assert(farmingPlan(rec).crafts.some(c => c.label.includes(detail)));
      assert(JSON.stringify(toPortableJSON(rec).resolved.loadout).includes(detail));
      if (healing) {
        assert.equal(pick.affixes[0].value, [128,64,32][tier-1]);
        const key = 'craft:legendary_green_steel:' + tier + '|' + old + ':Unconsciousness Range';
        assert.equal((await solve([onlyTier], [stat], [key])).effective[stat], 0);
      }
    }
  }
  for (const [stat, expected] of [["Void Intensity",35],["Positive Autoheal",16],["Evil Guard",1]]) {
    assert.equal((await solve([belt, bracers], [stat])).effective[stat], expected);
  }
  const legacy = {lgsPlaced:[{item:belt.variant_id, tier:1, stat:old, value:16}]};
  assert.deepStrictEqual(migrateResult(JSON.parse(JSON.stringify(legacy))).lgsPlaced, legacy.lgsPlaced);
});
