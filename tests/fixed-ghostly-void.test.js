"use strict";
const assert = require("assert");
const { atest, fail } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");
const { buildModel } = require("../web/model");
const { resolveBundle } = require("../web/wizard");

(async () => {
  const { dataset, highs, vocab } = await solveEnv();
  async function pinned(items, targets, declaredCredits = {}) {
    const slotConstraints = Object.fromEntries(items.map(item =>
      [item.slot === "Weapon" ? "Main Hand" : item.slot, { type: "pin", variant_id: item.variant_id }]));
    const result = await solveLexicographic(buildModel(items, {
      mlCap: 36, targets, declaredCredits, slotConstraints
    }), highs);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id).sort(), items.map(i => i.variant_id).sort());
    return result.perTarget;
  }
  await atest("Both Ghostly tiers retain one pair of Enhancement stealth grants", async () => {
    const enhanced = dataset.items.filter(i => i.affixes.some(a => a.name === "Enhanced Ghostly"));
    assert.strictEqual(enhanced.length, 18);
    const ordinary = dataset.items.find(i => i.affixes.some(a => a.name === "Ghostly"));
    for (const item of [...enhanced, ordinary]) {
      const tier = item === ordinary ? "Ghostly" : "Enhanced Ghostly";
      const values = await pinned([item], ["Ghostly", "Enhanced Ghostly"]);
      assert.strictEqual(values[tier], 1);
      assert.strictEqual(values[tier === "Ghostly" ? "Enhanced Ghostly" : "Ghostly"], 0);
      for (const stat of ["Hide", "Move Silently"]) {
        assert.deepStrictEqual(item.affixes.filter(a => a.name === stat && a.type === "Enhancement").map(a => a.value), [5]);
      }
    }
  });
  await atest("Fixed Equipment Void Lore grants both channels and stacks with Insight", async () => {
    const targets = ["Void Lore", "Poison Lore"];
    const item = name => dataset.items.find(row => row.variant_id === name);
    const expected = value => ({ "Void Lore": value, "Poison Lore": value });
    const receipts = [
      ["Cracked Symbol of Lolth", 12], ["Epic Vulkoorim Pendant", 16],
      ["Eyes of the Lady of Rot and Decay", 10], ["Legendary Cracked Symbol of Lolth", 24],
      ["Legendary Necromancer's Bracers", 21], ["Legendary Sewersight", 23],
      ["Legendary Sickle of Vile Attunement", 21], ["Necromancer's Bracers", 15],
      ["Sewersight", 8], ["Sickle of Vile Attunement", 7], ["Twisted Talisman", 10],
      ["Wither, the Venomous Voice", 24],
    ];
    for (const [name, value] of receipts) {
      assert.deepStrictEqual(await pinned([item(name)], targets), expected(value), name);
    }
    const overlap = [item("Cracked Symbol of Lolth"), item("Legendary Sewersight")];
    assert.deepStrictEqual(await pinned(overlap, targets), expected(23));
    assert.deepStrictEqual(await pinned([...overlap, item("Drow Priestess' Mantle")], targets), expected(31));
    assert.deepStrictEqual(await pinned([item("Epic Vulkoorim Pendant")], ["Healing Lore"]), { "Healing Lore": 16 });
  });
  for (const [name, amount] of [["Pale Rod", 16], ["Skull Fetish Mask", 13]]) {
    await atest("#1435 Equipment Void Lore on " + name, async () => {
      const host = dataset.items.find(v => v.variant_id === name);
      assert.deepStrictEqual(await pinned([host], ["Void Lore", "Poison Lore", "Healing Lore", "Fire Lore"]),
        {"Void Lore": amount, "Poison Lore": amount, "Healing Lore": 0, "Fire Lore": 0});
      assert.deepStrictEqual(host.affixes.filter(a => a.name === "Poison Lore")
        .map(a => [a.type, a.value, a.eligible, a.via]), [["Equipment", amount, true, "Void Lore"]]);
    });
  }
  await atest("#1471 Death's Touch grants both channels once on the unupgraded ML18 sickle", async () => {
    const [host, mask, stronger, insight] = ["Death's Touch", "Skull Fetish Mask", "Legendary Sewersight",
      "Drow Priestess' Mantle"].map(name => dataset.items.find(v => v.variant_id === name));
    const targets = ["Void Lore", "Poison Lore"];
    assert.deepStrictEqual(await pinned([host], [...targets, "Healing Lore", "Fire Lore"]),
      {"Void Lore": 14, "Poison Lore": 14, "Healing Lore": 0, "Fire Lore": 0});
    for (const [items, value] of [[[host, mask], 14], [[host, stronger], 23], [[host, insight], 22]]) {
      assert.deepStrictEqual(await pinned(items, targets), {"Void Lore": value, "Poison Lore": value});
    }
    const {pinConflict} = require("../web/model");
    assert.ok(pinConflict(host, {race: "Human", mlCap: 17}));
    assert.strictEqual(pinConflict(host, {race: "Human", mlCap: 18}), null);
    assert.strictEqual(host.location_quest, "The Mindsunder");
    assert.strictEqual(host.upgraded_from, null);
    assert.deepStrictEqual(host.affixes.filter(a => a.name === "Poison Lore")
      .map(a => [a.type, a.value, a.eligible, a.via]), [["Equipment", 14, true, "Void Lore"]]);
    assert.ok(host.affixes.some(a => a.name === "Suppressed Power"));
    assert.ok(!host.affixes.some(a => ["Unholy Burst", "Necromancy Focus"].includes(a.name)));
  });
  await atest("#1435 highest Equipment once plus separate Insight on both channels", async () => {
    const hosts = ["Pale Rod", "Skull Fetish Mask", "Drow Priestess' Mantle"]
      .map(name => dataset.items.find(v => v.variant_id === name));
    const targets = ["Poison Lore", "Void Lore"];
    for (const [items, value] of [[hosts.slice(0, 2), 16], [hosts, 24], [hosts.slice(1), 21]]) {
      assert.deepStrictEqual(await pinned(items, targets), {"Poison Lore": value, "Void Lore": value});
    }
  });
  await atest("Insightful Void Lore credits both wizard targets once and uses the strongest Insight", async () => {
    const targets = ["Void Lore", "Poison Lore"];
    assert.ok(resolveBundle("Negative", vocab).includes(targets[0]));
    assert.ok(resolveBundle("Poison", vocab).includes(targets[1]));
    const items = ["Drow Priestess' Mantle", "Legendary Drow Priestess' Mantle", "Orcus' Reign"]
      .map(name => dataset.items.find(i => i.variant_id === name));
    for (const [idx, item] of items.entries()) {
      const value = [8, 14, 15][idx];
      assert.deepStrictEqual(await pinned([item], targets), { "Void Lore": value, "Poison Lore": value });
    }
    assert.deepStrictEqual(await pinned([items[1], items[2]], targets), { "Void Lore": 15, "Poison Lore": 15 });
    assert.deepStrictEqual(await pinned([items[2]], targets, {
      "Poison Lore||Insight": { stat: "Poison Lore", bonus_type: "Insight", value: 18 }
    }), { "Void Lore": 15, "Poison Lore": 18 });
  });
})().catch(error => fail("Verified fixed enchantments", error));
