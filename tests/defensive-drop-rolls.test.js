const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");
const { stripResult } = require("../web/persist");
const { equippedEntries, prescriptions } = require("../web/farming");
const { toMarkdown } = require("../web/exporters");

atest("twelve defensive drop alternatives disclose every passive on the selected copy", async () => {
  const { dataset, highs } = await solveEnv();
  const saves = ["Fortitude Save", "Reflex Save", "Will Save"];
  const skills = ["Balance", "Bluff", "Concentration", "Diplomacy", "Disable Device", "Haggle",
    "Heal", "Hide", "Intimidate", "Jump", "Listen", "Move Silently", "Open Lock", "Perform",
    "Repair", "Search", "Spellcraft", "Spot", "Swim", "Tumble", "Use Magic Device"];
  const hosts = dataset.items.filter(h => h.variant_id === "Dream Edge" ||
    h.variant_id.startsWith("Shield of Morning (level ") || /^Fell Shiv \(level 2[567]\)$/.test(h.variant_id));
  assert.equal(hosts.length, 10);
  let outcomes = 0;
  for (const host of hosts) {
    const shield = host.variant_id.startsWith("Shield of Morning");
    const shiv = host.variant_id.startsWith("Fell Shiv");
    const typed = (stats, type, value) => stats.map(stat => [stat, type, value]);
    const cases = shield ? [["Deathblock", "Deathblock", [
      ["Deathblock", "Bool", 1], ["Negative Energy Absorption", "Enhancement", host.ml < 20 ? 12 : 21]]]] :
      shiv ? [["Riposte", "Will Save", typed(["Armor Class", ...saves], "Insight", 3)]] : [
        ["Resistance", "Will Save", typed(saves, "Resistance", 5)],
        ["Good Luck", "Use Magic Device", typed([...saves, ...skills], "Luck", 2)],
        ["Parrying", "Armor Class", typed(["Armor Class", ...saves], "Insight", 1)]];
    for (const [name, priority, expected] of cases) {
      // Dream Edge also rolls higher Armor AC. Mask that type with an existing worn bonus.
      const affixes = name === "Parrying" ? ["Armor", "Natural"].map(type =>
        ({name: "Armor Class", type, value: 10, eligible: true})) : [];
      const overlap = expected.find(([stat]) => stat !== priority);
      affixes.push({name: overlap[0], type: overlap[1], value: 40, eligible: true});
      const item = {...host, affixes, parsed_set_bonuses: [], set_bonus: [], scaling: []};
      const result = await solveLexicographic({targets: [priority, overlap[0]], mlCap: 36,
        worn: [{slot: host.slot, cardinality: 1, variants: [item]}]}, highs);
      assert.equal(result.status, "optimal");
      const snapshot = JSON.parse(JSON.stringify(stripResult(result)));
      assert.equal(snapshot.rollPlaced.length, 1);
      const [roll] = snapshot.rollPlaced;
      assert.equal(roll.name, name);
      assert.deepStrictEqual(roll.affixes.map(a => [a.stat, a.bonus_type, a.value]).sort(), expected.sort());
      assert.equal(result.effective[overlap[0]], 40);
      if (shield) assert.equal(roll.affixes[1].unit, "pct");
      const record = {name: host.variant_id, inputs: {}, snapshot};
      for (const text of [toMarkdown(record), equippedEntries(snapshot)[0].item]) {
        for (const [stat] of expected) assert(text.includes(stat), stat);
        if (shiv) assert(text.includes("6d4 retaliation when missed"));
      }
      assert(!prescriptions(record).crafts.some(c => c.family === "roll"));
      outcomes++;
    }
  }
  assert.equal(outcomes, 12);
});
