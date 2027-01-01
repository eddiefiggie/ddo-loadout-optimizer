"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("node:assert/strict");
const {atest} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const W = require("../web/wizard");
const D = require("../web/dataset");
const I = require("../web/import");
const {affixText} = require("../web/browse");
const {farmingPlan, farmingMarkdown} = require("../web/farming");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const env = solveEnv();
const names = ["Aussiredar's Gem", "Iskaryte's Gem", "Omaekrix's Gem", "Sventusk's Gem",
  "Thadargix's Gem", "Vuthesjing's Gem", "Pumpkin Head", "Skull Head", "Lump of Coal",
  "Lousy Chain Docent?", "Lousy Chainshirt", "Lucky Hat"];

atest("#1467 invalid priorities retire in active settings and never earn credit", async () => {
  const {dataset, highs, vocab} = await env;
  const invalid = ["None", "", "TBD"];
  for (const mlCap of [13, 36]) {
    const result = await solveLexicographic(buildModel(dataset.items, {targets: invalid, mlCap, race:"Human"}), highs);
    assert.equal(result.status, "optimal");
    for (const stat of invalid) assert.equal(result.effective[stat] ?? 0, 0);
  }
  for (const stat of invalid) {
    assert.ok(!vocab.suggestions.includes(stat) && !vocab.known.has(stat));
    assert.equal(W.resolvePriorityAdd(stat, vocab, []).ok, false);
    const bundle = W.applySavedBundle({affixes:[stat, "Strength"], floors:{[stat]:1}, caps:{[stat]:2}}, [], vocab, {});
    assert.deepEqual(bundle.priorities, ["Strength"]);
    assert.deepEqual(bundle.targetFloors, {});
    assert.deepEqual(bundle.targetCaps, {});
    assert.match(bundle.tierNotice, /placeholder/i);
    const saved = {priorities:[stat], declaredCredits:[{stat, value:1}], snapshot:{priorities:[stat]}};
    const cleaned = D.retireMetadataTargets(saved);
    assert.deepEqual(cleaned.changes.priorities, []);
    assert.deepEqual(cleaned.changes.declaredCredits, []);
    assert.deepEqual(saved.snapshot.priorities, [stat]);
    assert.deepEqual(D.migratePriorities([stat,"Strength"],vocab).priorities, ["Strength"]);
  }
  assert.equal(dataset.items.filter(x=>x.variant_id.startsWith("Leaves of the Forest (level ")).length,6);
  assert.ok(!dataset.items.some(x=>x.variant_id==="Leaves of the Forest"));
  assert.equal(dataset.items.find(x=>x.variant_id==="Club of the Holy Flame").location_quest, "None");
});

atest("#1467 preserve owned pins, routes and AC without anonymous checks", async () => {
  const {dataset, highs} = await env;
  for (const [idx, name] of names.entries()) {
    const owned = I.parseTroveCsv("Name,Quantity\n" + name + ",1");
    const pool = I.filterItemsToOwned(dataset.items, owned.ownedNames);
    assert.deepEqual(pool.map(x=>x.variant_id), [name]);
    const [v] = pool;
    const slot = v.slot === "Weapon" ? "Main Hand" : v.slot;
    const stat = idx < 9 ? "None" : "";
    const query = {mlCap:36, race:v.type==="Docents"?"Warforged":"Human", targets:[stat, "Armor Class"],
      slotConstraints:{[slot]:{type:"pin",variant_id:name}}};
    const current = await solveLexicographic(buildModel(pool,query),highs);
    const lucky = name === "Lucky Hat";
    if (!lucky) assert.match(current.reason, /Source verification pending/);
    const result = lucky ? current : await solveLexicographic(buildModel([historicalVariant(v)],query),highs);
    assert.equal(result.status,"optimal");
    assert.equal(result.chosen[0].variant.variant_id,name);
    assert.equal(result.effective[stat] ?? 0,0);
    assert.equal(v.eligible_affix_count, name==="Lousy Chainshirt"?1:0);
    if (name==="Lousy Chainshirt") assert.equal(result.effective["Armor Class"],4);
    assert.ok(!v.affixes.some(a=>a.name===stat));
    assert.match(affixText(v).join(" "), /placeholder/i);
    const plan=farmingPlan({snapshot:{chosen:result.chosen}});
    assert.equal(plan.sources.length, 1);
    assert.equal(plan.sources[0].name, v.location_quest);
    if (idx >= 9) {
      assert.equal(plan.sources[0].name, "Special event items");
      assert.equal(plan.sources[0].items[0].noDropSource, true);
      assert.match(farmingMarkdown(plan), /no known live drop source/i);
    }
    assert.ok(farmingMarkdown(plan).includes(name));
  }
});

atest("#1467 old inputs cannot score placeholders or overwrite historical snapshots", async () => {
  const store = require("../web/persist");
  const backup = require("../web/backup");
  const {highs} = await env;
  const slotConstraints = {Trinket:{type:"pin", variant_id:"Aussiredar's Gem"}};
  const inputs = {priorities:["None", "TBD", "", "Strength"], targetCaps:{None:1, Strength:4}, slotConstraints};
  const result = {status:"optimal", effective:{None:1}, chosen:[]};
  const saved = store.serializeCharacter("None", inputs, {query:{targets:inputs.priorities,slotConstraints}, result}, "12292026.6");
  const storage = {getItem(){return this.value;}, setItem(k,v){this.value=v;}};
  assert.ok(store.saveCharacter(saved,storage).ok);
  const restored = store.loadCharacter("None",storage);
  const imported = backup.parseBackup(JSON.stringify(backup.serializeAll({None:restored},{})));
  assert.ok(imported.ok);
  const record = imported.characters.None;
  const active = {...record.inputs,...D.retireMetadataTargets(record.inputs).changes};
  assert.deepEqual(active.priorities,["Strength"]);
  assert.deepEqual(active.targetCaps,{Strength:4});
  assert.deepEqual(active.slotConstraints,slotConstraints);
  assert.deepEqual(record.snapshot,saved.snapshot);
  assert.deepEqual(record.query.targets,inputs.priorities);
  for (const name of ["None", "TBD", "", " none "]) {
    const stale = {variant_id:"stale",slot:"Trinket",affixes:[{name,type:"Bool",value:1,eligible:true}]};
    const direct = await solveLexicographic({mlCap:36, targets:[name],
      worn:[{slot:"Trinket",cardinality:1,variants:[stale]}]},highs);
    assert.equal(direct.status,"optimal");
    assert.equal(direct.effective[name] ?? 0,0);
  }
});
