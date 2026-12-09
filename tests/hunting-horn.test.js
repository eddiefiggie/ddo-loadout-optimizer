"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { retireMetadataTargets } = require("../web/dataset");
const { resolvePriorityAdd } = require("../web/wizard");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const { affixText } = require("../web/browse");
const { equippedBody } = require("../web/results");

test("#1269 the Horn's Raptor text is display-only and its Dinosaur summon still scores", async () => {
  const { dataset, vocab, highs } = await solveEnv();
  const marker = "Spell: Summon Raptor", summon = "Summon Legendary Dinosaur clicky";
  const horn = dataset.items.find(i => i.variant_id === "Doctor Lifestone's Hunting Horn");
  assert.ok(!vocab.known.has(marker) && !resolvePriorityAdd(marker, vocab, []).ok);
  assert.ok(resolvePriorityAdd(summon, vocab, []).ok);
  const saved = {priorities: [marker, summon], targetFloors: {[marker]: 1}, snapshot: {effective: {[marker]: 1}}};
  const {changes, notice} = retireMetadataTargets(saved);
  assert.deepStrictEqual(changes.priorities, [summon]);
  assert.deepStrictEqual(changes.targetFloors, {});
  assert.ok(notice.includes(marker) && notice.includes("saved result is unchanged"));
  assert.ok(retireMetadataTargets({priorities: [marker]}).notice.includes("Choose a new priority"));
  const lines = affixText(horn), html = equippedBody(horn, -1, null, new Map());
  assert.ok(lines.includes(marker + " — No effect.") && html.includes(marker + " — No effect."));
  assert.ok(!lines.includes("✓ " + marker) && lines.includes("✓ " + summon));
  const q = {mlCap: 31, targets: [marker, summon, "Utility effects"], slotConstraints: {
    Trinket: {type: "pin", variant_id: horn.variant_id},
  }};
  const result = await solveLexicographic(buildModel([horn], q, dataset.dino_inserts, dataset.nearly_complete, dataset.viktranium,
    dataset.seal, dataset.membership_set_defs, dataset.legendary_green_steel, {},
    {counting: vocab.utilityCounting, notCounted: vocab.utilityNotCounted, order: vocab.utilityOrder}), highs);
  assert.strictEqual(result.status, "optimal");
  assert.strictEqual(result.effective[summon], 1);
  assert.ok(!result.effective[marker] && !result.breakdown[marker]);
  assert.strictEqual(result.utilityCount, 0);
});

test("#1280 Skybreaker preserves tier upgrades and displays the fixed no-effect inscription", async () => {
  const { dataset, vocab, highs } = await solveEnv();
  const marker = "The Reaver's Resolve";
  const sword = dataset.items.find(i => i.variant_id === "Skybreaker, Hand of the Stormreaver");
  assert.ok(!resolvePriorityAdd(marker, vocab, []).ok);
  const { changes, notice } = retireMetadataTargets({ priorities: [marker, "Attuned to Heroism"] });
  assert.deepStrictEqual(changes.priorities, ["Attuned to Heroism"]);
  assert.ok(notice.includes(marker));
  assert.ok(affixText(sword).includes(marker + " — No effect."));
  assert.ok(equippedBody(sword, -1, null, new Map()).includes("The Reaver&#39;s Resolve — No effect."));
  const q = { mlCap: 25, style: "two-hand", weaponTypes: ["Great Swords"],
    targets: [marker, "Attuned to Heroism"], slotConstraints: {
      "Main Hand": { type: "pin", variant_id: sword.variant_id },
    } };
  const r = await solveLexicographic(buildModel([sword], q), highs);
  assert.strictEqual(r.status, "optimal");
  assert.ok(!r.effective[marker] && !r.breakdown[marker]);
  assert.strictEqual(r.effective["Attuned to Heroism"], 1);
});
