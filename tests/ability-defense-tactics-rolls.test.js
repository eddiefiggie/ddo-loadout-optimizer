const assert = require("assert");
const { atest } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { solveLexicographic } = require("../web/solver");

atest("32 verified hosts retain the correct roll group, units and tier values", async () => {
  const { dataset, highs } = await solveEnv();
  const abilities = new Map([
    ["Embrace of the Spider Queen", "Constitution"], ["Hide of the Goristro", "Strength"],
    ["Planar Focus of Erudition", "Intelligence"], ["Planar Focus of Prowess", "Dexterity"],
    ["Planar Focus of Subterfuge", "Wisdom"], ["Seal of House Szind", "Charisma"],
    ["Spider-spun Caparison", "Wisdom"], ["Spidersilk Robes", "Intelligence"],
    ["Terrorweb Chitin Breastplate", "Wisdom"], ["Seal of House Avithoul", "Dexterity"],
  ]);
  let hosts = 0;
  for (const h of dataset.items) {
    const name = h.variant_id;
    let expected;
    if (abilities.has(name)) {
      expected = [[abilities.get(name), name.startsWith("Seal of House") ? 7 : 8, "flat"]];
      if (name === "Hide of the Goristro") expected.push(["Stunning", 10, "flat"]);
    } else if (name.startsWith("Shade's Hood (level ")) {
      expected = [["Fire Resistance", {14:25,15:25,16:30,25:40,26:40,27:45}[h.ml], "flat"]];
    } else if (name.startsWith("Goatskin Boots (level ") && h.ml >= 26) {
      expected = [["Fortification", 115, "pct"]];
    } else if ((name.endsWith(" of the Weapon Master") && h.roll_groups?.length) || name === "Seal of House Dun'Robar") {
      expected = [["Stunning", 10, "flat"]];
    } else continue;
    const isolated = {...h, affixes: [], scaling: [], set_bonus: [], parsed_set_bonuses: []};
    const r = await solveLexicographic({targets: expected.map(e => e[0]), mlCap: 36,
      worn: [{slot: h.slot, cardinality: 1, variants: [isolated]}]}, highs);
    assert.strictEqual(r.status, "optimal", name);
    assert.deepStrictEqual(r.rollPlaced.map(o => [o.stat, o.value, o.unit]).sort(), expected.sort(), name);
    hosts++;
  }
  assert.strictEqual(hosts, 32);
});
