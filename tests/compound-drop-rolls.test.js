const assert = require("assert");
const { atest, test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");
const { dominates, buildModel } = require("../web/model");
const { craftLabel } = require("../web/projection");
const { stripResult } = require("../web/persist");
const { toMarkdown } = require("../web/exporters");
const { equippedEntries, prescriptions } = require("../web/farming");

atest("each verified physical roll grants all three stats with a single placement", async () => {
  const { dataset, highs } = await solveEnv();
  const hosts = dataset.items.filter(h => h.variant_id.startsWith("Skullduggery Kit (level ") || h.variant_id.startsWith("Prismatic Cloak, "));
  assert.equal(hosts.length, 36);
  for (const h of hosts) {
    const speed = h.variant_id.startsWith("Skullduggery Kit");
    const name = speed ? "Speed" : "Resistance";
    const stats = speed ? ["Movement Speed", "Melee Alacrity", "Ranged Alacrity"] :
      ["Fortitude Save", "Reflex Save", "Will Save"];
    const tier = h.ml < 20 ? 6 : 10;
    const values = speed ? [30, tier, tier] : [tier, tier, tier];
    const grants = stats.map((stat, i) => ({stat, value: values[i],
      bonus_type: speed ? "Enhancement" : "Resistance", unit: speed ? "pct" : "flat"}));
    const isolated = {...h, affixes: [], scaling: [], set_bonus: [], parsed_set_bonuses: []};
    const competitor = speed ? "Dodge" : "Wizardry";
    for (const targets of [[stats[2]], [...stats, competitor]]) {
      const r = await solveLexicographic({targets, mlCap: 36,
        worn: [{slot: h.slot, cardinality: 1, variants: [isolated]}]}, highs);
      assert.equal(r.status, "optimal");
      assert.deepStrictEqual(r.rollPlaced, [{item: h.variant_id, name, affixes: grants}]);
      for (const stat of targets) assert.equal(r.effective[stat] || 0, values[stats.indexOf(stat)] || 0);
      const saved = JSON.parse(JSON.stringify(stripResult(r)));
      const line = craftLabel(saved.rollPlaced[0], "roll");
      assert(line.includes("Drop roll"));
      for (const stat of stats) assert(line.includes(stat));
      assert(equippedEntries(saved)[0].item.includes(line));
      const record = {name: "Roll check", inputs: {}, snapshot: saved};
      const markdown = toMarkdown(record);
      for (const stat of stats) assert(markdown.includes(stat));
      assert(!prescriptions(record).crafts.some(c => c.family === "roll"));
    }
  }
});

test("dominance preserves joint grants and independent choice groups", () => {
  const a = {stat: "Strength", value: 3, bonus_type: "Enhancement"};
  const b = {...a, stat: "Wisdom"};
  const targets = new Set([a.stat, b.stat]);
  const host = (...groups) => ({affixes: [], roll_groups: groups.map(options => ({options}))});
  const either = host([a, b]), both = host([{affixes: [a, b]}]), independent = host([a], [b]);
  assert(!dominates(either, both, targets, 36));
  assert(!dominates(either, independent, targets, 36));
  assert(!dominates(independent, both, targets, 36));
});

atest("wizard slot pin keeps a compound roll with the stronger worn same-type grant", async () => {
  const { dataset, highs } = await solveEnv();
  const kit = dataset.items.find(v => v.variant_id === "Skullduggery Kit (level 14)");
  const stat = "Ranged Alacrity";
  const worn = {...kit, affixes: [{name: stat, type: "Enhancement", eligible: true, value: 12, unit: "pct"}]};
  const query = {mlCap: 14, targets: ["Melee Alacrity", stat],
    slotConstraints: {[kit.slot]: {type: "pin", variant_id: kit.variant_id}}};
  const result = await solveLexicographic(buildModel([worn], query), highs);
  assert.equal(result.status, "optimal");
  assert.equal(result.effective[stat], 12);
  assert.equal(result.effective["Melee Alacrity"], 6);
  assert.equal(result.rollPlaced.length, 1);
  assert.equal(result.rollPlaced[0].affixes.length, 3);
});
