"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {buildModel} = require("../web/model");
const {solveLexicographic} = require("../web/solver");
const {affixText} = require("../web/browse");
const {equippedBody} = require("../web/results");
const {ownedPoolAdmits, resolvePriorityAdd} = require("../web/wizard");
const store = require("../web/persist");

test("Null retains one identity and scores only inscriptions active in its equipped hand", async () => {
  const {dataset, vocab, highs} = await solveEnv();
  const name = "Null, the Darkness Without";
  const host = dataset.items.find(i => i.variant_id === name);
  const rapier = dataset.items.find(i => i.variant_id === "+1 Starter Rapier");
  const targets = ["Void Lore", "Healing Lore", "Necromancy Focus", "Nullification", "Devotion",
    "Universal Spell Power", "Efficient Metamagic - Empower Healing"];
  const browse = affixText(host).join("\n");
  for (const label of ["Main hand: Void Lore", "Off hand: Healing Lore", "Either hand: Universal Spell Power",
    "Off hand: Empower Healing II", "Installed jewels are outside this model"]) assert.ok(browse.includes(label), label);
  assert.ok(resolvePriorityAdd("Healing Lore", vocab, []).ok);
  for (const off of [false, true]) {
    const hand = off ? "Off Hand" : "Main Hand";
    const pin = id => ({type: "pin", variant_id: id});
    const slots = {"Main Hand": pin(off ? rapier.variant_id : name)};
    if (off) slots[hand] = pin(name);
    const ownedNames = new Set(off ? [name, rapier.source_item] : [name]);
    const pool = [host, rapier].filter(v => ownedPoolAdmits(v, x => ownedNames.has(x.source_item), new Set(), false));
    assert.strictEqual(pool.filter(v => v.variant_id === name).length, 1);
    const storage = {getItem(k) { return this[k] || null; }, setItem(k,v) { this[k] = v; }};
    store.saveCharacter(store.serializeCharacter("test", {slotConstraints: slots, ownedNames, pool: "owned"},
      null, "test"), storage);
    const restored = store.loadCharacter("test", storage).inputs.slotConstraints;
    assert.deepStrictEqual(restored, slots);
    const model = buildModel(pool, {mlCap: 28, targets, style: "one-hand", twoWeaponFighting: off,
      weaponTypes: [off ? rapier.type : host.type], offHandWeapons: off ? [host.type] : [], slotConstraints: restored});
    const result = await solveLexicographic(model, highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(targets.map(t => result.effective[t]), off ? [0,21,0,28,245,28,0] : [21,0,3,245,28,28,0]);
    const active = off ? "Healing Lore" : "Void Lore", inactive = off ? "Void Lore" : "Healing Lore";
    assert.strictEqual(result.breakdown[active][0].slot, hand);
    const pick = result.chosen.find(c => c.variant.variant_id === name);
    const card = equippedBody(pick.variant, -1, null, new Map());
    assert.ok(card.includes(active) && !card.includes(inactive));
    assert.strictEqual(card.includes("Empower Healing II"), off);
    assert.ok(card.includes("Installed jewels are outside this model"));
  }
  // A weaker rival would be incorrectly pruned if Null's off-hand lore counted in main hand.
  const rival = {...rapier, affixes: [{name: "Healing Lore", type: "Equipment", value: 1, unit: "pct"}]};
  const competition = buildModel([host, rival], {mlCap: 28, style: "one-hand",
    weaponTypes: [host.type, rival.type], targets: ["Healing Lore"]});
  const result = await solveLexicographic(competition, highs);
  assert.strictEqual(result.effective["Healing Lore"], 1);
  assert.strictEqual(result.breakdown["Healing Lore"][0].source, rival.variant_id);
});
