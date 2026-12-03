"use strict";
const assert = require("assert");
const {test} = require("./_harness");
const {solveEnv} = require("./parity/capture_golden");
const {solveLexicographic} = require("../web/solver");
const receipts = require("../data/seed/compendium/cannith_armor_tiers.json").items;

test("fully upgraded Cannith armor grants only its verified passive values and colored capacity", async () => {
  const {dataset, highs} = await solveEnv();
  assert.strictEqual(Object.keys(receipts).length, 19);
  for (const [id, receipt] of Object.entries(receipts)) {
    const host = dataset.items.find(v => v.variant_id === id);
    assert.strictEqual(host.wiki_url, receipt.wiki_url);
    assert.strictEqual(host.ml, receipt.ml);
    assert.deepStrictEqual(host.augment_slots_norm.colors, receipt.slots.map(s => s.split(" ")[0]));
    const targets = ["Armor Class", "Glaciation", "Ice Lore", "Fortitude Save", "Reflex Save",
      "Will Save", "Enhancement Bonus (Armor)", "Undead Guard", "Negative Energy Absorption"];
    const r = await solveLexicographic({targets, mlCap: 36,
      worn: [{slot: "Armor", cardinality: 1, variants: [host]}]}, highs);
    assert.strictEqual(r.status, "optimal", id);
    const final = key => receipt.progression[key].at(-1);
    if (receipt.tier_ac) {
      const expected = {8: [4, 5], 12: [5, 6], 16: [6, 7], 20: [7, 8]}[host.ml];
      assert.deepStrictEqual([receipt.tier_ac.from, receipt.tier_ac.to], expected);
      assert.deepStrictEqual(host.affixes.filter(a => a.name === "Armor Class" && a.type === "Armor")
        .map(a => a.value), [expected[1]]);
      assert.deepStrictEqual(host.augment_slots_norm.colors, host.ml === 20 ? ["Colorless", "Green"] : ["Green"]);
      assert.strictEqual(r.effective["Armor Class"], expected[1]);
      assert.strictEqual(r.effective.Glaciation, final("Glaciation"));
      assert.strictEqual(r.effective["Ice Lore"], final("Ice Lore"));
    } else {
      const armor = host.affixes.filter(a => a.name === "Armor Class" && a.type === "Armor");
      assert.strictEqual(armor.length, 1);
      assert.strictEqual(r.effective["Armor Class"], Number(armor[0].value) + final("Protection"));
      const enhancement = "Enhancement Bonus (Armor)";
      assert.strictEqual(r.effective[enhancement], final("Enhancement Bonus"));
      const withoutEnhancement = {...host, affixes: host.affixes.filter(a => a.name !== enhancement)};
      const control = await solveLexicographic({targets, mlCap: 36,
        worn: [{slot: "Armor", cardinality: 1, variants: [withoutEnhancement]}]}, highs);
      assert.strictEqual(control.status, "optimal");
      assert.strictEqual(control.effective[enhancement] || 0, 0);
      assert.strictEqual(control.effective["Armor Class"], r.effective["Armor Class"], id);
      for (const save of ["Fortitude Save", "Reflex Save", "Will Save"]) {
        assert.strictEqual(r.effective[save], final("Resistance"));
      }
      assert.strictEqual(r.effective["Undead Guard"], 1);
    }
    assert.strictEqual(r.effective["Negative Energy Absorption"] || 0, 0);
  }
});

test("a pinned Epic Frozen Tunic actually hosts a scored augment", async () => {
  const {dataset, highs} = await solveEnv();
  const host = dataset.items.find(v => v.variant_id === "Epic Frozen Tunic");
  const diamond = dataset.items.find(v => v.variant_id === "Diamond of Strength +5");
  const query = {mlCap: 20, armorTypes: ["cloth"], targets: ["Glaciation", "Strength"],
    slotConstraints: {Armor: {type: "pin", variant_id: host.variant_id}}};
  const {buildModel} = require("../web/model");
  const result = await solveLexicographic(buildModel([host, diamond], query), highs);
  assert.strictEqual(result.status, "optimal");
  assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id), [host.variant_id]);
  assert.deepStrictEqual(result.augmentsPlaced.map(a => a.variant_id), [diamond.variant_id]);
  assert.deepStrictEqual(result.effective, {Glaciation: 122, Strength: 5});
});

test("Mournlode armor and Docents never score weapon or bare Offhand enhancement (#792)", async () => {
  const {dataset, highs} = await solveEnv();
  const armor = "Enhancement Bonus (Armor)", weapon = "Enhancement Bonus (Weapon)", offhand = "Enhancement Bonus";
  const hosts = dataset.items.filter(v => /^(?:Epic )?Mournlode (?:Docent|Chain|Breastplate|Fullplate)(?: \(|$)/.test(v.variant_id));
  assert.strictEqual(hosts.length, 20);
  for (const host of hosts) {
    const expected = {4: 1, 8: 3, 12: 4, 16: 5, 20: 6}[host.ml];
    const records = host.affixes.filter(a => a.name.startsWith("Enhancement Bonus"));
    assert.deepStrictEqual(records.map(a => [a.name, a.type, a.value]), [[armor, "Enhancement", expected]]);
    const r = await solveLexicographic({targets: [armor, weapon, offhand], mlCap: 36,
      worn: [{slot: "Armor", cardinality: 1, variants: [host]}]}, highs);
    assert.deepStrictEqual(r.effective, {[armor]: expected, [weapon]: 0, [offhand]: 0});
    if (host.ml === 4) assert.deepStrictEqual(host.augment_slots_norm.colors, []);
  }
});

test("ordinary weapon and Offhand enhancement still score in their respective channels", async () => {
  const {dataset, highs} = await solveEnv();
  const armor = "Enhancement Bonus (Armor)", weapon = "Enhancement Bonus (Weapon)", offhand = "Enhancement Bonus";
  for (const [id, expected] of [
    ["+1 Intimidating Dagger of Acid", {[armor]: 0, [weapon]: 1, [offhand]: 0}],
    ["Sphere of Waves", {[armor]: 0, [weapon]: 0, [offhand]: 15}],
  ]) {
    const host = dataset.items.find(v => v.variant_id === id);
    const r = await solveLexicographic({targets: [armor, weapon, offhand], mlCap: 36,
      worn: [{slot: host.slot, cardinality: 1, variants: [host]}]}, highs);
    assert.deepStrictEqual(r.effective, expected, id);
  }
});
