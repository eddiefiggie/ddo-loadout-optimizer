const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

atest("Shadowfell and Gianthold one-of choices retain host eligibility, units and exclusivity", async () => {
  const { dataset, highs } = await solveEnv();
  let hosts = 0;
  for (const host of dataset.items.filter(i => i.roll_groups?.length &&
      /^(Skullduggery Kit|Prisoner's Manacles|Helm of the (Black|Blue|White) Dragon|Intricate Field Optics) \(level /.test(i.variant_id))) {
    if (host.ml < 23 && !/^(Skullduggery|Prisoner)/.test(host.variant_id)) continue;
    const options = host.roll_groups[0].options;
    const kit = host.variant_id.startsWith("Skullduggery");
    const manacles = host.variant_id.startsWith("Prisoner");
    const stat = kit ? "Dodge" : manacles ? "Fortification" : options[0].stat;
    const value = kit ? (host.ml < 20 ? 6 : 10) : manacles ? (host.ml < 20 ? 105 : 120) : 8;
    assert.strictEqual(options.length, kit ? 15 : manacles ? 10 : 6);
    const second = options.find(o => o.stat !== stat).stat;
    const isolated = {...host, affixes: [], scaling: [], set_bonus: [], parsed_set_bonuses: []};
    const result = await solveLexicographic({
      targets: [stat, second], mlCap: 36, worn: [{slot: host.slot, cardinality: 1, variants: [isolated]}],
    }, highs);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.effective[stat], value);
    assert.strictEqual(result.effective[second] || 0, 0);
    assert.deepStrictEqual(result.rollPlaced.map(r => [r.stat, r.unit]), [[stat, kit || manacles ? "pct" : "flat"]]);
    hosts++;
  }
  assert.strictEqual(hosts, 24);
});
