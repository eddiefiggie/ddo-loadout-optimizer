// Essence Crafting on the Gem of Many Facets (#193 / #599) — run against the REAL
// HiGHS engine. Run: node tests/essence-crafting.test.js
//
// The Gem carries three Essence Crafting menus on one Trinket. Three separate
// harvests had to land before any of this could be wired: the PLACEMENT (which
// menu), the BONUS TYPE (which bucket it competes in) and the ML CURVE (what it
// is worth at the host's level). The tests here are mostly about the second and
// third, because those are the ones that fail silently.
const assert = require("assert");
const path = require("path");
const S = require("../web/solver.js");
const M = require("../web/model.js");
const P = require("../web/projection.js");
// `craftedMlOf` takes the precomputed gate context `variantConflict` builds.
const M_gates = (q) => M.queryGates(q);

const vendor = path.join(__dirname, "..", "web", "vendor") + "/";
const Highs = require(vendor + "highs.js");

const { atest: test } = require("./_harness");

function item(id, slot, affixes, extra) {
  return Object.assign({
    variant_id: id, source_item: id, slot,
    affixes: (affixes || []).map(([stat, bonus_type, value]) =>
      ({ stat, bonus_type, name: stat, type: bonus_type, value, unit: "flat" })),
    scaling: [], set_bonus: [], augment_slots: [],
  }, extra || {});
}
function slot(name, variants, card = 1) { return { slot: name, cardinality: card, variants }; }

// A Gem-shaped host: no affixes of its own, three Essence menus, an ML.
function gem(id, ml) {
  return item(id, "Trinket", [], {
    ml, minimum_level: ml,
    essence_slots: [{ menu: "Prefix", family: "Trinket" },
                    { menu: "Suffix", family: "Trinket" },
                    { menu: "Extra", family: "Trinket" }],
  });
}
// #764 — a Rune Arm blank: same three menu NAMES, different family. Its existence
// is the whole reason the join had to stop keying on `menu` alone.
function runeArm(id, ml) {
  return item(id, "Rune Arm", [], {
    ml, minimum_level: ml,
    essence_slots: [{ menu: "Prefix", family: "Rune Arm" },
                    { menu: "Suffix", family: "Rune Arm" },
                    { menu: "Extra", family: "Rune Arm" }],
  });
}
// One pool option. `curve[ml-1]` is the magnitude at a host of that ML.
// #844 — ATOMIC: the shard's grants live in `affixes`, one entry each with its
// own curve; a compound shard is one option with several. No record-level stat.
function affix(stat, bonus_type, curve, presence) {
  return { stat, bonus_type, unit: "flat", values_by_ml: curve, presence: !!presence };
}
function opt(menu, effect, stat, bonus_type, curve, min_ml, family) {
  return atomic(menu, effect, [affix(stat, bonus_type, curve)], min_ml, family);
}
function atomic(menu, effect, affixes, min_ml, family) {
  return { menu, family: family || "Trinket",
           effect, name: "Essence Crafting: " + effect, min_ml: min_ml || 1,
           compound: affixes.length > 1, presence: affixes.every((a) => a.presence),
           affixes, wiki_url: "" };
}
const flat = (v) => Array.from({ length: 36 }, () => String(v));
// The real ability curves, abbreviated: Enhancement tops out at 15, Insight at 7.
const ABILITY = ["1","2","2","3","4","4","5","5","5","6","6","6","7","7","8","8","8","9",
                 "9","9","10","10","11","11","11","12","12","12","13","13","14","14","14","15","15","15"];
const INS_ABILITY = ["0","0","0","1","1","1","2","2","2","2","2","2","3","3","3","3","3","4",
                     "4","4","4","4","5","5","5","5","5","5","6","6","6","6","6","7","7","7"];

function modelWith(host, pool, targets, mlCap = 34) {
  return { targets, mlCap, worn: [slot("Trinket", [host])], essenceCrafting: pool };
}

async function solve(model) {
  const prog = S.buildProgram(model);
  const highs = await Highs({ locateFile: (f) => vendor + f });
  return { prog, result: await S.solveLexicographic(model, highs) };
}

(async () => {
  await test("Insightful Dodge Extra uses the crafted percentage at legal host levels", async () => {
    const pool = require("../web/data/items.json").essence_crafting;
    const option = pool.find(o => o.family === "Trinket" && o.effect === "Insightful Dodge Bonus");
    assert.strictEqual(option.menu, "Extra");
    assert.strictEqual(option.min_ml, 10);
    assert.strictEqual(option.affixes[0].bonus_type, "Insight");
    assert.strictEqual(option.affixes[0].unit, "pct");
    for (const [ml, expected] of [[9, 0], [10, 2], [30, 6], [36, 7]]) {
      const { result } = await solve(modelWith(gem("Gem", ml), [option], ["Dodge"], 36));
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.essPlaced.length, expected ? 1 : 0);
      if (expected) assert.strictEqual(result.essPlaced[0].value, expected);
    }
  });

  await test("Earth Absorbing grants both typed percentages with one Ring prefix", async () => {
    const option = require("../web/data/items.json").essence_crafting.find(o => o.effect === "Earth Absorbing");
    assert.deepStrictEqual(option.affixes.map(a => a.stat), ["Acid Absorption", "Poison Absorption"]);
    for (const [ml, value] of [[19, 0], [20, 27], [36, 39]]) {
      const host = item("Ring", "Ring", [], {ml, minimum_level: ml, essence_slots: [{menu: "Prefix", family: "Ring"}]});
      const {result} = await solve(modelWith(host, [option], ["Poison Absorption"], 36));
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.essPlaced.length, value ? 1 : 0);
      if (value) assert.strictEqual(result.essPlaced[0].value, value);
    }
  });

  await test("single-line spellpower shards solve at the main table ML23", async () => {
    const pool = require("../web/data/items.json").essence_crafting;
    const opts = pool.filter(o => o.family === "Trinket" &&
      ((o.menu === "Suffix" && o.effect === "Corrosion") || (o.menu === "Extra" && o.effect === "Insightful Corrosion")));
    assert.strictEqual(opts.length, 2);
    const {result} = await solve(modelWith(gem("Gem", 23), opts, ["Corrosion"], 36));
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.essPlaced.map(p => p.value).sort((a,b) => a-b), [61, 122]);
  });

  await test("ordinary trinket spellpower Prefix competes in Equipment and stacks with Insight Extra", async () => {
    const options = require("../web/data/items.json").essence_crafting.filter(o =>
      o.family === "Trinket" && ["Corrosion", "Insightful Corrosion"].includes(o.effect));
    assert.deepStrictEqual(options.map(o => o.menu).sort(), ["Extra", "Prefix", "Suffix"]);
    for (const o of options) assert.strictEqual(o.affixes.length, 1);
    const { result } = await solve(modelWith(gem("Gem", 23), options, ["Corrosion"], 36));
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget.Corrosion, 183);
  });

  await test("actual crafted tactics score the Wiki DC at ML1 and ML2", async () => {
    const pool = require("../web/data/items.json").essence_crafting;
    for (const effect of ["Shatter", "Stunning", "Vertigo"]) {
      const option = pool.find(o => o.family === "Trinket" && o.menu === "Prefix" && o.effect === effect);
      for (const ml of [1, 2]) {
        const { result } = await solve(modelWith(gem("Gem", ml), [option], [effect]));
        assert.strictEqual(result.status, "optimal");
        assert.strictEqual(result.essPlaced[0].value, ml);
      }
    }
  });

  await test("the solver crafts into all three menus of one Gem", async () => {
    const pool = [
      opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY),
      opt("Suffix", "Strength", "Strength", "Enhancement", ABILITY),
      opt("Extra", "Insightful Constitution", "Constitution", "Insight", INS_ABILITY, 10),
    ];
    const { prog, result } = await solve(
      modelWith(gem("Gem", 30), pool, ["Constitution", "Strength"]));
    assert.strictEqual(result.status, "optimal");
    const menus = new Set((result.essPlaced || []).map((m) => m.menu));
    assert.deepStrictEqual([...menus].sort(), ["Extra", "Prefix", "Suffix"],
      "all three menus are independent slots; crafting one must not spend the others");
  });

  await test("one craft per menu, never two", async () => {
    // Two Prefix options for the same ranked stat. Only one may be taken.
    const pool = [
      opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY),
      opt("Prefix", "Strength", "Strength", "Enhancement", ABILITY),
    ];
    const { prog, result } = await solve(
      modelWith(gem("Gem", 30), pool, ["Constitution", "Strength"]));
    assert.strictEqual(result.status, "optimal");
    const taken = (result.essPlaced || []).filter((m) => m.menu === "Prefix");
    assert.ok(taken.length <= 1, `the Prefix menu holds one craft, took ${taken.length}`);
  });

  await test("the magnitude comes from the HOST's ML, not the top of the curve", async () => {
    // The same option on the heroic Gem (ML 5) and the legendary one (ML 30).
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    for (const [ml, expected] of [[5, 4], [20, 9], [30, 13]]) {
      const { prog, result } = await solve(
        modelWith(gem("G" + ml, ml), pool, ["Constitution"]));
      assert.strictEqual(result.status, "optimal");
      const taken = result.essPlaced || [];
      assert.strictEqual(taken.length, 1, `ML ${ml}: nothing was crafted`);
      assert.strictEqual(taken[0].value, expected,
        `ML ${ml} must read curve[${ml - 1}] = ${expected}, not the ML 36 value`);
    }
  });

  await test("Insight effects are refused below ML 10, and the wiki says why", async () => {
    // "Effects that grant insight bonuses can be applied to items ML 10 and
    // higher only, regardless of prefix/suffix/extra slot." The heroic Gem is ML 5.
    const pool = [opt("Extra", "Insightful Constitution", "Constitution", "Insight", flat(7), 10)];
    const heroic = await solve(modelWith(gem("Heroic", 5), pool, ["Constitution"]));
    assert.strictEqual([...heroic.prog.essMeta.keys()].length, 0,
      "an ML 5 host must not even be OFFERED an Insight craft");
    const legendary = await solve(modelWith(gem("Legendary", 30), pool, ["Constitution"]));
    assert.ok([...legendary.prog.essMeta.keys()].length > 0,
      "an ML 30 host must be offered it");
  });

  await test("a crafted effect competes with same-bucket gear instead of stacking", async () => {
    // THE reason the bonus type had to be harvested first. A necklace already
    // gives Constitution 15 Enhancement; crafting Constitution 13 Enhancement on
    // the Gem must add NOTHING, because one bucket keeps its maximum.
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const model = {
      targets: ["Constitution"], mlCap: 34, essenceCrafting: pool,
      worn: [slot("Trinket", [gem("Gem", 30)]),
             slot("Necklace", [item("N", "Necklace", [["Constitution", "Enhancement", 15]])])],
    };
    const { result } = await solve(model);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget.Constitution, 15,
      "same stat, same bonus type => one bucket, take the max. 15 + 13 = 28 would be the "
      + "double-count the whole bonus-type harvest exists to prevent.");
  });

  await test("a DIFFERENT bucket does add, which is why the type is worth harvesting", async () => {
    // Same necklace, but the craft is an Insight bonus. Different bucket => adds.
    const pool = [opt("Extra", "Insightful Constitution", "Constitution", "Insight", INS_ABILITY, 10)];
    const model = {
      targets: ["Constitution"], mlCap: 34, essenceCrafting: pool,
      worn: [slot("Trinket", [gem("Gem", 30)]),
             slot("Necklace", [item("N", "Necklace", [["Constitution", "Enhancement", 15]])])],
    };
    const { result } = await solve(model);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget.Constitution, 21,
      "Enhancement 15 + Insight 6 (the ML 30 Insightful ability value) = 21");
  });

  await test("nothing is crafted into a host that carries no menus", async () => {
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const plain = item("PlainTrinket", "Trinket", [], { ml: 30 });
    const { prog } = await solve(modelWith(plain, pool, ["Constitution"]));
    assert.strictEqual([...prog.essMeta.keys()].length, 0,
      "essence_slots is the host marker; an item without it is not a crafting host");
  });

  await test("the pool is filtered to ranked stats", async () => {
    const pool = [opt("Prefix", "Haggle", "Haggle", "Competence", flat(20))];
    const model = M.buildModel(
      [gem("Gem", 30)], { targets: ["Constitution"], mlCap: 34 },
      [], [], [], [], {}, [], {}, null, {}, pool);
    assert.strictEqual((model.essenceCrafting || []).length, 0,
      "an option for a stat nobody ranked is a variable the MILP can never use");
  });

  // ---- #611: the minimum level is the CRAFTER's choice -------------------
  //
  // "This shard determines the minimum level of the item, the power level of
  //  scaling effect shards crafted onto the item"        — Essence Crafting, Steps
  // "Search for the Minimum Level you wish to create."   — Essence Crafting steps
  // "Scaling effects vary their values when placed in LOWER or higher Minimum
  //  Level shard items"                                  — Essence Crafting, Notes
  //
  // So a host above the player's cap is not unusable — it is crafted DOWN and worn
  // at that level's values. Exactly one level is ever considered, min(host, cap):
  // every curve is monotonic non-decreasing (test_essence_pool.py), so the highest
  // reachable level is optimal and there is no search.

  await test("#611: a host ABOVE the cap is crafted down to the cap, at the cap's values", async () => {
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    // Legendary-Gem shaped: native ML 30, player capped at 20.
    const { result } = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 20));
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget.Constitution, Number(ABILITY[19]),
      `the ML 20 value (${ABILITY[19]}), NOT the native ML 30 value (${ABILITY[29]})`);
    assert.notStrictEqual(Number(ABILITY[19]), Number(ABILITY[29]),
      "premise: the two levels differ, or this test proves nothing");
  });

  await test("#611: the CEILING holds — a host below the cap is never crafted UP", async () => {
    // The direction that is actually forbidden. The wiki's one ML restriction runs
    // this way ("the Minimum Level cannot be RAISED after disjunction", Rune Arms),
    // and the maintainer observed it in play: an ML 30 Gem refuses an ML 36 shard.
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const { result } = await solve(modelWith(gem("Gem", 12), pool, ["Constitution"], 34));
    assert.strictEqual(result.perTarget.Constitution, Number(ABILITY[11]),
      `the host's OWN ML 12 value (${ABILITY[11]}), not the cap's (${ABILITY[33]})`);
  });

  await test("#611: crafting down can drop a host under the Insight gate, and does", async () => {
    // The sharp edge of the feature. Insight effects need ML 10+; a Legendary Gem
    // crafted down to ML 8 to fit an ML-8 character LOSES them. Reporting the
    // printed ML 30 here would state the exact opposite of what the player gets.
    const pool = [opt("Extra", "Insightful Constitution", "Constitution", "Insight", INS_ABILITY, 10)];
    const below = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 8));
    assert.strictEqual(below.result.perTarget.Constitution, 0,
      "crafted at ML 8, the Insight option is not offered at all");
    const above = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 12));
    assert.strictEqual(above.result.perTarget.Constitution, Number(INS_ABILITY[11]),
      "and at ML 12 the same host gets it, at the ML 12 value");
  });

  await test("#611: the crafted-down assumption is DISCLOSED, naming both levels", async () => {
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const { result } = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 20));
    const cd = (result.essenceReport || {}).craftedDown || [];
    assert.strictEqual(cd.length, 1, "the host the build silently assumes you re-craft");
    assert.strictEqual(cd[0].nativeMl, 30);
    assert.strictEqual(cd[0].craftedMl, 20);
    const lines = P.essenceNoticeLines(result);
    const line = lines.find((l) => /craft it at minimum level/.test(l));
    assert.ok(line, `no crafting-down line among: ${JSON.stringify(lines)}`);
    assert.ok(line.includes("30") && line.includes("20"),
      "the player is told BOTH the printed level and the one the build assumes");
  });

  await test("#611: a host the cap already clears discloses nothing", async () => {
    // The notice must stay silent in the ordinary case, or it becomes boilerplate.
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const { result } = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 34));
    assert.deepStrictEqual((result.essenceReport || {}).craftedDown, [],
      "nothing was crafted down, so nothing is explained");
    assert.ok(!P.essenceNoticeLines(result).some((l) => /craft it at minimum level/.test(l)));
  });

  // ---- #611: eligibility -------------------------------------------------

  await test("#611: an essence host above the cap is ELIGIBLE, and a plain item is not", async () => {
    const q = { targets: ["Constitution"], mlCap: 20, craftingRung: "everything" };
    // `eligible` gates on verification first, so both items must clear it — or the
    // control would be excluded for the wrong reason and prove nothing about ML.
    const G = Object.assign(gem("G", 30), { verification: "verified" });
    assert.strictEqual(M.craftedMlOf(G, M_gates(q)), 20, "crafted down to the cap");
    // The control: same ML, same slot, no menus. Nothing licenses lowering ITS level.
    const plain = item("Plain", "Trinket", [], { ml: 30, verification: "verified" });
    assert.strictEqual(M.craftedMlOf(plain, M_gates(q)), 30, "not craftable, so still above the cap");
    assert.strictEqual(M.eligible([plain], { targets: ["Constitution"], mlCap: 34 }).length, 1,
      "premise: the control is eligible when the cap clears it, so ML is the only difference");
    const elig = M.eligible([G, plain], q).map((v) => v.variant_id);
    assert.deepStrictEqual(elig, ["G"], "the Gem is admitted; the plain ML 30 trinket is not");
  });

  // ---- #927: crafting down is for the families a source allows -----------
  //
  // Essence_Crafting, rune arm section: "Disjunction does not change the Minimum
  // Level [...] of a rune arm", and the displayed lower ML after disjunction is
  // recorded there as a BUG — "in fact it remains the same". #788 served the Rune
  // Arm menus and every rune arm inherited #611's rule anyway.

  await test("#927: a rune arm above the cap is NOT crafted down, and stays out of the pool", async () => {
    const q = { targets: ["Constitution"], mlCap: 3, craftingRung: "everything" };
    const R = Object.assign(runeArm("Titan-shaped", 11), { verification: "verified", slot: "Off Hand", type: "Rune Arms" });
    assert.strictEqual(M.craftedMlOf(R, M_gates(q)), 11, "a rune arm keeps its printed ML");
    assert.deepStrictEqual(M.eligible([R], q), [], "so ML 11 is above a cap of 3");
    assert.strictEqual(M.eligible([R], { targets: ["Constitution"], mlCap: 11 }).length, 1,
      "premise: the same rune arm is eligible once the cap clears it");
  });

  await test("#927: the Mysterious Ring (Ring family) is still crafted down", async () => {
    // Item:Mysterious_Ring — "it can be Essence Crafted to any ML desired."
    const q = { targets: ["Constitution"], mlCap: 3, craftingRung: "everything" };
    const ring = item("Ring-shaped", "Ring", [], { ml: 11, minimum_level: 11, verification: "verified",
      essence_slots: [{ menu: "Prefix", family: "Ring" }, { menu: "Suffix", family: "Ring" }] });
    assert.strictEqual(M.craftedMlOf(ring, M_gates(q)), 3);
  });

  await test("#1366 named low-level Rune Arms offer Prefix and Suffix only", async () => {
    const {items, essence_crafting} = require("../web/dataset").normalizeDataset(
      JSON.parse(require("fs").readFileSync(path.join(__dirname, "../web/data/items.json"), "utf8")));
    const {filterVariants} = require("../web/browse");
    const craftingSlot = "Essence Crafting: Rune Arm - Extra";
    assert.strictEqual(filterVariants(items, {maxMl: 9, craftingSlot}).length, 0);
    const options = essence_crafting.filter(o => o.slot_label === craftingSlot && o.effect === "Insightful Disable Device");
    assert.strictEqual(options.length, 1);
    for (const [name, value] of [["Candlelight", 0], ["Titan's Fist", 6]]) {
      const host = items.find(v => v.variant_id === name);
      const menus = ["Prefix", "Suffix"].concat(value ? ["Extra"] : []);
      assert.deepStrictEqual(host.essence_slots.map(o => o.menu), menus);
      const {result} = await solve({targets: ["Disable Device"], mlCap: host.ml,
        worn: [slot(host.slot, [host])], essenceCrafting: options});
      assert.strictEqual(result.status, "optimal");
      assert.strictEqual(result.effective["Disable Device"], value);
      assert.strictEqual((result.essPlaced || []).length, value ? 1 : 0);
    }
  });

  await test("#927: real dataset — at cap 3 Titan's Fist is out, and only Trinket/Ring hosts are crafted down", async () => {
    const fs = require("fs");
    const { normalizeDataset } = require("../web/dataset.js");
    const raw = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "web", "data", "items.json"), "utf8"));
    const items = normalizeDataset(raw).items;
    const tf = items.find((v) => v.variant_id === "Titan's Fist");
    assert.ok(tf && tf.ml === 11 && (tf.essence_slots || []).length, "premise: Titan's Fist is an ML 11 essence host");
    const q = { targets: ["Strength"], mlCap: 3 };
    assert.match(M.pinConflict(tf, q) || "", /above your ML 3 cap/);
    const over = items.filter((v) => v.ml > 3 && M.pinConflict(v, q) === null);
    assert.ok(over.length >= 1, "premise: the Gems still cross the cap, or this proves nothing");
    for (const v of over) {
      assert.ok((v.essence_slots || []).every((m) => m.family === "Trinket" || m.family === "Ring"),
        `${v.variant_id} (ML ${v.ml}) crossed the cap with menus ${JSON.stringify(v.essence_slots)}`);
    }
  });

  await test("#611: the niche-crafting rung takes the host back OUT of the pool", async () => {
    // buildModel empties the essence pool on this rung. Admitting an over-cap Gem
    // anyway would hand the player a blank: the [Crafted] record has no affixes of
    // its own, so uncrafted it carries literally nothing.
    const q = { targets: ["Constitution"], mlCap: 20, craftingRung: "no-niche-crafting" };
    const G = Object.assign(gem("G", 30), { verification: "verified" });
    assert.strictEqual(M.craftedMlOf(G, M_gates(q)), 30,
      "with the pool gone there is no crafting step to justify lowering the level");
    assert.deepStrictEqual(M.eligible([G], q), [],
      "so the host is above the cap again, exactly as it was before #611");
  });

  // ---- #681: the crafted level reaches the per-item surfaces ---------------
  //
  // #611 computed the crafted level, put it on `essenceReport.craftedDown`, and
  // explained it in prose — and every per-item surface still printed the NATIVE ml.
  // So a player capped at 25 read "Legendary Gem of Many Facets — ML 30" on the card
  // while the solve had valued it at 25. The prose notice was doing its job; nothing
  // carried the answer down to the item.

  await test("#681: the projected item reports the level it is WORN at", async () => {
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const { result } = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 20));
    const view = P.project({ inputs: { priorities: ["Constitution"] }, snapshot: result });
    const row = view.loadout.find((r) => r.item === "Gem");
    assert.strictEqual(row.ml, 20, "the card and every export show the crafted level");
    assert.strictEqual(row.nativeMl, 30, "the printed level survives as context");
    assert.ok(row.craftedNote, "and the item carries its own one-line disclosure");
  });

  await test("#681 GUARD: every crafted-down host agrees with the solver, by rule", async () => {
    // Asserted over the RULE, not over the one item that prompted it. The population
    // is a single record today (`Legendary Gem of Many Facets [Crafted]`); host number
    // two must not be able to arrive with the display silently reverting to native ML.
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const { result } = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 20));
    const view = P.project({ inputs: { priorities: ["Constitution"] }, snapshot: result });
    const craftedDown = (result.essenceReport || {}).craftedDown || [];
    assert.ok(craftedDown.length > 0, "premise: this solve DID craft a host down");
    const byItem = new Map(view.loadout.map((r) => [r.item, r]));
    for (const c of craftedDown) {
      const row = byItem.get(c.item);
      assert.ok(row, `${c.item} was crafted down but is absent from the projected loadout`);
      assert.strictEqual(row.ml, c.craftedMl,
        `${c.item}: the surface shows ML ${row.ml} where the solver crafted at ${c.craftedMl}`);
      assert.notStrictEqual(row.ml, c.nativeMl,
        `${c.item}: the surface fell back to the native ML, which is the #681 regression`);
    }
    // And the converse: nothing NOT in the report may claim a crafted level.
    const downIds = new Set(craftedDown.map((c) => c.item));
    for (const row of view.loadout) {
      if (!downIds.has(row.item)) {
        assert.ok(!("craftedNote" in row),
          `${row.item} claims a crafted level the solver never reported`);
      }
    }
  });

  // A deliberate NO-REGRESSION guard: it passes against the pre-change tree too, and
  // is meant to. The ordinary case must not gain a marker or change its number.
  await test("#681: a host the cap already clears shows its printed ML, unmarked", async () => {
    const pool = [opt("Prefix", "Constitution", "Constitution", "Enhancement", ABILITY)];
    const { result } = await solve(modelWith(gem("Gem", 30), pool, ["Constitution"], 34));
    const view = P.project({ inputs: { priorities: ["Constitution"] }, snapshot: result });
    const row = view.loadout.find((r) => r.item === "Gem");
    assert.strictEqual(row.ml, 30);
    assert.ok(!("craftedNote" in row), "nothing was crafted down, so nothing is explained");
  });

  await test("one-handed melee recipes score on a heavy mace and cannot occupy a two-handed host", async () => {
    const options = require("../web/data/items.json").essence_crafting.filter(o => o.host_rule === "one-handed melee");
    assert.equal(options.length, 2);
    for (const option of options) {
      for (const [type, eligible] of [["Heavy Maces", true], ["Great Axes", false], ["Handwraps", false]]) {
        const host = item(type, "Weapon", [], { type, ml:36, minimum_level:36,
          essence_slots:[{menu:option.menu,family:"Melee"}] });
        const { result } = await solve({targets:[option.affixes[0].stat], mlCap:36,
          worn:[slot("Weapon",[host])], essenceCrafting:[option]});
        assert.equal(result.status, "optimal");
        assert.equal((result.essPlaced || []).some(p => p.effect === option.effect), eligible);
      }
    }
  });

  // #764 — the correctness property of serving four families from one flat pool.
  await test("a host cannot craft another family's option", async () => {
    // Same menu name, different family. Before #764 the solver joined on `menu`
    // alone, so this Trinket-only effect was craftable into a Rune Arm — a stat
    // the item cannot actually have, in a finished loadout, with no way to tell.
    const trinketOnly = opt("Prefix", "Trinket Thing", "Constitution", "Enhancement", flat(9), 1, "Trinket");
    const runeArmOnly = opt("Prefix", "Rune Arm Thing", "Charisma", "Enhancement", flat(9), 1, "Rune Arm");
    const model = {
      targets: ["Constitution", "Charisma"], mlCap: 20,
      worn: [slot("Rune Arm", [runeArm("RA", 20)])],
      essenceCrafting: [trinketOnly, runeArmOnly],
    };
    const { result } = await solve(model);
    assert.strictEqual(result.status, "optimal");
    const placed = (result.essPlaced || []);
    assert.ok(placed.length, "the Rune Arm crafted something, so the pool is live");
    assert.ok(placed.every((m) => m.family === "Rune Arm"),
      `a Rune Arm crafted another family's option: ${JSON.stringify(placed)}`);
    assert.ok(!placed.some((m) => m.effect === "Trinket Thing"),
      "the Trinket-only effect reached a Rune Arm");
  });

})();

// --- #843 — the pool and the app's vocabulary agree on what is on/off -------------
//
// The pool decides presence at BUILD time from the catalog's carriers; the bench
// decides it at RENDER time from `buildPickerVocabulary`. #838 found three
// pipeline reproductions of the vocabulary's flag set disagreeing with it (204,
// 198, 33 against 196), so agreement is asserted here, record by record, on the
// built dataset, rather than assumed from the definitions looking alike.
(async () => {
  const fs = require("fs");
  const path = require("path");
  const { normalizeDataset, buildPickerVocabulary } = require("../web/dataset.js");
  const raw = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "web", "data", "items.json"), "utf8"));
  const vocab = buildPickerVocabulary(normalizeDataset(JSON.parse(JSON.stringify(raw))));
  const isPresenceOnly = (stat) => vocab.presence.has(stat) && !vocab.magnitude.has(stat);

  await test("#843: every presence option names a stat the app ranks on/off, and no numeric one does", async () => {
    const pool = raw.essence_crafting || [];
    assert.ok(pool.length > 300, `pool has ${pool.length} rows — the switch did not land`);
    // #844 — per AFFIX: a compound shard can mix a number and a flag.
    const affixes = pool.flatMap((o) => (o.affixes || []).map((a) => ({ ...a, effect: o.effect })));
    const presence = affixes.filter((a) => a.presence);
    const numeric = affixes.filter((a) => !a.presence);
    assert.ok(presence.length >= 60 && numeric.length >= 250, `${presence.length} presence / ${numeric.length} numeric`);
    const wrongPresence = presence.filter((a) => !isPresenceOnly(vocab.canonical(a.stat)));
    const wrongNumeric = numeric.filter((a) => isPresenceOnly(vocab.canonical(a.stat)));
    assert.deepStrictEqual(wrongPresence.map((a) => a.stat), [],
      "the pool minted these on/off but the app values them");
    assert.deepStrictEqual(wrongNumeric.map((a) => a.stat), [],
      "the pool minted these as numbers but the app ranks them on/off");
    for (const a of presence) {
      assert.strictEqual(a.bonus_type, "Bool", a.effect);
      assert.ok(a.values_by_ml.every((v) => v === "1"), a.effect);
    }
  });

  await test("#843: an on/off option is placed on/off — value 1 in the Bool bucket, reported as present", async () => {
    const host = gem("Legendary Gem", 30);
    const pool = [atomic("Prefix", "Holy", [affix("Holy", "Bool", flat(1), true)])];
    const { prog, result } = await solve(modelWith(host, pool, ["Holy"]));
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget.Holy, 1, "present once, not a number");
    const placed = result.essenceReport.placed;
    assert.strictEqual(placed.length, 1);
    assert.strictEqual(placed[0].presence, true);
    const lines = require("../web/projection.js").essenceNoticeLines
      ? require("../web/projection.js").essenceNoticeLines(result) : null;
    if (lines) {
      const line = lines.find((l) => /placed 1 effect/.test(l));
      assert.ok(line && line.includes("Prefix: Holy") && !line.includes("Holy +1"), line);
    }
    void prog;
  });
})();

// --- #844 — a compound shard is one option granting every part ----------------
(async () => {
  const SHELTER = ["4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20","21",
                   "22","23","24","25","26","27","28","29","30","31","32","33","34","35","36","37","38","39"];
  const sheltering = () => atomic("Suffix", "Sheltering", [
    affix("Physical Sheltering", "Enhancement", SHELTER),
    affix("Magical Sheltering", "Enhancement", SHELTER),
  ]);

  await test("#844: one pick variable credits BOTH halves of a compound shard, each in its own bucket", async () => {
    const { prog, result } = await solve(
      modelWith(gem("Gem", 30), [sheltering()], ["Physical Sheltering", "Magical Sheltering"]));
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual([...prog.essMeta.keys()].length, 1, "one shard, one variable");
    assert.strictEqual(result.perTarget["Physical Sheltering"], 33, "curve[29] for an ML 30 host");
    assert.strictEqual(result.perTarget["Magical Sheltering"], 33);
    const placed = result.essPlaced || [];
    assert.strictEqual(placed.length, 1, "placed as ONE craft, not two");
    assert.deepStrictEqual(placed[0].affixes.map((a) => [a.stat, a.value]).sort(),
      [["Magical Sheltering", 33], ["Physical Sheltering", 33]]);
    const lines = require("../web/projection.js").essenceNoticeLines(result);
    const line = lines.find((l) => /placed 1 effect/.test(l));
    assert.ok(line && /Suffix: Sheltering \(Physical Sheltering \+33, Magical Sheltering \+33\)/.test(line), line);
  });

  await test("#844: a compound shard is taken whole when only one half is ranked — never by halves", async () => {
    const { prog, result } = await solve(
      modelWith(gem("Gem", 30), [sheltering()], ["Physical Sheltering"]));
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget["Physical Sheltering"], 33);
    const placed = result.essPlaced || [];
    assert.strictEqual(placed.length, 1);
    assert.strictEqual(placed[0].affixes.length, 2, "the report carries the unranked half too — the player crafts the whole shard");
    // The unranked half is not a variable the MILP carries (no z), only a fact the report states.
    const zForMrr = [...(prog.zByBucket || new Map()).keys()].filter((k) => /^Magical Sheltering\|\|/.test(k));
    assert.deepStrictEqual(zForMrr, [], "an unranked affix gets no contribution");
    void prog;
  });

  await test("#844: a compound shard competes with the same-bucket gear it would duplicate", async () => {
    // A worn +30 Enhancement PRR ring beside the shard: max, not sum.
    const ring = item("R", "Ring", [["Physical Sheltering", "Enhancement", 30]]);
    const model = { targets: ["Physical Sheltering"], mlCap: 34,
                    worn: [slot("Trinket", [gem("Gem", 30)]), slot("Ring", [ring], 1)],
                    essenceCrafting: [sheltering()] };
    const { result } = await solve(model);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.perTarget["Physical Sheltering"], 33, "33 beats 30 and they do not add");
  });

  await test("#844: the built pool is ATOMIC — every record carries `affixes`, none a record-level stat, and Sheltering is one shard", async () => {
    const fs = require("fs"), path = require("path");
    const raw = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "web", "data", "items.json"), "utf8"));
    const pool = raw.essence_crafting || [];
    assert.ok(pool.every((o) => Array.isArray(o.affixes) && o.affixes.length >= 1), "every record carries affixes");
    assert.ok(pool.every((o) => !("stat" in o) && !("values_by_ml" in o)), "no record-level stat or curve");
    const compound = pool.filter((o) => o.affixes.length > 1);
    assert.ok(compound.length >= 50, `only ${compound.length} compound shards`);
    assert.ok(pool.every((o) => o.compound === (o.affixes.length > 1)), "`compound` says what the list says");
    const sh = pool.filter((o) => o.effect === "Sheltering" && o.family === "Trinket");
    assert.ok(sh.length >= 1, "Sheltering is offered on the Trinket");
    for (const o of sh) {
      assert.deepStrictEqual(o.affixes.map((a) => a.stat).sort(), ["Magical Sheltering", "Physical Sheltering"]);
      assert.ok(o.affixes.every((a) => a.values_by_ml.length === 36 && a.bonus_type === "Enhancement"));
    }
  });
})();
