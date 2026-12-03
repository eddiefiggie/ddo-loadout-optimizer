"use strict";
const assert = require("node:assert/strict");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const Overrides = require("../web/overrides");
const entries = require("../data/seed/compendium/cannith_challenge_tiers.json").items;

test("verified worn bonuses rank on pinned hosts and use the strongest same-type source", async () => {
  const {dataset, highs} = await solveEnv();
  for (const [id, entry] of Object.entries(entries)) {
    if (!entry.direct_final) continue;
    const host = dataset.items.find(i => i.variant_id === id);
    const targets = [...new Set(entry.direct_final.map(a => a.name))];
    const pin = item => ({type: "pin", variant_id: item.variant_id});
    for (const offset of [null, -1, 1]) {
      const pool = [host], slots = {[host.slot]: pin(host)};
      const expected = {};
      const affixes = [];
      for (const name of targets) {
        const grants = host.affixes.filter(a => a.name === name);
        const checked = entry.direct_final.find(a => a.name === name);
        const typed = grants.filter(a => a.type === checked.type);
        assert.equal(typed.length, 1, id + " " + name);
        assert.equal(typed[0].value, checked.value);
        if (checked.via) {
          assert.equal(typed[0].via, checked.via);
          assert.equal(Overrides.isEligible(typed[0], host), false);
        }
        const other = grants.filter(a => a.type !== checked.type).reduce((s,a) => s+a.value, 0);
        expected[name] = other + checked.value;
        if (offset !== null && checked.type !== "Bool") {
          const value = Math.max(0, checked.value + offset);
          affixes.push({name, type: checked.type, value, eligible:true});
          expected[name] = other + Math.max(value, checked.value);
        }
      }
      if (affixes.length) {
        const overlap = {...host, source_item:"Overlap control", variant_id:"Overlap control", slot:"Necklace", affixes};
        pool.push(overlap);
        slots.Necklace = pin(overlap);
      }
      const r = await solveLexicographic(buildModel(pool,{mlCap:36,targets,slotConstraints:slots}),highs);
      assert.equal(r.status,"optimal");
      assert.equal(r.chosen.length,pool.length);
      for (const name of targets) assert.equal(r.effective[name],expected[name],id+" "+name);
    }
  }
});
