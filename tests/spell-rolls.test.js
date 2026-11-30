// The real drop-roll group is the only source in each pinned host solve.
const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

atest("all 90 verified spell roll options pivot on their host without granting a second roll", async () => {
  const { dataset, highs } = await solveEnv();
  let checked = 0;
  for (const host of dataset.items.filter(i => /^(Shadowmail|Wizard's Ward|Nether Orb) \(level /.test(i.variant_id))) {
    const [group] = host.roll_groups;
    const isolated = {...host, affixes: [], scaling: [], set_bonus: [], parsed_set_bonuses: []};
    for (const [index, option] of group.options.entries()) {
      const alternative = group.options[(index + 1) % group.options.length];
      const result = await solveLexicographic({
        targets: [option.stat, alternative.stat], mlCap: 36,
        worn: [{slot: host.slot, cardinality: 1, variants: [isolated]}],
      }, highs);
      assert.strictEqual(result.status, "optimal", host.variant_id);
      assert.strictEqual(result.effective[option.stat], option.value);
      assert.strictEqual(result.effective[alternative.stat] || 0, 0);
      assert.deepStrictEqual(result.rollPlaced.map(r => r.stat), [option.stat]);
      checked++;
    }
  }
  assert.strictEqual(checked, 90);
});
