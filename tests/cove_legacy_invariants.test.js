// Legacy Cove names omit upgrade state. Pin each actual item through the solver.
const assert = require("node:assert/strict");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");

test("legacy Cove pins credit only verified tier-invariant corrections", async () => {
  const { dataset, highs } = await solveEnv();
  const saves = ["Fortitude Save", "Reflex Save", "Will Save"];
  for (const [index, ml] of [4, 8, 12, 16, 20, 24].entries()) {
    const prefix = ml >= 20 ? "Epic " : "";
    const ds = [3, 3, 0, 6, 6, 7][index];
    const shield = [2, 3, 4, 6, 7, 8][index];
    const insight = Number(ml <= 12);
    const fixtures = [
      ["Swashbuckler", "Off Hand", {
        Doublestrike: ds, Guardbreaking: Number(ml >= 8), "Armor Class": shield + insight,
        ...Object.fromEntries(saves.map(name => [name, insight])),
      }],
      ["Brigand's Cutlass", "Main Hand", {
        Intimidate: [5, 7, 11, 13, 15, 17][index], Anarchic: Number(ml <= 12),
        "Mortal Strike": Number(ml === 12), "Anarchic Burst": Number(ml >= 16),
        Vorpal: Number(ml >= 16), Incite: ml === 16 ? 15 : 0,
      }],
    ];
    for (const [family, slot, expected] of fixtures) {
      const id = prefix + family + " (legacy) (level " + ml + ")";
      const item = dataset.items.find(row => row.variant_id === id);
      const model = buildModel([item], {
        mlCap: 36, style: "one-hand", targets: Object.keys(expected),
        slotConstraints: { [slot]: { type: "pin", variant_id: id } },
      });
      const result = await solveLexicographic(model, highs);
      assert.equal(result.status, "optimal");
      assert.equal(result.chosen[0].variant.variant_id, id);
      for (const [name, value] of Object.entries(expected)) {
        assert.equal(result.effective[name] || 0, value, id + " " + name);
      }
    }
  }
});
