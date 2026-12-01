const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");
const { stripResult } = require("../web/persist");
const { equippedEntries, prescriptions } = require("../web/farming");
const { toMarkdown } = require("../web/exporters");

atest("22 verified tactical and shield outcomes keep their physical groups and all linked grants", async () => {
  const { dataset, highs } = await solveEnv();
  const tactical = ["Stunning", "Vertigo", "Shatter"];
  const worn = tactical.map(name => ({name, type: "Enhancement", value: 12, eligible: true}));
  worn.push({name: "Shatter", type: "Insight", value: 7, eligible: true});
  const seal = "Seal of House Dun'Robar";
  const hosts = dataset.items.filter(h => (h.roll_groups?.length && h.variant_id.endsWith(" of the Weapon Master")) ||
    h.variant_id === seal || h.variant_id.startsWith("Shield of Morning (level "));
  assert.equal(hosts.length, 19);
  let count = 0;
  for (const h of hosts) {
    const shield = h.variant_id.startsWith("Shield of Morning");
    const epic = h.ml >= 20;
    async function solve(targets, affixes) {
      const isolated = {...h, affixes, scaling: [], parsed_set_bonuses: [], set_bonus: []};
      const result = await solveLexicographic({targets, mlCap: 36,
        worn: [{slot: h.slot, cardinality: 1, variants: [isolated]}]}, highs);
      assert.equal(result.status, "optimal", h.variant_id);
      return result;
    }
    function verify(result, name, grants, extra = []) {
      const snapshot = JSON.parse(JSON.stringify(stripResult(result)));
      assert.deepStrictEqual(snapshot.rollPlaced, result.rollPlaced);
      const placed = snapshot.rollPlaced.filter(r => r.name === name);
      assert.equal(placed.length, 1, h.variant_id);
      assert.deepStrictEqual(placed[0].affixes.map(a => [a.stat, a.value, a.bonus_type]),
        grants.map(([stat, value]) => [stat, value, "Insight"]));
      const rec = {name: h.variant_id, inputs: {}, snapshot};
      const entries = equippedEntries(snapshot);
      assert.equal(entries.length, 1);
      const markdown = toMarkdown(rec);
      for (const label of [name, ...grants.map(g => g[0]), ...extra]) {
        assert(entries[0].item.includes(label), label);
        assert(markdown.includes(label), label);
      }
      assert(!prescriptions(rec).crafts.some(c => c.family === "roll"));
    }
    if (shield) {
      const saves = epic ? 3 : 2;
      const targets = epic ? ["Will Save", "Vertigo"] : ["Will Save"];
      const r = await solve(targets, []);
      assert.equal(r.effective["Will Save"], saves);
      assert.equal(r.rollPlaced.length, 1);
      assert.equal(r.effective.Vertigo || 0, 0);
      verify(r, "Riposte", [["Armor Class", epic ? 4 : 2], ["Fortitude Save", saves],
        ["Reflex Save", saves], ["Will Save", saves]], [(epic ? 7 : 4) + "d4 retaliation when missed"]);
      count++;
    }
    if (!shield || epic) {
      const amount = shield ? 4 : 5;
      const grants = tactical.map(stat => [stat, amount]);
      const single = await solve(["Vertigo"], worn);
      verify(single, "Combat Mastery", grants);
      const targets = [...tactical, "Will Save"];
      if (h.variant_id === seal) targets.push("Strength");
      const r = await solve(targets, worn);
      assert.deepStrictEqual(tactical.map(s => r.effective[s]), [12 + amount, 12 + amount, 19]);
      assert.equal(r.effective["Will Save"] || 0, 0);
      if (h.variant_id === seal) assert.equal(r.effective.Strength, 7);
      assert.equal(r.rollPlaced.length, h.variant_id === seal ? 2 : 1);
      verify(r, "Combat Mastery", grants, h.variant_id === seal ? ["Strength"] : []);
      count++;
    }
  }
  assert.equal(count, 22);
});
