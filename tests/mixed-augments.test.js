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
