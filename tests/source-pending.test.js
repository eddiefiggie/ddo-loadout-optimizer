"use strict";
const assert = require("node:assert/strict");
const {atest} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel, eligible, pinConflict, slotReachabilityReport} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {filterVariants} = require("../web/browse");
const W = require("../web/wizard");
const store = require("../web/persist");
const env = solveEnv();

atest("#911 exact pending variants remain browsable outside the verified and eligible pools", async () => {
  const {dataset} = await env;
  const held = dataset.items.filter(v => v.source_pending);
  assert.equal(held.length, 225);
  assert.equal(held.flatMap(v => v.source_pending).length, 242);
  assert.equal(filterVariants(dataset.items, {verification:"pending"}).length, 225);
  assert.equal(filterVariants(held, {verification:"verified"}).length, 0);
  assert.equal(eligible(held, {mlCap:36, includeArtifact:true}).length, 0);
  for (const id of ["Lucky Hat", "Broken Music Box", "Coronach (historic)",
    "Enchanted Chocolates by Fabiano & Zelda", "Legendary Conduit of the Soul", "Wallwatch Circlet"]) {
    const v = dataset.items.find(i => i.variant_id === id);
    assert(!v.source_pending);
    assert.equal(pinConflict(v, {mlCap:36}), null);
  }
  assert.deepEqual(held.find(v => v.variant_id === "Epic Bow of the Elements (Air)").source_pending,
    ["1847/0", "1848/0"]);
});

atest("#911 a pending saved ring blocks the solve instead of losing either pin", async () => {
  const {dataset, highs} = await env;
  const held = dataset.items.find(v => v.variant_id === "Epic Sacred Band");
  const other = dataset.items.find(v => v.slot === "Ring" && !v.source_pending && !pinConflict(v, {mlCap:36}));
  const ids = [other.variant_id, held.variant_id];
  const query = {mlCap:36, targets:["Wisdom"], slotConstraints:{Ring:{type:"pin",variant_ids:ids}}};
  const storage = {getItem(){return this.value;}, setItem(k,v){this.value=v;}};
  const inputs = {priorities:query.targets, slotConstraints:query.slotConstraints};
  assert(store.saveCharacter(store.serializeCharacter("test", inputs, {query}), storage).ok);
  const saved = store.loadCharacter("test",storage);
  const lookup = id => dataset.items.find(v => v.variant_id === id);
  assert.match(pinConflict(held, query), /Source verification pending/);
  assert.deepEqual(W.reconcilePinLegality(saved.query.slotConstraints,lookup,saved.query,()=>2), []);
  assert.deepEqual(saved.query.slotConstraints.Ring.variant_ids, ids);
  const result = await solveLexicographic(buildModel([held,other],saved.query),highs);
  assert.equal(result.status, "infeasible");
  assert.match(result.reason, /Source verification pending.*Epic Sacred Band/);
  assert.deepEqual(store.loadCharacter("test",storage).inputs.slotConstraints,query.slotConstraints);
});

atest("#911 a suspended member cannot complete a set or open a route, including owned-only", async () => {
  const {dataset, highs} = await env;
  const slice = dataset.items.find(v => v.variant_id === "Slice");
  const dice = dataset.items.find(v => v.variant_id === "Dice");
  const name = "Slice 'n Dice";
  const query = {mlCap:28, targets:["Seeker"], style:"one-hand", twoWeaponFighting:true,
    weaponTypes:["Daggers"], offHandWeapons:["Daggers"], pinnedSets:[name], ownedMode:true};
  assert.equal(W.ownedPoolAdmits(dice, () => true, new Set(["Dice"]), true), false);
  assert.deepEqual(W.applyPin({}, dice, () => 1), {});
  const model = buildModel([slice,dice], query);
  assert.equal(model.setPinReport[0].verdict, "unreachable");
  assert.ok(!model.worn.some(s => s.variants.some(v => v.source_pending)));
  const result = await solveLexicographic(model, highs);
  assert.equal(result.status, "optimal");
  assert.deepEqual(result.chosen.map(c => c.variant.variant_id), ["Slice"]);
  assert.equal(result.effective.Seeker, 3);
  assert.deepEqual(slotReachabilityReport("Deception", [dice], query),
    {open:[], closedByFilters:[], anyCatalogRoute:false, sourcePending:true});
  const report = slotReachabilityReport("Turning", dataset.items, query);
  assert.match(require("../web/projection").slotReachabilitySummary("Turning", report), /Source verification pending/);
  const notice = require("../web/results").zeroSourceNotice({targets:["Turning"]}, result, model, dataset);
  assert.match(notice, /awaiting source verification/);
  assert.doesNotMatch(notice, /widening/);
});
