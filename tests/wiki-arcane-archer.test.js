"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {solveLexicographic} = require("../web/solver");

test("Arcane Archer belongs to the two Gilvaenor items and stacks with Enhancement alacrity", async () => {
  const {dataset, highs} = await solveEnv();
  const members = dataset.items.filter(v => v.set_bonus.some(t => t.set === "Arcane Archer"));
  assert.deepStrictEqual(members.map(v => v.variant_id).sort(), ["Gilvaenor's Necklace", "Gilvaenor's Ring"]);
  for (const member of members) {
    const tier = member.parsed_set_bonuses.find(t => t.set === "Arcane Archer");
    assert(tier.wiki_url.includes("oldid=631085"));
    assert.strictEqual(tier.pieces_required, 2);
  }
  const boots = dataset.items.find(v => v.variant_id === "Blackfeather Boots");
  for (const [items, expected] of [[[members[0], boots],15], [[members[1], boots],15], [members,10], [[...members, boots],25]]) {
    const r = await solveLexicographic({worn:items.map(v => ({slot:v.slot,cardinality:1,variants:[v]})),
      targets:["Ranged Alacrity"],mlCap:36}, highs);
    assert.strictEqual(r.status, "optimal");
    assert.strictEqual(r.effective["Ranged Alacrity"],expected);
  }
});
