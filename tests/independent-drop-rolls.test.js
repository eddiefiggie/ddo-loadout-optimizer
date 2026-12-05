const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");
const { stripResult } = require("../web/persist");
const { equippedEntries, prescriptions } = require("../web/farming");
const { toMarkdown } = require("../web/exporters");

atest("verified Shadowfell, Dun'Robar and Changestone physical outcomes", async () => {
  const { dataset, highs } = await solveEnv();
  const hosts = new Set();
  async function solve(id, targets, affixes = []) {
    const h = dataset.items.find(i => i.variant_id === id);
    hosts.add(id);
    const variant = {...h, affixes, scaling: [], parsed_set_bonuses: [], set_bonus: []};
    const result = await solveLexicographic({targets, mlCap: 36,
      worn: [{slot: h.slot, cardinality: 1, variants: [variant]}]}, highs);
    assert.equal(result.status, "optimal", id);
    return result;
  }
  function checkReport(result, labels) {
    const snapshot = JSON.parse(JSON.stringify(stripResult(result)));
    const rec = {inputs: {}, name: "Confirmed drops", snapshot};
    assert.deepStrictEqual(snapshot.rollPlaced, result.rollPlaced);
    const farm = equippedEntries(snapshot);
    assert.equal(farm.length, 1);
    assert.equal(farm[0].copies, 1);
    const markdown = toMarkdown(rec);
    for (const label of labels) {
      assert(farm[0].item.includes(label), label);
      assert(markdown.includes(label), label);
    }
    assert(!prescriptions(rec).crafts.some(c => c.family === "roll"));
  }
  for (const [family, levels] of [["Master's Riposte", [26, 27, 28]], ["Prison Break", [25, 26, 27]]]) {
    for (const ml of levels) {
      const r = await solve(family + " (level " + ml + ")", ["Nothing"]);
      assert.equal(r.effective.Nothing || 0, 0);
      assert.equal(r.rollPlaced.length, 0);
      assert(!equippedEntries(r).some(e => e.item.includes("Nothing")));
    }
  }
  for (const ml of [17, 18, 19, 26, 27, 28]) {
    const id = "Magistrate's Scepter (level " + ml + ")";
    const save = ml < 20 ? 2 : 4;
    const r = await solve(id, ["Will Save"]);
    assert.equal(r.effective["Will Save"], save);
    assert.equal(r.rollPlaced.length, 1);
    assert.deepStrictEqual(r.rollPlaced[0].affixes.map(a => [a.stat, a.bonus_type, a.value]),
      [["Armor Class", "Insight", ml < 20 ? 3 : 4], ...["Fortitude Save", "Reflex Save", "Will Save"].map(s => [s,"Insight",save])]);
    checkReport(r, ["Riposte", "Armor Class", "Fortitude Save", "Reflex Save", "Will Save", (ml < 20 ? 5 : 8) + "d4 retaliation when missed"]);
    const overlap = await solve(id, ["Reflex Save", "Will Save", "Doublestrike"],
      [{name: "Will Save", type: "Insight", value: 9, unit: "flat", eligible: true}]);
    assert.equal(overlap.effective["Will Save"], 9);
    assert.equal(overlap.effective.Doublestrike || 0, 0);
  }
  const seal = await solve("Seal of House Dun'Robar", ["Strength","Constitution","Stunning","Shatter"]);
  assert.deepStrictEqual(seal.rollPlaced.map(r => r.stat).sort(), ["Strength","Stunning"]);
  assert.equal(seal.effective.Strength, 7);
  assert.equal(seal.effective.Stunning, 10);
  checkReport(seal, ["Strength","Stunning"]);
  const stone = await solve("The Changestone", ["Strength","Wisdom","Doublestrike","Doubleshot","Deadly"]);
  assert.equal(stone.rollPlaced.length, 4);
  assert.equal(stone.effective.Strength, 13);
  assert.equal(stone.effective.Doublestrike, 15);
  assert.equal(stone.effective.Deadly, 16);
  checkReport(stone, ["Strength","Doublestrike","Deadly"]);
  const accuracy = await solve("The Changestone", ["Accuracy"]);
  assert.equal(accuracy.effective.Accuracy, 31);
  checkReport(accuracy, ["Competence","Insight"]);
  assert.equal(hosts.size, 14);
});

atest("confirmed physical outcomes coexist only within their printed menus", async () => {
  const { dataset, highs } = await solveEnv();
  async function roll(name, targets) {
    const host = dataset.items.find(i => i.variant_id === name);
    const r = await solveLexicographic({targets, mlCap: 36, worn: [{slot: host.slot,
      cardinality: 1, variants: [host]}]}, highs);
    assert.equal(r.status, "optimal");
    return r;
  }
  for (const proc of ["Fiery Detonation", "Radiance (enchantment)"]) {
    const r = await roll("Star of Day", [proc, "Disruption", "Radiance"]);
    assert.equal(r.effective[proc], 1);
    assert.equal(r.effective.Disruption, 1);
    assert.equal(r.effective.Radiance || 0, 0);
    assert.equal(r.rollPlaced.length, 2);
  }
  const stone = await roll("The Changestone", ["Sneak Attack Damage", "Movement Speed", "Seeker"]);
  for (const [stat, value] of Object.entries({"Sneak Attack Damage":17, "Movement Speed":30}))
    assert.equal(stone.effective[stat], value);
  assert.equal(stone.effective.Seeker || 0, 0);
  const speed = stone.rollPlaced.find(o => o.name === "Speed");
  assert.deepStrictEqual(speed.affixes.map(a => a.value), [30, 15, 15]);
  for (const ml of [25, 26, 27]) {
    const name = "Fell Shiv (level " + ml + ")";
    for (const tactic of ["Stunning", "Shatter", "Vertigo"]) {
      const r = await roll(name, [tactic, "Weakening", "Enfeebling", "Doublestrike"]);
      assert.equal(r.effective[tactic], 10);
      assert.equal(r.effective.Weakening, 1);
      assert.equal(r.effective.Enfeebling, 1);
      assert.equal(r.effective.Doublestrike, 6);
      assert.equal(r.rollPlaced.length, 2);
    }
    const tendon = await roll(name, ["Tendon Slice (on hit)", "Doublestrike", "Tendon Slice Proc Chance"]);
    assert(tendon.rollPlaced.some(o => o.stat === "Tendon Slice (on hit)"));
    assert.equal(tendon.effective["Tendon Slice (on hit)"], 1);
    assert.equal(tendon.effective["Tendon Slice Proc Chance"] || 0, 0);
    assert.equal(tendon.effective.Doublestrike, 6);
    const r = await roll(name, ["Doublestrike", "Stunning", "Shatter", "Ghostbane", "Debilitating"]);
    assert.equal(r.effective.Doublestrike, 6);
    assert.equal(r.effective.Stunning, 10);
    assert.equal(r.effective.Shatter || 0, 0);
    assert.equal(r.effective.Ghostbane || 0, 0);
    assert.equal(r.effective.Debilitating, 1);
    assert.equal(r.rollPlaced.length, 2);
  }
});

atest("unpinned physical rolls survive a competitor offering the same components separately", async () => {
  const {buildModel} = require("../web/model");
  const {dataset, highs} = await solveEnv();
  const cases = [
    ["Star of Day", ["Fiery Detonation","Disruption"], 2],
    ["The Changestone", ["Strength","Doublestrike","Seeker","Movement Speed"], 4],
    ...[25,26,27].map(ml => ["Fell Shiv (level " + ml + ")", ["Stunning","Weakening","Enfeebling","Doublestrike"], 2]),
  ];
  for (const [id, targets, count] of cases) {
    const host = dataset.items.find(h => h.variant_id === id);
    // Same type, level and sockets. Extra fixed AC makes the decoy look better
    // to an item-only filter; its single menu cannot deliver the combinations.
    const decoy = {...host, variant_id:"Single-menu control", source_item:"Single-menu control",
      affixes:[...host.affixes,{name:"Armor Class",type:"Insight",value:9,unit:"flat",eligible:true}],
      roll_groups:[{source:"roll",raw:"Single menu",options:host.roll_groups.flatMap(
        g=>g.options.flatMap(o=>o.affixes || [o]))}]};
    const model = buildModel([decoy,host],{mlCap:36,style:"one-hand",weaponTypes:[host.type],
      targets:[...targets,"Armor Class"]});
    const r = await solveLexicographic(model, highs);
    assert.equal(r.status,"optimal",id);
    assert(r.chosen.some(c=>c.variant.variant_id===id),id);
    assert(!r.chosen.some(c=>c.variant.variant_id===decoy.variant_id),id);
    const snapshot = JSON.parse(JSON.stringify(stripResult(r)));
    assert.equal(snapshot.rollPlaced.length,count,id);
    const md = toMarkdown({inputs:{},snapshot});
    for (const o of snapshot.rollPlaced) assert(md.includes((o.name || o.stat).split(" (")[0]),id);
    if (id.startsWith("Fell Shiv")) {
      assert.equal(r.effective.Stunning,10);
      assert.equal(r.effective.Weakening,1);
      assert.equal(r.effective.Enfeebling,1);
      assert.equal(r.effective.Doublestrike,6);
    } else {
      for (const target of targets) assert(r.effective[target] > 0,target);
    }
  }
});
