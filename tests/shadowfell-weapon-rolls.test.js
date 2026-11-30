const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

atest("all 18 Shadowfell weapons preserve exclusive named rolls and numeric units", async () => {
  const { dataset, highs } = await solveEnv();
  let hosts = 0, eldritch = 0;
  for (const h of dataset.items.filter(i => /^(Master's Riposte|Prison Break|Magistrate's Scepter) \(level /.test(i.variant_id))) {
    const scepter = h.variant_id.startsWith("Magistrate");
    const stat = scepter ? "Doublestrike" : h.variant_id.startsWith("Master") || h.ml > 20 ? "Eldritch" : "Acid Burst";
    const other = scepter ? "Ribcracker" : "Shock";
    const isolated = {...h, affixes: [], scaling: [], set_bonus: [], parsed_set_bonuses: []};
    const r = await solveLexicographic({targets: [stat, other], mlCap: 36,
      worn: [{slot: h.slot, cardinality: 1, variants: [isolated]}]}, highs);
    assert.strictEqual(r.status, "optimal");
    assert.strictEqual(r.effective[other] || 0, 0);
    assert.strictEqual(r.effective[stat], scepter ? (h.ml < 20 ? 5 : 8) : 1);
    assert.deepStrictEqual(r.rollPlaced.map(o => [o.stat, o.bonus_type, o.unit]),
      [[stat, scepter ? "Enhancement" : "Bool", scepter ? "pct" : "flat"]]);
    if (stat === "Eldritch") eldritch++;
    hosts++;
  }
  assert.strictEqual(hosts, 18);
  assert.strictEqual(eldritch, 9);
});
