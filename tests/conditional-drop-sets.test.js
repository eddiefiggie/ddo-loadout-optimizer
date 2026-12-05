const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { stripResult } = require("../web/persist");
const { equippedEntries } = require("../web/farming");
const { toMarkdown, mdEsc } = require("../web/exporters");

atest("conditional roll identities and descriptions survive one physical selection", async () => {
  const {dataset, highs, vocab} = await solveEnv();
  const hosts = dataset.items.filter(h => h.roll_groups?.some(g => g.options.some(o => o.choice_name)));
  let count = 0;
  const shivHosts = [];
  for (const h of hosts) {
    const group = h.roll_groups.find(g => g.options.some(o => o.choice_name));
    for (const opt of group.options.filter(o => o.choice_name)) {
      if ([25, 26, 27].some(ml => h.variant_id === `Fell Shiv (level ${ml})`)) {
        assert.equal(opt.stat, "Tendon Slice (on hit)");
        shivHosts.push(h.variant_id);
      } else {
        count++;
      }
      assert(vocab.suggestions.includes(opt.stat));
      assert(vocab.presence.has(opt.stat));
      assert(!vocab.magnitude.has(opt.stat));
      const targets = [opt.stat, opt.choice_name, "Tendon Slice Proc Chance"];
      const variant = {...h, affixes:[], scaling:[], set_bonus:[], parsed_set_bonuses:[]};
      const r = await solveLexicographic({targets, mlCap:36, worn:[{slot:h.slot, cardinality:1, variants:[variant]}]}, highs);
      assert.equal(r.status, "optimal");
      assert.equal(r.effective[opt.stat], 1);
      assert.equal(r.effective[opt.choice_name] || 0, 0);
      assert.equal(r.effective["Tendon Slice Proc Chance"] || 0, 0);
      const snap = JSON.parse(JSON.stringify(stripResult(r)));
      assert.equal(snap.rollPlaced.length, 1);
      assert.equal(snap.rollPlaced[0].choice_name, opt.choice_name);
      assert(equippedEntries(snap)[0].item.includes(opt.effect_detail), opt.choice_name);
      assert(toMarkdown({inputs:{},snapshot:snap}).includes(mdEsc(opt.effect_detail)), opt.choice_name);
    }
  }
  assert.equal(count, 32);
  assert.deepStrictEqual(shivHosts.sort(), [25, 26, 27].map(ml => `Fell Shiv (level ${ml})`));
  const proc = "Tendon Slice (on hit)";
  const two = ["Drow Dagger of the Weapon Master", "Seal of House Dun'Robar"].map(id => dataset.items.find(h => h.variant_id === id));
  const targets = [proc, "Tendon Slice", "Tendon Slice Proc Chance"];
  const worn = two.map(h => ({slot:h.slot, cardinality:1, variants:[h]}));
  const r = await solveLexicographic({targets, mlCap:36, worn}, highs);
  assert.equal(r.effective[proc], 1);
  assert.equal(r.rollPlaced.filter(o => o.stat === proc).length, 1);
  assert.equal(r.effective["Tendon Slice"] || 0, 0);
  const irrelevant = await solveLexicographic({targets:["Wisdom"], mlCap:36, worn},highs);
  assert(!irrelevant.rollPlaced.some(o => o.stat === proc));
});

atest("Siren and Vulkoor activation respects pieces, shield eligibility and disclosure", async () => {
  const {dataset, highs} = await solveEnv();
  const item = id => dataset.items.find(i => i.variant_id === id);
  const members = set => dataset.items.filter(i => i.sets?.includes(set));
  const targets = ["Armor Class", "Armor Class (%)", "Fortitude Save", "Melee Power"];
  async function solve(pool, extra = {}) {
    const slotConstraints = Object.fromEntries(pool.map(h=>[h.slot,{type:"pin",variant_id:h.variant_id}]));
    const model = buildModel(pool,{targets,mlCap:36,offHand:["Small shields","Orbs"],slotConstraints,...extra});
    const r = await solveLexicographic(model,highs);
    assert.equal(r.status,"optimal");
    return r;
  }
  const shield = item("Battleworn Shield");
  const orb = dataset.items.find(i=>i.type === "Orbs");
  for (const tier of ["Epic","Legendary"]) {
    const set = tier + " Siren's Ward";
    const [first,second] = members(set);
    for (const offhand of [[],[orb],[shield]]) {
      const a = await solve([first,...offhand]);
      const b = await solve([first,second,...offhand]);
      assert.equal(b.effective["Armor Class"] - a.effective["Armor Class"], offhand.includes(shield) ? 3 : 0);
      assert.equal(b.effective["Armor Class (%)"], tier === "Epic" ? 10 : 15);
      assert.equal(b.effective["Fortitude Save"] - a.effective["Fortitude Save"], 3);
    }
    const stronger = {...shield, affixes:[...shield.affixes, {name:"Armor Class",type:"Artifact",value:7,unit:"flat",eligible:true}]};
    const both = await solve([first,second,stronger]);
    const one = await solve([first,stronger]);
    assert.equal(both.effective["Armor Class"], one.effective["Armor Class"]);
    const gem = item(tier + " Gem of Many Facets");
    const r = await solve([first,gem,shield],{pinnedSets:[set]});
    assert(r.jokerPlaced.some(o=>o.set===set));
    assert(r.breakdown["Armor Class"].some(a => a.value === 3 && a.sourceKind === "set"));
  }
  for (const prefix of ["","Epic ","Legendary "]) {
    const set = prefix + "Vulkoor's Cunning";
    const [first,second] = members(set);
    for (const [pool,active] of [[[first],false],[[first,second],true],[[first,item(prefix+"Gem of Many Facets")],true]]) {
      const r = await solve(pool,active ? {pinnedSets:[set]} : {});
      const snapshot = JSON.parse(JSON.stringify(stripResult(r)));
      assert.equal(toMarkdown({inputs:{},snapshot}).includes("On vorpal: applies Vulkoorim Constitution Poison."), active);
      assert.equal(r.effective["Vulkoorim Constitution Poison"] || 0,0);
    }
  }
});
