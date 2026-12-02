const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

atest("named rolls stay exclusive on all 15 hosts; percentages and Vitality retain their buckets", async () => {
  const { dataset, highs } = await solveEnv();
  const probes = [
    ...["Acid", "Cold", "Electric", "Fire"].map(e => ["Dream Edge", e + " Absorption", "Enhancement", 20, "pct"]),
    ["Dream Edge", "Melee Alacrity", "Enhancement", 10, "pct"],
    ...[25, 26, 27].map(ml => [`Fell Shiv (level ${ml})`, "Doublestrike", "Enhancement", 6, "pct"]),
    ...[17, 18, 19, 26, 27, 28].map(ml => [`Shield of Morning (level ${ml})`, "False Life", "Vitality", ml < 20 ? 20 : 35, "flat"]),
    ["Stone Heart", "Strength", "Enhancement", 8, "flat"],
    ["Rahl's Might", "Bleed", "Bool", 1, "flat"],
    ["Star of Day", "Disruption", "Bool", 1, "flat"],
    ["Sacrificial Dagger", "Dexterity Poison, Virulent", "Bool", 1, "flat"],
    ["The Changestone", "Seeker", "Enhancement", 13, "flat"],
  ];
  for (const [name, stat, type, value, unit] of probes) {
    const h = dataset.items.find(i => i.variant_id === name);
    const other = name === "The Changestone" ? "Sneak Attack Damage" : h.roll_groups[0].options.find(o => o.stat !== stat).stat;
    const isolated = {...h, affixes: [], scaling: [], set_bonus: [], parsed_set_bonuses: []};
    const r = await solveLexicographic({targets: [stat, other], mlCap: 36,
      worn: [{slot: h.slot, cardinality: 1, variants: [isolated]}]}, highs);
    assert.strictEqual(r.status, "optimal", name);
    assert.strictEqual(r.effective[other] || 0, 0, name);
    assert.strictEqual(r.effective[stat], value, name);
    assert.deepStrictEqual(r.rollPlaced.map(o => [o.stat, o.bonus_type, o.value, o.unit]), [[stat, type, value, unit]], name);
  }
  assert.strictEqual(new Set(probes.map(row => row[0])).size, 15);
});
