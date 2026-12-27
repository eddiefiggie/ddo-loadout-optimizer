"use strict";
const assert = require("node:assert/strict");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel, pinConflict } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("Efficient Metamagic item ranks stay separate from Heighten and take the same-item-effect maximum", async () => {
  const { dataset, highs } = await solveEnv();
  const targets = ["Intensify", "Extend", "Embolden"].map(f => "Efficient Metamagic - " + f);
  targets.push("Improved Metamagic: Heighten");
  for (const [id, index, rank] of [
    ["Acidic Insignia", 0, 2], ["Elder's Focus", 1, 1], ["Attunement's Gaze", 2, 2],
    ["Bolt Insignia", 0, 2], ["Flame Insignia", 0, 2], ["Glacial Insignia", 0, 2],
    ["Bluescale Guides", 2, 2], ["Legendary Night Hag's Heartstone", 2, 2],
    ["Ring of the Black Abishai", 1, 1], ["Epic Ring of the Black Abishai", 1, 2],
    ["Legendary Ring of the Black Abishai", 1, 2], ["Epic Elder's Focus", 1, 2],
    ["Intricate Lenses", 1, 2],
  ]) {
    const host = dataset.items.find(i => i.variant_id === id);
    const stat = targets[index];
    assert.deepEqual(host.affixes.filter(a => a.name === stat).map(a => [a.type, a.value]), [["Enhancement", rank]]);
    for (const [remove, other] of [[false, 0], [true, 0], [false, 1], [false, 2]]) {
      const item = remove ? { ...host, affixes: host.affixes.filter(a => a.name !== stat) } : host;
      const slotConstraints = { [item.slot]: { type: "pin", variant_id: id } };
      const pool = [item];
      if (other) {
        const control = { slot: "Boots", ml: 1, category: "item", verification: "verified",
          variant_id: "rank control", source_item: "rank control", scaling: [], set_bonus: [], augment_slots: [],
          affixes: [{ name: stat, type: "Enhancement", value: other, eligible: true, unit: "flat" }] };
        pool.push(control);
        slotConstraints.Boots = { type: "pin", variant_id: control.variant_id };
      }
      const race = id === "Intricate Lenses" ? "Deep Gnome" : "Human";
      const result = await solveLexicographic(buildModel(pool, { mlCap: host.ml, race, targets, slotConstraints }), highs);
      assert.equal(result.status, "optimal", id);
      const expected = [0, 0, 0, id === "Attunement's Gaze" ? 1 : 0];
      expected[index] = remove ? 0 : Math.max(rank, other);
      assert.deepEqual(targets.map(t => result.effective[t] || 0), expected, id);
    }
  }
});

test("Bluescale Guides and the Heartstone keep independent neighbors and a single Embolden II", async () => {
  const { dataset, highs } = await solveEnv();
  const hand = dataset.items.find(i => i.variant_id === "Bluescale Guides");
  const stone = dataset.items.find(i => i.variant_id === "Legendary Night Hag's Heartstone");
  assert.equal(stone.artifact, true);
  assert.deepEqual(stone.sets, ["Legendary Wrath of Sora Kell", "Legendary Perfected Wrath"]);
  assert.equal(stone.affixes.find(a => a.name === "Max Filigree Slots").value, 4);
  const targets = ["Efficient Metamagic - Embolden", "Magical Efficiency", "Mystic Diversion",
    "Strength", "Spell Penetration", "Abjuration Focus"];
  const slotConstraints = { Gloves: { type: "pin", variant_id: hand.variant_id },
    Trinket: { type: "pin", variant_id: stone.variant_id } };
  const result = await solveLexicographic(buildModel([hand, stone],
    { mlCap: 31, race: "Human", targets, slotConstraints }), highs);
  assert.equal(result.status, "optimal");
  assert.deepEqual(targets.map(t => result.effective[t]), [2, 10, 4, 2, 9, 3]);
});

test("Extend discounts take the highest rank across actual hosts and preserve the Deep Gnome restriction", async () => {
  const { dataset, highs } = await solveEnv();
  const ids = ["Ring of the Black Abishai", "Epic Ring of the Black Abishai", "Epic Elder's Focus", "Intricate Lenses"];
  const pool = ids.map(id => dataset.items.find(i => i.variant_id === id));
  const lenses = pool[3];
  assert.equal(lenses.race_req, "Deep Gnome");
  assert.deepEqual(lenses.augment_slots, []);
  const targets = ["Efficient Metamagic - Extend", "Intelligence", "Conjuration Focus", "Illusion Focus"];
  const slotConstraints = {
    Ring: { type: "pin", variant_ids: ids.slice(0, 2) },
    Necklace: { type: "pin", variant_id: ids[2] },
    Goggles: { type: "pin", variant_id: ids[3] },
  };
  const solve = race => solveLexicographic(buildModel(pool, { mlCap: 20, race, targets, slotConstraints }), highs);
  const result = await solve("Deep Gnome");
  assert.equal(result.status, "optimal");
  assert.deepEqual(targets.map(t => result.effective[t]), [2, 6, 6, 6]);
  assert.equal(pinConflict(lenses, { mlCap: 20, race: "Human" }), "requires the Deep Gnome race");
  assert.equal(pinConflict(lenses, { mlCap: 20, race: "Deep Gnome" }), null);
  const human = await solve("Human");
  assert.equal(human.effective.Intelligence || 0, 0);
});
