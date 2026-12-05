// Run the public model and solver with one physical socket and a pinned stone.
const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

atest("Wiki Green augments respect the host's same-type skill and Rage bonuses", async () => {
  const { dataset, highs } = await solveEnv();
  for (const [name, stat, kind, expected] of [
    ["Legendary Wraithborn Emerald", "Hide", "Enhancement", 5],
    ["Legendary Wraithborn Emerald", "Move Silently", "Enhancement", 5],
    ["Emerald of Greater Rage", "Rage Charges", "Enhancement", 3],
  ]) {
    const stone = dataset.items.find(row => row.variant_id === name);
    const base = dataset.items.find(row => row.category !== "augment" && row.augment_slots_norm?.colors.includes("Green"));
    assert.ok(base && stone);
    for (const other of [0, expected + 2]) {
      const host = { ...base, affixes: [{ name: stat, type: kind, value: other, unit: "flat", eligible: true }] };
      const model = buildModel([host, stone], { mlCap: 36, targets: [stat], pinnedAugments: [name] });
      const result = await solveLexicographic(model, highs);
      assert.strictEqual(result.status, "optimal");
      assert.ok(result.augmentsPlaced.some(row => row.variant_id === name));
      assert.strictEqual(result.perTarget[stat], Math.max(other, expected));
    }
  }
});

atest("each Wiki Weapon Claw serves its original pinned weapon and same-type maximum", async () => {
  const { dataset, highs } = await solveEnv();
  const weapon = dataset.items.find(row => row.variant_id === "Dinosaur Bone Longsword");
  const claws = dataset.dino_inserts.filter(row => row.category === "Weapon" && row.dino_type === "Claw");
  assert.strictEqual(claws.length, 16);
  for (const claw of claws) {
    const { stat, bonus_type: type, value, unit } = claw.affixes[0];
    for (const other of [0, value + 1]) {
      const host = { ...weapon, affixes: [{ name: stat, type, value: other, unit, eligible: true }] };
      const model = buildModel([host], {
        mlCap: 36, craftingRung: "everything", targets: [stat],
        slotConstraints: { [host.slot]: { type: "pin", variant_id: host.variant_id } },
      }, [claw]);
      const result = await solveLexicographic(model, highs);
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.perTarget[stat], Math.max(value, other), claw.name);
      if (!other) assert.ok(result.dinoPlaced.some(row => row.name === claw.name && row.dino_type === "Claw"));
    }
  }
});

atest("Blackstone Liturgy grants both spell powers, taking the Equipment maximum per channel", async () => {
  const { dataset, highs } = await solveEnv();
  const stone = dataset.items.find(row => row.variant_id === "The Blackstone Liturgy");
  const base = dataset.items.find(row => row.category !== "augment" && row.augment_slots_norm?.colors.includes("Purple"));
  const targets = ["Nullification", "Poison Spell Power"];
  for (const [negative, poison] of [[0, 0], [170, 0], [0, 170]]) {
    const host = { ...base, affixes: targets.map((name, i) => ({
      name, type: "Equipment", value: [negative, poison][i], unit: "flat", eligible: true,
    })) };
    const model = buildModel([host, stone], { mlCap: 36, targets, pinnedAugments: [stone.variant_id] });
    const result = await solveLexicographic(model, highs);
    assert.strictEqual(result.status, "optimal");
    assert.ok(result.augmentsPlaced.some(row => row.variant_id === stone.variant_id));
    assert.deepStrictEqual(targets.map(stat => result.perTarget[stat]), [Math.max(153, negative), Math.max(153, poison)]);
  }
});

atest("Eye of Lamannia preserves saved spell power priorities and exact Implement spelling", async () => {
  const { serializeCharacter } = require("../web/persist");
  const { dataset, highs } = await solveEnv();
  const stone = dataset.items.find(row => row.variant_id === "The Eye of Lamannia");
  const base = dataset.items.find(row => row.category !== "augment" && row.augment_slots_norm?.colors.includes("Red"));
  const priorities = ["Item becomes a Spellcasting Implement", "item becomes a Spellcasting Implement", "Devotion", "Impulse"];
  const saved = JSON.parse(JSON.stringify(serializeCharacter("Eye", { priorities }, null, dataset.build_id)));
  assert.deepStrictEqual(saved.inputs.priorities, priorities);
  const model = buildModel([{ ...base, affixes: [] }, stone], {
    mlCap: 36, targets: saved.inputs.priorities, pinnedAugments: [stone.variant_id],
  });
  const result = await solveLexicographic(model, highs);
  assert.strictEqual(result.status, "optimal");
  assert.ok(result.augmentsPlaced.some(row => row.variant_id === stone.variant_id));
  assert.deepStrictEqual(priorities.map(name => result.perTarget[name] || 0), [1, 0, 146, 146]);
});
