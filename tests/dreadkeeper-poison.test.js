"use strict";
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { atest, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden.js");
const { buildModel } = require("../web/model.js");
const { solveLexicographic } = require("../web/solver.js");

(async () => {
  const { dataset, highs } = await solveEnv();
  await atest("All eight caster set rosters match the independently observed category paths", () => {
    const receipt = fs.readFileSync(path.join(__dirname, "../docs/wiki-evidence/eight-caster-sets.md"), "utf8");
    const rows = receipt.split("\n").filter(line => line.includes("](https://ddowiki.com/index.php?oldid="));
    assert.strictEqual(rows.length, 8);
    for (const row of rows) {
      const [, name, , paths] = row.split("|").map(field => field.trim());
      const members = dataset.items.filter(v => (v.sets || []).includes(name));
      assert.deepStrictEqual(members.map(v => v.wiki_url.split("/page/Item:")[1]).sort(), paths.split("; ").sort());
      for (const member of members) {
        const tier = member.parsed_set_bonuses.find(t => t.set === name);
        assert.strictEqual(tier.pieces_required, 3);
        assert.ok(tier.wiki_url.endsWith("oldid=730838"));
      }
    }
  });
  for (const [prefix, power, lore, bracersLore] of [["", 25, 5, 15], ["Legendary ", 30, 6, 21]]) {
    const ids = ["Robes of the Dreadkeeper", "Necromancer's Bracers", "Skin-tight Gloves"];
    const members = ids.map(name => dataset.items.find(v => v.variant_id === prefix + name));
    for (const [count, overlap] of [[2, false], [3, false], [3, true]]) {
      await atest(prefix + "Dreadkeeper Poison, pieces=" + count + ", overlap=" + overlap, async () => {
        const pool = members.slice(0, count);
        const targets = ["Poison Spell Power", "Poison Lore"];
        const values = [power, lore];
        const declaredCredits = {};
        if (overlap) {
          for (const [i, stat] of targets.entries()) {
            declaredCredits[stat + "||Artifact"] = { stat, bonus_type: "Artifact", value: values[i] + 1 };
          }
        }
        const slotConstraints = Object.fromEntries(pool.map(v => [v.slot, { type: "pin", variant_id: v.variant_id }]));
        const result = await solveLexicographic(buildModel(pool, { mlCap: 36, targets, declaredCredits, slotConstraints }), highs);
        assert.strictEqual(result.status, "optimal");
        for (const [i, stat] of targets.entries()) {
          const equipment = stat === "Poison Lore" ? bracersLore : 0;
          const artifact = count === 2 ? 0 : values[i] + Number(overlap);
          assert.strictEqual(result.perTarget[stat], equipment + artifact);
          const bonuses = (result.breakdown[stat] || []).filter(a => a.sourceKind === "set");
          assert.deepStrictEqual(bonuses.map(a => [a.bonus_type, a.value]), count === 3 && !overlap ? [["Artifact", values[i]]] : []);
        }
      });
    }
  }
})().catch(error => fail("Dreadkeeper set regression", error));
