const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

atest("verified stones retain their units and stack by type in a pinned socket", async () => {
  const { dataset, highs } = await solveEnv();
  for (const [name, stat, type, value, unit, color] of [
    ["Sapphire of Dodge +16%", "Dodge", "Enhancement", 16, "pct", "Blue"],
    ["Facet of Condensed Power", "Magical Efficiency", "Enhancement", 10, "pct", "Green"],
    ["Essence of Pomura's Memento", "Acid Lore", "Insight", 5, "pct", "Green"],
    ["Diamond of Balance +22", "Balance", "Competence", 22, "flat", "Colorless"],
    ["Topaz of Damage +12", "Deadly", "Competence", 12, "flat", "Yellow"],
    ["Ruby of Nullification 166", "Nullification", "Equipment", 166, "flat", "Red"],
  ]) {
    const stone = dataset.items.find(row => row.variant_id === name);
    const base = dataset.items.find(row => row.category !== "augment" && row.augment_slots_norm?.colors.includes(color));
    assert.ok(base && stone, name);
    assert.strictEqual(stone.affixes.find(a => a.name === stat).unit, unit, name);
    for (const other of [0, value + 1]) {
      const host = { ...base, affixes: [{ name: stat, type, value: other, unit, eligible: true }] };
      const model = buildModel([stone, host], { mlCap: 36, targets: [stat], pinnedAugments: [name] });
      const result = await solveLexicographic(model, highs);
      assert.strictEqual(result.status, "optimal", name);
      assert.ok(result.augmentsPlaced.some(a => a.variant_id === name), name);
      assert.strictEqual(result.perTarget[stat], Math.max(value, other), name);
    }
  }
});
