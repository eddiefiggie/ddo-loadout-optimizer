"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {solveLexicographic} = require("../web/solver");

test("Dragontouched Sovereign choices share one slot and grant only attained thresholds", async () => {
  const {dataset, highs} = await solveEnv();
  const sets = [["Glacial Assault", "Glaciation"], ["Lorikk's Champion", "Devotion"]];
  const hosts = dataset.items.filter(i => i.set_membership_slot?.station === "Dragontouched Sovereign Altar");
  assert.deepStrictEqual(hosts.map(v => v.variant_id).sort(),
    ["Breastplate", "Docent", "Leather Armor", "Plate Armor", "Shroud", "Vestments"].map(s => "Dragontouched " + s));
  const members = name => dataset.items.filter(i => i.set_bonus.some(t => t.set === name));
  const solve = (items, targets, defs) => solveLexicographic({
    worn: items.map(i => ({slot:i.slot, cardinality:1, variants:[i]})),
    mlCap:36, targets, membershipSetDefs:defs
  }, highs);
  const grant = (r, target) => (r.breakdown[target] || []).filter(a => a.sourceKind === "set").map(a => a.value);
  for (const host of hosts) {
    assert.deepStrictEqual(host.set_membership_slot.pool, sets.map(s => s[0]));
    for (const [name, target] of sets) {
      const pair = members(name);
      assert.strictEqual(pair.length, 2);
      for (const [gear, defs, expected] of [
        [[host],dataset.membership_set_defs,[]],
        [[host,pair[0]],dataset.membership_set_defs,[72]],
        [[...pair,host],{},[72]],
        [[...pair,host],dataset.membership_set_defs,[78]]
      ]) assert.deepStrictEqual(grant(await solve(gear,[target],defs),target), expected);
    }
  }
  const both = await solve([hosts[0],...sets.flatMap(([name]) => members(name))],
    ["Glaciation","Devotion"], dataset.membership_set_defs);
  assert.deepStrictEqual(grant(both,"Glaciation"),[78]);
  assert.deepStrictEqual(grant(both,"Devotion"),[72]);
  assert.strictEqual(both.membershipPlaced.length,1);
  assert.strictEqual(both.membershipPlaced[0].station,"Dragontouched Sovereign Altar");
  const overlapping = {...hosts[0], affixes:[...hosts[0].affixes,
    {name:"Glaciation",type:"Equipment",value:85,eligible:true,unit:"flat"}]};
  const overlap = await solve([...members("Glacial Assault"),overlapping],["Glaciation"],dataset.membership_set_defs);
  assert.strictEqual(overlap.effective.Glaciation,85);
  const pair = members("Mechanic");
  assert.deepStrictEqual(pair.map(i=>i.variant_id).sort(),["Mechanic's Belt","Ring of Deftness"]);
  const skills = ["Open Lock","Disable Device","Balance","Hide","Move Silently","Tumble"];
  const one = await solve([pair[0]],skills,{});
  const two = await solve(pair,skills,{});
  for (const skill of skills) {
    assert.deepStrictEqual(grant(one,skill),[]);
    const actual = (two.breakdown[skill] || []).filter(a => a.sourceKind === "set")
      .map(a => [a.bonus_type,a.value]).sort();
    const expected = skill === "Open Lock" ? [["Competence",15],["Exceptional",2]] :
      skill === "Disable Device" ? [["Competence",15]] : [["Exceptional",2]];
    assert.deepStrictEqual(actual,expected);
  }
});
