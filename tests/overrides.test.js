// #88 U1/U2/U3 — player bonus-type overrides: identity, eligibility, the match
// ladder, and the re-appliable overlay. Run: node tests/overrides.test.js
//
// The population assertions live here rather than in a Python guard on purpose
// (U3): eligibility is classified over the pool AFTER normalizeDataset, which
// generates the 161 boolean-composite components that carry no provenance stamp.
// A Python test reading only the pre-normalize build artifact cannot see them,
// and cannot call the real predicate — which would leave two hand-kept
// implementations of the five ineligible classes free to drift apart.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const O = require("../web/overrides.js");
const DN = require("../web/dataset.js");
const Model = require("../web/model.js");

const { test } = require("./_harness");

const DATA = path.join(__dirname, "..", "web", "data", "items.json");
function loadPool() {
  // Classification is a pool-load pass (KTD4): the composite class only exists
  // after normalizeDataset has generated it.
  return O.classifyPool(DN.normalizeDataset(JSON.parse(fs.readFileSync(DATA, "utf-8"))));
}
const pool = loadPool();
const byId = new Map(pool.items.map((v) => [v.variant_id, v]));

const affix = (variantId, pred) => (byId.get(variantId).affixes || []).find(pred);
const ov = (variant, a, to) => ({ ...O.overrideKey(variant, a), to });

// ---------------------------------------------------------------- U1: identity

test("AE13 — byte-identical occurrences share one key and match together", () => {
  const robe = byId.get("Aberrant Robe");
  const ac = (robe.affixes || []).filter((a) => a.name === "Armor Class" && a.type === "Armor");
  assert.strictEqual(ac.length, 2, "Aberrant Robe carries Armor Class|Armor twice");
  assert.strictEqual(ac[0].value, ac[1].value, "and at the same value");
  const keys = new Set(ac.map((a) => JSON.stringify(O.overrideKey(robe, a))));
  assert.strictEqual(keys.size, 1, "one key for both occurrences");
  assert.strictEqual(O.matchAffixes(pool, ov(robe, ac[0], "Enhancement")).length, 2,
    "matchAffixes returns both, so they retype together (R2)");
});

test("AE2 — one stat under two types resolves to exactly one affix per key", () => {
  let found = null;
  for (const v of pool.items) {
    const seen = new Map();
    for (const a of v.affixes || []) {
      if (!O.isEligible(a)) continue;
      const k = `${a.name}`;
      if (seen.has(k) && seen.get(k).type !== a.type) { found = [v, seen.get(k), a]; break; }
      seen.set(k, a);
    }
    if (found) break;
  }
  assert.ok(found, "the dataset has a variant carrying one stat under two types");
  const [v, a1, a2] = found;
  assert.strictEqual(O.matchAffixes(pool, ov(v, a1, "Quality")).length, 1);
  assert.strictEqual(O.matchAffixes(pool, ov(v, a2, "Quality")).length, 1);
});

// ------------------------------------------------------------- U1: eligibility

test("the five ineligible classes are refused", () => {
  const find = (pred) => {
    for (const v of pool.items) for (const a of v.affixes || []) if (pred(a)) return a;
    return null;
  };
  assert.strictEqual(O.isEligible(find((a) => a.type === "Bool")), false, "Bool");
  assert.strictEqual(O.isEligible(find((a) => a.type === "Penalty")), false, "Penalty");
  assert.strictEqual(O.isEligible(find((a) => a.type === "-")), false, "dash-typed DR");
  assert.strictEqual(O.isEligible(find((a) => !("type" in a) || a.type == null)), false, "absent type");
  assert.strictEqual(O.isEligible(find((a) => a.via != null)), false, "expansion-derived");
});

test("absent type is ineligible but the explicit Untyped token is eligible", () => {
  let untyped = null, absent = null;
  for (const v of pool.items) for (const a of v.affixes || []) {
    if (a.type === "Untyped" && !a.via && !untyped) untyped = a;
    if (a.type == null && !absent) absent = a;
  }
  assert.ok(untyped && absent, "the dataset carries both");
  assert.strictEqual(O.isEligible(untyped), true, "explicit Untyped stays eligible");
  assert.strictEqual(O.isEligible(absent), false, "absent type does not");
});

test("the 161 unstamped boolean-composite components are ineligible", () => {
  const rawItems = JSON.parse(fs.readFileSync(DATA, "utf-8")).items;
  const key = (vid, a) => `${vid}|${a.name || a.stat}|${a.type}|${a.value}|${a.unit}`;
  const before = new Map();
  for (const v of rawItems) for (const a of v.affixes || []) {
    DN.normalizeAffix(a); // Compare native percent strings in their normalized representation.
    const k = key(v.variant_id, a); before.set(k, (before.get(k) || 0) + 1);
  }
  const derived = [];
  for (const v of pool.items) for (const a of v.affixes || []) {
    const k = key(v.variant_id, a), n = before.get(k) || 0;
    if (n > 0) { before.set(k, n - 1); continue; }
    if (!a.via) derived.push(a);
  }
  // 561 not 161 since #140: `Greater Heroism` joined COMPOSITE_COMPONENTS, adding
  // exactly 16 carriers x 25 components = 400. The predicate's behavior is
  // unchanged — every one of the 400 is still refused below.
  //
  // 565 not 561 since #313: the Cannith Challenge tier overlay gives four Bracers of
  // Wind variants their `Blurry`, and `Blurry` is a Concealment composite component,
  // so each mints one more. Re-ratified rather than accepted: 4 new carriers x 1
  // component = 4, and the predicate still refuses every one below.
  //
  // 589 not 565 since #741: `Shadow Striker` joined COMPOSITE_COMPONENTS — exactly
  // 6 carriers x 4 components = 24. Re-ratified rather than accepted: the delta is
  // the whole of the new composite and nothing else, and the predicate still
  // refuses every one below.
  // 837 not 589 since #746: +248, and the delta decomposes exactly into the two
  // composites that ruling shipped, with nothing else moving. `Dusk` -> Concealment
  // is 24 carriers x 1 = 24; `Ghostly` -> Hide + Move Silently is 112 carriers x 2 =
  // 224. `Enhanced Ghostly` carries the same two components but has ZERO item
  // carriers (it is a crafting-option name only), so it contributes nothing here —
  // stated because its absence from the arithmetic otherwise reads as an omission.
  // No Dusk carrier also carries `Blurry` or `Lesser Displacement`, so none of the
  // 24 is suppressed by the keep-the-highest rule; measured, not assumed.
  // Re-ratified rather than accepted: `eligible` is UNCHANGED at 20,496, which is
  // the property that matters — every one of the 248 is refused by the predicate.
  // 397c673 — +4 since the U81.3 refresh: the Terror of the Demon Lords raid items
  // add composite carriers. The in-loop assertion is the one that matters and is
  // unchanged: each generated component is marked and ineligible, so the refresh
  // minted no UNMARKED component.
  // c36b45e (#871) — 847 not 841: +6, three new `Ghostly` carriers (112 -> 115,
  // two of them the U81.4 Legendary Spectre Deflectors) x its two components.
  // #879 — 849 not 847: +2, one new `Ghostly` carrier (Wretched Twilight
  // [Upgraded], the raid cloak's upgraded twin) x its two components. Nothing else.
  // #1107 adds 25 marked Morale components on the ML6 Sapphire.
  assert.strictEqual(derived.length, 874,
    "normalizeDataset generates 874 composite components carrying no provenance stamp");
  assert.ok(derived.every((a) => !O.isEligible(a)),
    "and the predicate refuses every one of them, so it cannot be a `via` presence test");
});

test("a single-member rename receipt is not excluded merely for carrying a stamp", () => {
  const speed = [];
  for (const v of pool.items) for (const a of v.affixes || []) if (a.via === "Speed") speed.push(a);
  assert.ok(speed.length > 0, "Speed rename receipts exist");
  assert.ok(speed.every((a) => a.via === "Speed"),
    "they carry the provenance key though they are renames, not sibling expansions");
});

test("AE20 — an item with no eligible affix yields an empty list", () => {
  const barren = pool.items.find((v) => (v.affixes || []).length > 0
    && (v.affixes || []).every((a) => !O.isEligible(a)));
  assert.ok(barren, "such an item exists");
  assert.deepStrictEqual(O.eligibleAffixes(barren), [], "no control should be offered");
});

test("eligibility is not cached under the field name `eligible`", () => {
  const a = pool.items.flatMap((v) => v.affixes || []).find((x) => O.isEligible(x));
  assert.strictEqual(a.eligible, true,
    "src/verify.py writes `eligible` on every affix as the solver gate — it must survive untouched");
  assert.ok(Object.getOwnPropertyNames(a).some((k) => k !== "eligible" && /eligib/i.test(k)),
    "the override predicate caches under its own field");
  assert.ok(!Object.keys(a).includes(O.ELIGIBLE_CACHE),
    "and non-enumerably, so it never widens what a save or export serializes");
});

// ------------------------------------------------------------ U1: match ladder

test("the ladder reaches all five outcomes", () => {
  const robe = byId.get("Aberrant Robe");
  const a = (robe.affixes || []).find((x) => x.name === "Armor Class" && x.type === "Armor");

  assert.strictEqual(O.resolveMatch(pool, ov(robe, a, "Enhancement")).state, "active");

  const drifted = loadPool();
  drifted.items.find((v) => v.variant_id === "Aberrant Robe").affixes
    .filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Insight"; });
  assert.deepStrictEqual(
    (({ state, reason }) => ({ state, reason }))(O.resolveMatch(drifted, ov(robe, a, "Enhancement"))),
    { state: "suspended", reason: "drift" });

  const adopted = loadPool();
  adopted.items.find((v) => v.variant_id === "Aberrant Robe").affixes
    .filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Enhancement"; });
  assert.strictEqual(O.resolveMatch(adopted, ov(robe, a, "Enhancement")).state, "satisfied");

  const ineligible = loadPool();
  ineligible.items.find((v) => v.variant_id === "Aberrant Robe").affixes
    .filter((x) => x.name === "Armor Class").forEach((x) => { x.via = "Potency"; });
  O.classifyPool(ineligible); // a refresh re-classifies; the cache is per pool load
  assert.deepStrictEqual(
    (({ state, reason }) => ({ state, reason }))(O.resolveMatch(ineligible, ov(robe, a, "Enhancement"))),
    { state: "suspended", reason: "ineligible" });

  const retired = loadPool();
  const r = retired.items.find((v) => v.variant_id === "Aberrant Robe");
  r.affixes = r.affixes.filter((x) => x.name !== "Armor Class");
  assert.deepStrictEqual(
    (({ state, reason }) => ({ state, reason }))(O.resolveMatch(retired, ov(robe, a, "Enhancement"))),
    { state: "suspended", reason: "retired-target" });
});

// ------------------------------------------------------------- U2: the overlay

test("apply then withdraw restores the pool byte-identically", () => {
  const p = loadPool();
  const before = JSON.stringify(p.items);
  const robe = p.items.find((v) => v.variant_id === "Aberrant Robe");
  const a = robe.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  O.applyOverrides(p, [ov(robe, a, "Enhancement")]);
  assert.notStrictEqual(JSON.stringify(p.items), before, "apply changed something");
  O.withdrawOverrides(p);
  assert.strictEqual(JSON.stringify(p.items), before, "withdraw restored it exactly");
});

test("re-applying still reports both overrides as applied (report, not pool state)", () => {
  const p = loadPool();
  const robe = p.items.find((v) => v.variant_id === "Aberrant Robe");
  const a = robe.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const b = robe.affixes.find((x) => x.name === "Spell Resistance");
  const set = [ov(robe, a, "Enhancement"), ov(robe, b, "Quality")];

  const first = O.applyOverrides(p, set);
  const poolAfterFirst = JSON.stringify(p.items);
  const second = O.applyOverrides(p, set);

  assert.strictEqual(second.applied.length, 2,
    "matching must run against catalog types — a stamped pool would report these unmatched");
  assert.deepStrictEqual(second.unmatched, []);
  assert.deepStrictEqual(first.applied.length, second.applied.length);
  assert.strictEqual(JSON.stringify(p.items), poolAfterFirst, "and the pool is unchanged");
});

test("application is independent of the order overrides were added in", () => {
  const robe = "Aberrant Robe";
  const build = (order) => {
    const p = loadPool();
    const v = p.items.find((x) => x.variant_id === robe);
    const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
    const b = v.affixes.find((x) => x.name === "Spell Resistance");
    const set = [ov(v, a, "Enhancement"), ov(v, b, "Quality")];
    O.applyOverrides(p, order === "fwd" ? set : set.slice().reverse());
    return JSON.stringify(p.items.find((x) => x.variant_id === robe));
  };
  assert.strictEqual(build("fwd"), build("rev"));
});

test("an override matching nothing is inert and reported unmatched", () => {
  const p = loadPool();
  const before = JSON.stringify(p.items);
  const res = O.applyOverrides(p, [{ variant_id: "No Such Item", name: "Nope", from: "Quality", value: "5", to: "Enhancement" }]);
  assert.deepStrictEqual(res.applied, []);
  assert.strictEqual(res.unmatched.length, 1);
  assert.strictEqual(JSON.stringify(p.items), before, "the pool is untouched");
});

test("a stamped affix keeps the catalog type retrievable for labelling", () => {
  const p = loadPool();
  const robe = p.items.find((v) => v.variant_id === "Aberrant Robe");
  const a = robe.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  O.applyOverrides(p, [ov(robe, a, "Enhancement")]);
  const stamped = robe.affixes.find((x) => x.name === "Armor Class");
  assert.strictEqual(stamped.type, "Enhancement", "the player's type is live");
  assert.strictEqual(O.catalogTypeOf(stamped), "Armor", "the catalog's type is still readable");
});

test("an override never changes an affix's value", () => {
  const p = loadPool();
  const robe = p.items.find((v) => v.variant_id === "Aberrant Robe");
  const a = robe.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const value = a.value;
  O.applyOverrides(p, [ov(robe, a, "Enhancement")]);
  assert.strictEqual(robe.affixes.find((x) => x.name === "Armor Class").value, value);
});

// ------------------------------------------------------- U3: vocabulary + guard

test("AE14 — the replacement vocabulary is closed and carries the real additions", () => {
  const vocab = Model.CREDIT_BONUS_TYPES;
  // #88 U3 added three names the dataset carried that the list lacked. #608 removed
  // one of them again: `Sneak Attack` is the STAT being bonused, not a bonus type,
  // and its 20 records were retyped to Enhancement from their rendered tooltips.
  for (const t of ["Orb", "Determination"]) {
    assert.ok(vocab.includes(t), `${t} is offered`);
  }
  assert.ok(!vocab.includes("Sneak Attack"),
    "Sneak Attack is a stat, not a bucket — #608 retyped its records and removed the name");
  assert.ok(!vocab.includes("insight"), "a near-miss string is not a member");
  assert.ok(!vocab.some((t) => /Natural$/.test(t) && t !== "Natural"),
    "the X Natural family is excluded — the equivalence map collapses those");
});

test("every eligible affix's recorded type is expressible or equivalence-mapped", () => {
  const vocab = new Set(Model.CREDIT_BONUS_TYPES);
  // Read the curated map normalizeDataset installed on this very pool, never a
  // hand-copied set: a guard that keeps its own copy of a production constant
  // measures the copy, and cannot fail when the original moves.
  const equiv = new Set(Object.keys(pool._stackEquiv || {}));
  assert.ok(equiv.size > 0, "the pool carries the live stacking-equivalence map");
  const stray = new Map();
  for (const v of pool.items) for (const a of v.affixes || []) {
    if (!O.isEligible(a)) continue;
    if (vocab.has(a.type) || equiv.has(a.type)) continue;
    stray.set(a.type, (stray.get(a.type) || 0) + 1);
  }
  assert.deepStrictEqual([...stray.entries()], [],
    "recorded types and offered replacement types are different sets, but every recorded " +
    "type must be one the solver can bucket");
});

test("the X Natural family is still overridable, just not offered as a replacement", () => {
  const xn = [];
  for (const v of pool.items) for (const a of v.affixes || []) {
    if (/ Natural$/.test(String(a.type || "")) && O.isEligible(a)) xn.push(a);
  }
  assert.strictEqual(xn.length, 48, "the two Lunar gems now state Profane directly");
  assert.ok(xn.every((a) => O.isEligible(a)), "each may be overridden");
});

test("the classified affix population matches the reviewed dataset census", () => {
  let total = 0, eligible = 0;
  const byCat = {};
  for (const v of pool.items) for (const a of v.affixes || []) {
    total++;
    if (O.isEligible(a)) { eligible++; byCat[v.category] = (byCat[v.category] || 0) + 1; }
  }
  // #546 moved every number here, and each moved for a derived reason rather
  // than "the build says so". Measured as an A/B against a build with the
  // Riposte split disabled:
  //
  //   total    42,088 -> 42,185 (+97). The split emits three saves per covered
  //     record and renames the folded affix into the Armor Class it already
  //     counted as, so a rename is count-neutral. 93 saves added on the item
  //     channel + 6 on the augment channel, minus the 2 folded affixes DROPPED
  //     rather than renamed (`primary_suppressed` — those records already
  //     carried an Insight Armor Class, so renaming would have duplicated it).
  //     93 + 6 - 2 = 97. It is not 3x35: the anti-shadow rule withholds a save
  //     the record already carries in the same stacking bucket.
  //
  //   eligible 20,613 -> 20,578 (-35). Exactly the 35 folded `Riposte` affixes.
  //     They were engraved and overridable; what replaced them is generated by
  //     the split, and generated affixes are not offered for override. So the
  //     eligible population LOSES 35 while the total gains 97 — the two moving
  //     in opposite directions is the expected shape of an expansion, not a
  //     contradiction.
  //
  //   byCat    item -25, weapon -8, augment -2. The 35 carriers by category,
  //     which is the independent cross-check: the categories of the records
  //     carrying `Riposte` before the split were 25 item, 8 weapon, 2 augment.
  // 42,585 not 42,185 since #140: +400 Greater Heroism components (16 x 25).
  // `eligible` and `byCat` are deliberately UNCHANGED — generated composite
  // components are never engraved, so they enter the total and nothing else.
  // That asymmetry is the check that the write stayed inside its lane.
  //
  // 42,697 not 42,585 since #313: +112, which is the whole Cannith tier overlay —
  // 108 admitted affixes plus the 4 `Blurry`-derived Concealment components counted
  // above.
  // 42,699 not 42,697 since #597: +2, the `Melee Alacrity 15` and `Ranged Alacrity 15`
  // the splitter now adds to `Topaz of Swiftness 15%`. The three `Swiftness` affixes
  // were RENAMED rather than added, so the delta is the two new components and nothing
  // else — which is the check that the alias widened the match without widening the
  // rewrite.
  // 43,063 not 42,823 since #192: +240, the Command expansion. 40 records
  // (38 items, 2 Brightbane Emerald augments) each trade one folded `Command`
  // affix for seven — six Charisma skills at the item's own type and a Hide
  // penalty — so 40 x 7 - 40 = 240. All 280 minted affixes carry `via`.
  // 43,060 not 43,063 since #214: -3, the three `Deific Focus` affixes now
  // quarantined (a conditional, ramping effect stored as its stack ceiling;
  // conditional_affix_quarantine.json). Dropped, not renamed, so total and
  // eligible move together for once.
  // 45,026 since #717/#718: PLUS 1,966, the largest single move in this census,
  // and it is 2,146 - 180. `Good Luck` (68 carriers x 24 components = 1,632) and
  // the four `* Skills Bonus` umbrellas (112 carriers -> 514 components) are now
  // expanded by `src/spell_focus.py`, and the 180 engraved originals they replace
  // are gone. Per label: Good Luck 68 -> 1,632; Exceptional/Insightful/Quality
  // Alluring 30/13/18 -> 150/65/90 (five each); Exceptional/Insightful/Quality
  // Nimble 23/3/2 -> 115/15/10 (five each); Exceptional Astute 10 -> 30 (three);
  // Exceptional Prudent 13 -> 39 (three).
  // 45,028 not 45,026 since #724: +2, the `Mighty Skills Bonus` expansion —
  // 2 rows x (2 components - 1). The fifth and last member of the
  // `* Skills Bonus` family, folded until its tooltip was read.
  // 45,052 not 45,028 since #741: +24, `Shadow Striker`'s 6 carriers x 4 components.
  // 45,300 not 45,052 since #746: +248, the same two composites as above and the
  // same arithmetic (Dusk 24 + Ghostly 112x2). Total moves and eligible does not,
  // because a composite component is never override-eligible.
  // #784 — 45,316 not 45,300: +16, the Elemental Resistances admitted onto the
  // Cannith weapons. TWENTY are derived from the seed and four are skipped as
  // already native — gear-planner populates the four level-4 Elemental variants
  // with the same resistance — so the overlay adds 16. That skip is the
  // anti-double-count guard working, and it is what surfaced the `Enhancement
  // Bonus` spelling defect (#792) before it could ship.
  // #792 — 45,380 not 45,311: +69, and every one of them is an `Enhancement Bonus`
  // the old slot-BLIND join could not name. Re-ratified by attribution, not
  // accepted because it was green elsewhere:
  //
  //   +64  the weapons. All 80 admit `Enhancement Bonus (Weapon)`; 16 are skipped
  //        as already native (the level-4 rows), so the overlay adds 64.
  //   + 5  the Mournlode Docents, RESTORED. #784 withdrew their bare `Enhancement
  //        Bonus` because it named a stat no other armour uses; keyed on the host
  //        slot the same wiki line now resolves to `Enhancement Bonus (Armor)`,
  //        the spelling 1,234 armour records actually carry. The withdrawal was
  //        the right call on a slot-blind join and is obsolete under a slot-keyed
  //        one — so the quarantine entries are removed, not left as scar tissue.
  //
  //   64 + 5 = 69. The previous line's "+16 Elemental Resistances" is unchanged and
  //   already counted in the 45,311 this builds on.
  // 397c673 — 45,671 not 45,380: +291, the affix population the refreshed snapshot
  // carries. 60 genuinely new items (20 of them the raid), 40 new Legendary Green
  // Steel rows, and the ML36 augment tier now arriving natively instead of through
  // our retired shard. A pool SIZE moving on a snapshot refresh is expected; what
  // must not move silently is the eligible count, asserted just below.
  // c36b45e (#871) — 45,665 not 45,671: -6 net, reconciled exactly. Raw affixes
  // 44,691 -> 44,679 (-12): -89 inert `Upgradeable - *` / `Upgradeable Item` marker
  // affixes upstream moved from the affix list to crafting keys, +77 on the new
  // Night Revels and Lahar records; `Sneak Attack Bonus` -> `Deception` nets 0
  // (-36/+36). Then +6 generated `Ghostly` components (see the 847 above).
  // #876 — 45,692: +27. The three Solar Gem of Spell Critical Damage tiers each
  // carried one `Spell Critical Damage` affix and now carry the ten element
  // Intensities it expands into (3 x 9). Nothing else moved.
  // #879 — 45,872: +180, exactly the post-normalize affix count of the 24
  // `[Upgraded]` raid-item twins (src/upgraded_items.py). Measured on those
  // records alone, so the delta is theirs and nothing else moved.
  // #884 — 45,873: +1, the Void Lore 15 Wretched Twilight [Upgraded] now carries
  // (it was quarantined in #879). Nothing else moved.
  // #895 — 45,876: +3, the Finesse carriers' Dexterity (gap corrections). Nothing else.
  // #874 — 45,906: +30, the six supplement Spectral weapons x their five affixes.
  // #901 — 45,775: -131, exactly the post-normalize affix count of the 82 retired
  // Epic Lunar/Solar gems (every one unreleased: a red link on the wiki), measured
  // on those records alone in the pre-#901 build. Nothing else moved.
  // #953: four Slice/Dice Boolean set flags became membership; no override-eligible affix changed.
  // #928 — 45,844: +73, exactly 144 components replacing 71 compound
  // records on 41 items. All other normalized affixes are identical to base.
  // #928: four canonical component rows on each of three Luminous Truth staves.
  // Their six source rows now share the provenance of their components.
  // #928: one typed Fire Intensity grant on Staff of the Summer Solstice.
  // #928: 32 Wiki-matched Blight and Moonlit component grants on 12 items.
  // Six origin-specific copies add 25 affixes; seven unqualified entries are removed.
  // The 18 legacy Cove tiers add 224 normalized affixes, including 56 overridable item affixes.
  // #1103 restores the separately engraved Melee Alacrity on the two lower Swiftness tiers.
  // #1107 adds 25 generated Heroism components and one engraved Smite Evil charge.
  // #1169 adds three derived Poison Lore components from Insightful Void Lore.
  // #1173 and #1174 remove 273 tier headings and 52 acquisition placeholders.
  // The 19 Cannith armors add 117 fixed grants (85 eligible worn magnitudes).
  // #1181 adds 76 worn grant rows, including three Boolean spell presences.
  // #1184/#1185 restore 23 typed magnitudes and 13 named proc presences.
  // #1190 derives twelve Poison Lore components from fixed Equipment Void Lore.
  // #1123 adds nine fixed Boolean grants across three Fell Shivs; #1225 adds one Poison component.
  // #1269 moves the Horn’s no-effect Summon Raptor row from Bool to display metadata.
  // #1280 also moves Skybreaker’s no-effect inscription to display metadata.
  // #1299 and #1300 offset. #1307 removes one row and #1308 removes three.
  // #1311 adds twenty-five derived damage components; #1312 attributes one Bluff component.
  // #1321 adds the printed Bluff component on Rahl's Might.
  // #1347 adds the Poison Lore companion on the base and upgraded Shroud.
  // #1435 adds a derived Poison Lore companion to Pale Rod and Skull Fetish Mask.
  // #1460 moves the Broken Music Box guard to display text. This Bool was never overridable.
  // #1464 removes one Bool placeholder and one null-type CL fragment. Neither was overridable.
  // #1462 moves one overridable worn rank on Legendary Conduit to a warning.
  // Total, override-eligible and item counts each decrease by exactly one.
  // #1467 removes nine None and three blank Bool placeholders. None were overridable.
  // #1471 adds one derived Poison Lore component to Death’s Touch.
  // #1338 adds six derived Whisperchain damage components. Their via labels
  // exclude them from the independent override-eligible counts below.
  // #1477 moves the heroic Wallwatch Tendon Slice to a warning. The worn
  // grant was overridable, so total, eligible and item each decrease by one.
  // #1340 adds four Bool presences via Legendary Mineral, none independently overridable.
  // #1332 adds two derived Metalline presences via Murderous Edge, neither overridable.
  // #1337 adds two named maximum-SP components without editable bonus types.
  assert.strictEqual(total, 46381 + 6 - 1 + 4 + 2 + 2, "post-normalize pool size");
  // 20,578 not 20,774: the earlier figure was derived with a `via`-only test,
  // which counts the unstamped composite components (161 then, 565 now) as engraved. Applying all
  // five classes through the real predicate is what produces this number.
  // 20,641 not 20,578 since #313: +63, the non-presence half of the same overlay.
  // This one SHOULD move, and it is worth saying why rather than just re-pinning it.
  // `isEligible` marks an affix as able to carry a player bonus-type override (#88),
  // and an overlay affix must be exactly as overridable as a natively-parsed one — it
  // is a native-shaped affix that happens to have reached the record from a shard.
  // It matters more here than usual: the wiki states these magnitudes and never their
  // bonus types, so the type was sourced from a parsed sibling rather than read off
  // the page, and the override is the player's recourse if a sibling ever mistypes
  // one. The remaining 45 of the 108 are Bool presences, which are ineligible by rule
  // 1 and correctly absent from this count.
  // 20,638 not 20,641 since #597: MINUS 3, and the direction is the point. The three
  // `Swiftness` affixes were bare and therefore override-eligible; they are now
  // `Movement Speed` carrying `via: Swiftness`, which makes them EXPANSIONS — and a
  // generated component is not independently overridable, by the same rule that keeps
  // composite components out of this count. The two new alacrity affixes are likewise
  // expansions and add nothing here. So the total gained 2 while eligible lost 3, which
  // is only coherent if the rename really did convert bare affixes into provenanced
  // ones — the check that the fix expanded rather than merely relabelled.
  // 20,646 not 20,638 since #619: PLUS 8, and the direction is again the point.
  // Eight `Magical Efficiency` affixes were `Bool` — presence, ineligible by rule 1
  // and correctly absent from this count. They engrave {{Power Store}}, whose
  // magnitude lives in the template BODY rather than a parameter, so gear-planner's
  // structural read had nothing to read and emitted presence. Corrected to
  // `Enhancement | 10` from the wiki, they become ordinary engraved magnitudes and
  // therefore override-eligible, exactly as any natively-parsed affix of that shape
  // is. So this is the same movement #597 made in reverse: there a bare affix became
  // an expansion and LOST eligibility; here a presence became a magnitude and GAINED
  // it. A retype that did not move this number would mean the affix never reached the
  // eligible predicate at all.
  // 20,750 not 20,646 since #631: PLUS 104, from 81 Epic (ML 20) Lunar/Solar gems
  // the upstream crafting dump does not carry. They bring 121 affixes; 104 are
  // override-eligible and 17 are not, and the 17 are the interesting half — they
  // are EXPANSIONS (`Spell DCs` fans into seven school Focuses, `Spellpower` into
  // its element siblings), which carry `via` and are ineligible by rule 5 like any
  // generated component. So the split is itself a check that the umbrella
  // machinery picked the new gems up exactly as it does their Heroic siblings; a
  // clean +121 here would have meant the expansions never fired.
  // 20,753 since #640: +3, one `Wizardry` affix on each `Solar Gem of Arcana`
  // tier. A clean one-affix-per-record family, so the delta equals the record
  // count exactly — unlike #631's, where the umbrella expansions made it not.
  // 20,739 since #649: MINUS 14, and this is the one delta in this census that is
  // a LOSS of override eligibility rather than a gain. Renaming `Undying` onto the
  // mechanic name stamps `via` on all 14 records engraved with it (12 items, 2
  // augments), and rule 5 makes any `via`-carrying affix ineligible. So a player
  // can no longer hand-override those 14 — the same trade #632, #615 and #639
  // already made for `Weighty Asset`, the five curses and the two drains, for the
  // same reason: `via` means "the name on the card is not the name of the stat",
  // and an override keyed on the engraved name would address a stat that no longer
  // exists. Worth stating plainly because it is a real, if small, capability the
  // rename costs.
  // 20,699 since #192: MINUS 40, the same movement #649 made for `Undying`. The
  // 40 folded `Command` affixes were engraved and override-eligible; everything
  // that replaced them carries `via` and is ineligible by rule 5. A player who
  // wants to retype a Command item's skill bonus now does it on the record's own
  // engraved sibling (Coin Belt's Haggle, the Helms' Intimidate), which is what
  // the card names.
  // 20,696 since #214: MINUS 3, the same three affixes — they were engraved
  // and overridable, and now they do not exist.
  // 20,516 since #717/#718: MINUS 180, the same movement #649 and #192 made —
  // exactly the 180 engraved umbrella affixes above. They were overridable; every
  // one of their 2,146 replacements carries `via` and is ineligible by rule 5. A
  // player who wants to retype Katra's Wit's Insight skill bonus can no longer do
  // it on the ring's `Alluring Skills Bonus` line, because that line no longer
  // exists; the card names the five skills it became.
  // 20,514 not 20,516 since #724: -2, the same two rows losing their engraved
  // status — the mirror of the +2 above, for the reason the -182 note gives.
  // 20,496 not 20,514 since #714: -18, with the TOTAL unchanged — a third
  // ledger shape beside the two above. `Dragon's Edge` is RENAMED into
  // `Armor-Piercing`, not expanded into components: one affix in, one affix out,
  // so the pool size cannot move. What moves is engraved-ness — the renamed
  // affix carries `via`, so its 18 carriers lose an overridable row each.
  // Expansion changes both counts in opposite directions; a rename changes only
  // this one.
  // #784 — 20,512 not 20,496: +16, the SAME sixteen as the pool size above, and
  // both counts moving together is the point. A composite expansion (#746) moves
  // the pool and NOT eligibility, because a derived component is not engraved; an
  // overlay admitting real engraved affixes moves both. These sixteen are typed,
  // engraved Elemental Resistances on the Cannith weapons, so they are overridable
  // exactly as a natively-parsed one is.
  // #792 — 20,576 not 20,507: +69, the SAME sixty-nine as the pool size above, and
  // the two moving together by the identical amount is the check, not a
  // coincidence to re-pin. An `Enhancement Bonus` restored by a slot-keyed join is
  // an engraved affix with a real bonus type, so it lands in both populations;
  // had only the pool moved, the join would be minting something underived.
  // 397c673 — 20,653 not 20,576: +77 engraved eligible affixes from the refreshed
  // snapshot (raid loot, the 40 new Green Steel rows, the natively-arriving ML36
  // augment tier). The pool moved +291 on the same refresh, so the two no longer
  // move by an identical amount as they did for the #792 slot-keyed join — that
  // identity was the signature of THAT change, not an invariant: a snapshot that
  // adds Bool/untyped affixes grows the pool without growing the eligible set.
  // c36b45e (#871) — 20,680 not 20,653: +27, every one a typed affix on the new
  // U81.4 Night Revels gear (+8 Enhancement Bonus (Weapon), +2 each of Nullification,
  // Void Lore, Necromancy Focus, False Life, Armor Class, ...). `Sneak Attack Bonus`
  // -> `Deception` moves 36 affixes between names and nets 0. No existing affix
  // changed eligibility; measured per name against the pre-refresh build.
  // #876 — 20,677: -3, all augments (cross-checked by category below). Those three
  // gem affixes were engraved and override-eligible; their expansion components
  // carry a `via` provenance stamp and are ineligible by rule, exactly as Potency's are.
  // #879 — 20,740: +63, exactly the eligible affixes on the 24 `[Upgraded]`
  // twins (measured on those records alone). Their engraved affixes are as
  // overridable as their base's; nothing else moved.
  // #884 — 20,741: +1, that same engraved Void Lore affix.
  // #895 — 20,744: +3, those three Dexterity affixes, overridable like any native one.
  // #874 — 20,750: +6, each supplement weapon's Enhancement Bonus (its four Bool
  // procs are ineligible by rule).
  // 20,646 since #901: MINUS 104, the eligible share of those 131 affixes,
  // measured on the 82 records alone in the pre-#901 build.
  // 20,648 since #907 tier 3: +2, the Distant Incite on both Cloaks of the
  // Crownblade, which gear-planner left untyped and our own wiki harvest types as
  // the Enhancement bonus the template renders. Nothing else changed eligibility.
  // #928 — 20,577: -71. Every replaced compound was engraved/eligible;
  // all 144 components carry via and are ineligible under existing rule 5.
  // These are generated components, so none becomes individually overridable.
  // 19 Wiki-matched retained names now share provenance with their component grants.
  // Only Blackstone’s engraved Equipment spell power is eligible for a bonus-type override.
  assert.strictEqual(eligible, 20543, "engraved, eligible affixes");
  // item 13,611 not 13,548 since #313: +63, and the independent cross-check on the
  // line above. The overlay covers 33 WORN Cannith variants and no weapon or augment,
  // so the whole eligible delta must land in `item` and the other two must not move at
  // all. They do not. (The 64 weapon variants with the same upstream gap are the
  // deferred half — if they ever land, `weapon` is where they will show up.)
  // augment 914 not 917 since #597: -3, and `item` and `weapon` do not move at all.
  // That is the independent cross-check — the three affixes that lost override
  // eligibility are all on AUGMENTS (the Topaz of Swiftness tiers), so the whole delta
  // must land in this one category. It does.
  // item 13,618 / weapon 6,114 since #619: +7 and +1, augment UNCHANGED — the
  // independent cross-check on the +8 above. Seven of the eight carriers are worn
  // items (five Cormyrian Green Dragon* armors, two Green Dragonscale Bracers) and
  // the eighth is `Staff of the Petitioner`, a weapon. No augment carries the affix,
  // so `augment` must not move, and it does not. Had the delta landed anywhere else,
  // the retype would have reached records other than the eight it names.
  // augment 1,018 since #631: +104, with `item` and `weapon` UNCHANGED — the
  // independent cross-check. Every record the tier-gap shard adds is an augment, so
  // the whole delta must land in one category, and it does.
  // augment 1,021 since #640: +3, with item and weapon UNCHANGED again — the same
  // cross-check, and the same reason: every record the tier-gap shard adds is an
  // augment.
  // item 13,606 / augment 1,019 since #649: -12 and -2, weapon UNCHANGED — the
  // independent cross-check on the -14 above. No weapon is engraved `Undying`, so
  // the whole loss must split across the other two categories, and it does. The
  // augment half is the two `Undying Sapphire` tiers.
  // item 13,570 / weapon 6,109 since #214: -2 / -1 (the Morion and the Epic
  // Deific Diadem are worn, the Staff of Irian is a weapon); augment unchanged.
  // item 13,572 / weapon 6,110 / augment 1,017 since #192: -34 / -4 / -2, the 40
  // Command carriers by category (34 worn, 4 weapons, 2 augments) — the
  // independent cross-check on the -40 above.
  // item 13,403 / weapon 6,100 / augment 1,013 since #717/#718: -167 / -9 / -4,
  // the 180 umbrella carriers by category (Good Luck alone is 57 / 7 / 4; the
  // four augments are the Sapphire of Good Luck tiers) — the independent
  // cross-check on the -180 above.
  // item 13,401 not 13,403 since #724: -2, both `Mighty Skills Bonus` rows sit
  // on one worn item (The Repulsor Boots, at Insight and Quality); weapon and
  // augment unchanged.
  // weapon 6,082 not 6,100 since #714: -18, and ALL of it on weapons — every
  // Dragon's Edge carrier is a weapon, which is the independent cross-check on
  // the -18 above. item and augment unchanged.
  // #784 — weapon 6,098 not 6,082: +16, and it CONFIRMS A PREDICTION this test
  // already carried. The #313 note above says of the deferred weapon half: "if they
  // ever land, `weapon` is where they will show up." They landed, and every one of
  // the 16 is in `weapon` with `item` and `augment` unmoved — the independent
  // cross-check on the +16 in the two counts above.
  // #792 — item 13,401 not 13,396 (+5) and weapon 6,162 not 6,098 (+64). This is
  // the sharpest cross-check in the file on the slot-keyed join, because the two
  // numbers are predicted SEPARATELY and by different populations:
  //
  //   +5  on `item`  — the five Mournlode Docents, which are ARMOR hosts. Restored
  //                    as `Enhancement Bonus (Armor)`, the spelling their own slot
  //                    uses. (#784 had withdrawn them; a slot-blind join could not
  //                    tell which of the two spellings an Armor host wanted.)
  //   +64 on `weapon` — the 80 weapons less the 16 already carrying it natively.
  //
  //   5 + 64 = the 69 in both counts above, and NOTHING lands in `augment`, which
  //   has no Cannith tier entries at all. Had the join simply pattern-matched the
  //   3,325-to-2 majority onto every host, the armour five would have come back
  //   spelled `(Weapon)` and this line would still read 13,401 — the split is what
  //   distinguishes reading the slot from guessing the winner.
  // 397c673 — item 13,418 (+17), weapon 6,223 (+61), augment 1,012 (-1). The three
  // deltas sum to +77, which is exactly the eligible move asserted above, and that
  // sum is the cross-check rather than the individual numbers: a category moving
  // without the total moving with it would mean a record changed CATEGORY rather
  // than the roster growing. The weapon share is the largest because most of the
  // refresh's new items are weapons — the ten raid weapons plus the Mindcleaver /
  // Shadowblade / Thorn Blade level families and the Legendary pirate set — and
  // because gap_corrections restored weapon affixes the [Crafted] collapse dropped.
  // c36b45e (#871) — item +17, weapon +10, augment UNCHANGED: the +27 above splits
  // across the new Night Revels worn gear and weapons, and the four new Lahar Rubies
  // carry only Bool presences (ineligible by rule 1), so `augment` cannot move.
  // #876 — augment -3, item and weapon UNCHANGED: the three gems are augments.
  // #879 — item +46, weapon +17, augment UNCHANGED: the +63 above, split exactly as
  // it splits on the `[Upgraded]` twins alone (none of them is an augment).
  // #884 — item +1: the affix is on a cloak.
  // #895 — weapon +3, item and augment UNCHANGED: all three Finesse carriers are weapons.
  // #874 — weapon +6, item and augment UNCHANGED: all six supplement records are weapons.
  // augment 905 since #901: -104, item and weapon UNCHANGED — every retired record
  // is an augment, so the whole loss must land in one category, and it does.
  // item 13,484 since #907 tier 3: +2, weapon and augment UNCHANGED — both Cloaks
  // of the Crownblade are worn, so the whole +2 above must land in `item`, and it does.
  // #928 — item -41, weapon -30, augment unchanged: the 71 old compound
  // affixes counted by carrier category through the actual isEligible predicate.
  assert.deepStrictEqual(byCat, { item: 13647, weapon: 5987, augment: 909 });
});

test("chained overrides do not clobber the catalog type", () => {
  // Two individually-legal overrides where one's `to` is the other's `from`.
  // Artemist's Aegis carries Fortitude Save 4 under both Resistance and Insight.
  const run = (order) => {
    const p = loadPool();
    const v = p.items.find((x) => x.variant_id === "Artemist's Aegis (level 5)");
    const at = (t) => v.affixes.find((x) => x.name === "Fortitude Save" && x.type === t);
    const A = { ...O.overrideKey(v, at("Resistance")), to: "Insight" };
    const B = { ...O.overrideKey(v, at("Insight")), to: "Quality" };
    const rep = O.applyOverrides(p, order === "fwd" ? [A, B] : [B, A]);
    const after = v.affixes.filter((x) => x.name === "Fortitude Save").map((x) => x.type);
    O.withdrawOverrides(p);
    const restored = v.affixes.filter((x) => x.name === "Fortitude Save").map((x) => x.type);
    return { counts: rep.applied.map((x) => x.count), after, restored };
  };
  const fwd = run("fwd"), rev = run("rev");
  assert.deepStrictEqual(fwd.counts, [1, 1], "neither override captures the other's affix");
  assert.deepStrictEqual(fwd.restored, ["Resistance", "Insight"],
    "withdraw restores the CATALOG types, not an intermediate override's");
  assert.deepStrictEqual(fwd, rev, "and the result is independent of the order added");
});

test("resolveMatch is independent of whether the pool is currently applied", () => {
  const p = loadPool();
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const o = { ...O.overrideKey(v, a), to: "Enhancement" };
  assert.strictEqual(O.resolveMatch(p, o).state, "active", "before apply");
  O.applyOverrides(p, [o]);
  assert.strictEqual(O.resolveMatch(p, o).state, "active",
    "a LIVE override must not read as `satisfied` — that would tell the player to " +
    "discard the override that is doing the work");
});

test("the override stamp never widens what an affix serializes", () => {
  const p = loadPool();
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const keysBefore = Object.keys(a).join(",");
  O.applyOverrides(p, [{ ...O.overrideKey(v, a), to: "Enhancement" }]);
  const stamped = v.affixes.find((x) => x.name === "Armor Class");
  assert.strictEqual(Object.keys(stamped).join(","), keysBefore,
    "solver.js hands out live pool references and `chosen` is persisted, so a " +
    "stamped affix must not carry the stamp into a saved character");
  assert.ok(!JSON.stringify(stamped).includes(O.OVERRIDE_FROM));
  assert.strictEqual(O.catalogTypeOf(stamped), "Armor", "still readable by direct access");
});

test("applyOverrides refuses an override whose target became ineligible", () => {
  const p = loadPool();
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const o = { ...O.overrideKey(v, a), to: "Enhancement" };
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.via = "Potency"; });
  O.classifyPool(p);
  const rep = O.applyOverrides(p, [o]);
  assert.deepStrictEqual(rep.applied, [], "nothing applied");
  assert.strictEqual(rep.ineligible.length, 1, "and it is reported as ineligible");
  assert.strictEqual(v.affixes.find((x) => x.name === "Armor Class").type, "Armor",
    "the pool is untouched");
});

test("eligibleAffixes returns the correct non-empty subset", () => {
  const v = pool.items.find((x) => (x.affixes || []).some((a) => O.isEligible(a))
    && (x.affixes || []).some((a) => !O.isEligible(a)));
  assert.ok(v, "an item mixing eligible and ineligible affixes exists");
  const got = O.eligibleAffixes(v);
  assert.ok(got.length > 0 && got.length < v.affixes.length, "a proper subset");
  assert.ok(got.every((a) => O.isEligible(a)));
});

test("the generator marks composite components, so provenance is read not inferred", () => {
  let marked = 0;
  for (const v of pool.items) for (const a of v.affixes || []) {
    if (a._compositeOf) { marked++; assert.strictEqual(O.isEligible(a), false); }
  }
  // 565 not 561 since #313 — the same four `Blurry`-derived components as above, and
  // the assertion inside the loop is the one that matters: each is still marked and
  // still ineligible, so the overlay minted no unmarked composite.
  // 589 not 565 since #741 — `Shadow Striker`'s 24, and again the in-loop assertion
  // is the one that matters: each is marked and ineligible, so the new composite
  // minted no unmarked component.
  // 837 not 589 since #746 — the 248 from `Dusk` and `Ghostly`, and as with the two
  // moves before it the in-loop assertion is the one that matters: each new
  // component is marked and ineligible, so the ruling minted no unmarked component.
  // 397c673 — 841 not 837: +4 from the raid items; see the sibling assertion.
  // c36b45e (#871) — 847: +6 `Ghostly` components; see the sibling assertion.
  // #879 — 849: +2, Wretched Twilight [Upgraded]'s `Ghostly`; see the sibling assertion.
  assert.strictEqual(marked, 874, "every generated composite component carries the mark");
  const one = pool.items.flatMap((v) => v.affixes || []).find((a) => a._compositeOf);
  assert.ok(!Object.keys(one).includes("_compositeOf"), "and the mark is non-enumerable");
});


// #88 U5 (R23/AE8) — the pool is ONE object shared by every character, so a
// character switch is a full rebuild of the overlay, not an increment. This is
// the mechanism the wizard's load path drives: assign the new list, re-apply.
test("switching characters leaves no trace of the previous one's overrides", () => {
  const p = loadPool();
  const catalog = new Map();
  for (const v of p.items) for (const a of v.affixes || []) catalog.set(a, a.type);

  const robe = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const ac = robe.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const aegis = p.items.find((x) => x.variant_id === "Artemist's Aegis (level 5)");
  const fort = aegis.affixes.find((x) => x.name === "Fortitude Save" && x.type === "Resistance");

  const A = [{ ...O.overrideKey(robe, ac), to: "Enhancement" }];
  const B = [{ ...O.overrideKey(aegis, fort), to: "Quality" }];

  O.applyOverrides(p, A);
  assert.strictEqual(robe.affixes.find((x) => x.name === "Armor Class").type, "Enhancement",
    "A is in force");

  // Character switch: B's list replaces A's.
  const rep = O.applyOverrides(p, B);
  assert.deepStrictEqual(rep.applied.map((x) => x.variant_id), ["Artemist's Aegis (level 5)"]);
  let leaked = 0;
  for (const v of p.items) for (const a of v.affixes || []) {
    const expected = (v === aegis && a === fort) ? "Quality" : catalog.get(a);
    if (a.type !== expected) leaked++;
    if (O.catalogTypeOf(a) !== undefined && !(v === aegis && a === fort)) leaked++;
  }
  assert.strictEqual(leaked, 0, "no affix carries A's type or A's stamp once B is loaded");

  // …and a character with none restores the catalog outright.
  O.applyOverrides(p, []);
  for (const v of p.items) for (const a of v.affixes || []) {
    if (a.type !== catalog.get(a)) assert.fail(`${v.variant_id} / ${a.name} did not return to the catalog type`);
  }
});


// ---- #88 U6 (R8) — crafted-pool override keying -----------------------------
// Crafted options live outside item variants and no pool entry carries a name
// that is both present and unique — all 48 `seal` and all 74 `nearly_complete`
// rows carry none — so they are addressed by a composed key instead.

test("#88 U6: every eligible pool row is addressable, and keys are unique across all seven channels", () => {
  const p = loadPool();
  const seen = new Map();
  let rows = 0, channels = new Set();
  O.eachPoolAffix(p, (rec) => {
    rows++; channels.add(rec.channel);
    const prior = seen.get(rec.key);
    if (prior) {
      // A collision is only legal when the two rows are indistinguishable — R2
      // says those retype together. Anything else would silently retype an
      // occurrence the player never selected.
      assert.deepStrictEqual(rec.affix, prior,
        `pool key ${rec.key} addresses two DIFFERENT rows`);
    }
    seen.set(rec.key, rec.affix);
  });
  assert.deepStrictEqual([...channels].sort(), [
    "dino_inserts", "legendary_green_steel", "nearly_complete", "nearly_complete_per_item",
    "seal", "slavers", "viktranium",
  ], "all seven channels are walked (#687 folded the two Legendary Green Steel channels into one; #766 added slavers)");
  // #423 re-ratification — was 976 / 894. The ruling that R7's load-generated
  // exclusion reaches the crafted channels removed exactly the 278 rows carrying
  // a `via` expansion receipt: 184 viktranium, 54 dino_inserts, 40 nearly_complete.
  // 976 - 278 = 698. Re-ratified deliberately against the built pool, not accepted
  // as an incidental diff.
  // #283 re-ratification — was 698 / 678. Deriving the `(quarterstaff)` sibling
  // pools added exactly four dino_inserts records (the entries that DIFFER from
  // their base twins: Iridiscent Fang; Brightscale, Iridiscent Scale,
  // Shadowscale), and they contribute 7 eligible rows and 4 distinct keys.
  // Measured per record rather than inferred from the totals — 2 + 2 + 1 + 2;
  // the rest of their affixes are `via`-stamped spell-focus and spellpower
  // expansions, which R7 excludes. Attributed by rebuilding the population with
  // the four records removed: it returns to 698 / 678 exactly, so nothing else
  // moved.
  // #194 re-ratification — was 705 / 682. Making the green_steel pool reachable
  // ended its exemption from the in-option expansion pass: its 18 ability-skills
  // umbrella affixes (`Charisma Skills +22 Competence`, ...) now expand into
  // `via`-stamped component skills, which R7 excludes exactly as it excludes the
  // 278 Viktranium / dino / Nearly Complete receipts above. Measured per channel:
  // green_steel 100 -> 82 eligible rows, every other channel unchanged, and the 18
  // umbrella-named rows are the whole difference (0 `* Skills` stats remain).
  // #766 re-ratification — was 687 / 664. The eight Slaver's pools add 184
  // options; the two Suffix `Resistance` umbrellas expand into six `via`-stamped
  // save rows, which R7 excludes exactly as it excludes the receipts above, and
  // the umbrella rows themselves are gone — so 184 - 2 - 2 = 180 eligible rows.
  // 397c673 — 900 not 867: +33 eligible pool rows, from the 40 Legendary Green
  // Steel skill-group options the refresh added (the remainder are `via`-stamped
  // component skills, which R7 excludes exactly as it excludes the receipts above).
  // #1000 and #1013 add six ability rows per host, each with its own override key.
  // #1072 makes four previously numeric LGS guards per tier presence-only.
  // #1085 adds one independently addressable sneak damage grant per Dolorous Deception tier.
  // #1091 adds two addressable Enhancement skills to each Ghostly insert tier.
  // #1096 adds the Fang sneak damage and both Horn stealth skills.
  assert.strictEqual(rows, 909, "the eligible pool-row population");
  // 397c673 — 877 not 844: +33, matching the +33 eligible rows above exactly, so
  // every one of the new Green Steel rows is addressable under its own key.
  assert.strictEqual(seen.size, 886, "distinct keys");
});

test("#88 U6: three same-stat seal entries at different bonus types get three distinct keys", () => {
  const p = loadPool();
  const keys = [];
  O.eachPoolAffix(p, (rec) => {
    if (rec.channel === "seal" && rec.affix.stat === "Charisma"
        && rec.entry.seal_type === "Gloom") keys.push(rec.key);
  });
  // Gloom / equipment-accessories / Charisma exists at Enhancement 15, Insight 7,
  // and Quality 3 — three distinguishable occurrences, not one.
  assert.strictEqual(keys.length, 3, "three occurrences");
  assert.strictEqual(new Set(keys).size, 3, "and three keys — dropping type and value would merge them");
});

test("#88 U6: a nameless seal and a nameless nearly_complete row are both addressable", () => {
  const p = loadPool();
  const byChannel = {};
  O.eachPoolAffix(p, (rec) => { (byChannel[rec.channel] = byChannel[rec.channel] || []).push(rec); });
  for (const ch of ["seal", "nearly_complete"]) {
    const some = byChannel[ch][0];
    assert.ok(some.key && typeof some.key === "string", `${ch} rows carry a key`);
    assert.ok(some.key.startsWith(ch + "||"), "the key names its channel first");
  }
  assert.ok(byChannel.nearly_complete_per_item.every((r) => r.host),
    "the per-item pool is host-scoped, so its key carries the host");
});

test("#88 U6 (AE15): an override on a crafted option applies wherever that option is offered", () => {
  const p = loadPool();
  let target = null;
  O.eachPoolAffix(p, (rec) => {
    if (!target && rec.channel === "seal" && rec.affix.stat === "Charisma"
        && rec.affix.bonus_type === "Insight") target = rec;
  });
  assert.ok(target, "a seal Charisma Insight row exists");
  const o = Object.assign({}, O.poolOverrideKey(target), { to: "Quality" });
  const rep = O.applyOverrides(p, [o]);
  assert.strictEqual(rep.applied.length, 1, "the crafted override applied");
  assert.ok(rep.applied[0].count >= 1, "…to every occurrence sharing the key");
  let stillInsight = 0, nowQuality = 0;
  O.eachPoolAffix(p, (rec) => {
    // catalogKey, not key: the live key moved when the type did, which is exactly
    // why the declaration is keyed on the catalog's type and read through the stamp.
    if (rec.catalogKey !== o.pool_key) return;
    if (rec.affix.bonus_type === "Insight") stillInsight++;
    if (rec.affix.bonus_type === "Quality") nowQuality++;
  });
  assert.strictEqual(stillInsight, 0, "no occurrence of the keyed option kept the catalog type");
  assert.ok(nowQuality >= 1);

  O.withdrawOverrides(p);
  const back = [];
  O.eachPoolAffix(p, (rec) => { if (rec.catalogKey === o.pool_key) back.push(rec.affix.bonus_type); });
  assert.deepStrictEqual(new Set(back), new Set(["Insight"]),
    "withdrawal restores the catalog type on the crafted row too");
});

// ---- #88 U7 (R25-R29) — the lifecycle over a whole override list ------------
// resolveOverrides runs U1's ladder (KTD8) across the list on load, so the app
// can disclose what happened to each one. Satisfied overrides are RETAINED, not
// deleted, so a reverted adoption returns them to suspended rather than being
// silently forgotten.

function robeOverride(p, to) {
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  return { v, a, o: { ...O.overrideKey(v, a), to: to || "Enhancement" } };
}

test("#88 U7 (AE7/R24): an unchanged catalog resolves every override active", () => {
  const p = loadPool();
  const { o } = robeOverride(p);
  const got = O.resolveOverrides(p, [o]);
  assert.strictEqual(got.length, 1);
  assert.strictEqual(got[0].state, "active");
  assert.strictEqual(got[0].reason, null, "nothing to prompt the player about");
  assert.strictEqual(got[0].override, o, "the entry carries its own override back");
});

test("#88 U7 (AE4/R27): a drifted type suspends and discloses what it moved to", () => {
  const p = loadPool();
  const { v, o } = robeOverride(p);
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Profane"; });
  const got = O.resolveOverrides(p, [o]);
  assert.strictEqual(got[0].state, "suspended");
  assert.strictEqual(got[0].reason, "drift");
  assert.strictEqual(got[0].now, "Profane", "the disclosure names the type upstream moved to");
});

test("#88 U7 (R28): a retired target suspends and names the retirement", () => {
  const p = loadPool();
  const { v, o } = robeOverride(p);
  v.affixes = v.affixes.filter((x) => x.name !== "Armor Class");
  assert.strictEqual(O.resolveOverrides(p, [o])[0].reason, "retired-target");
  const gone = { ...o, variant_id: "No Such Item At All" };
  assert.strictEqual(O.resolveOverrides(p, [gone])[0].reason, "retired-target");
});

test("#88 U7 (AE5/AE21/R25/R26): satisfied is retained, and a revert returns it to suspended", () => {
  const p = loadPool();
  const { v, o } = robeOverride(p, "Enhancement");
  // Upstream adopts the player's replacement type.
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Enhancement"; });
  let got = O.resolveOverrides(p, [o]);
  assert.strictEqual(got[0].state, "satisfied", "the catalog now says what the player said");
  assert.strictEqual(got[0].reason, null);
  assert.deepStrictEqual(got.map((g) => g.override), [o],
    "…and the override is still in the list — deleting it would lose the revert case below");

  // …then a later refresh moves it somewhere else entirely.
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Sacred"; });
  got = O.resolveOverrides(p, [o]);
  assert.strictEqual(got[0].state, "suspended");
  assert.strictEqual(got[0].reason, "drift");

  // …or back to the type the override was written against, which is active again.
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Armor"; });
  assert.strictEqual(O.resolveOverrides(p, [o])[0].state, "active");
});

test("#88 U7 (R29): a suspended override is never applied, so it cannot reach a solve", () => {
  const p = loadPool();
  const { v, o } = robeOverride(p);
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.type = "Profane"; });
  const rep = O.applyOverrides(p, [o]);
  assert.deepStrictEqual(rep.applied, [], "nothing applied");
  assert.strictEqual(rep.unmatched.length, 1, "and it is reported, not silently dropped");
  assert.strictEqual(v.affixes.find((x) => x.name === "Armor Class").type, "Profane",
    "the pool carries the catalog's drifted type, not the player's replacement");
});

test("#88 U7: an affix that became load-generated resolves ineligible-suspended", () => {
  const p = loadPool();
  const { v, o } = robeOverride(p);
  // The refresh converts the affix from engraved to expansion-generated at the
  // same name, type, and value — the exact-match test would call this active.
  v.affixes.filter((x) => x.name === "Armor Class").forEach((x) => { x.via = "Potency"; });
  O.classifyPool(p);
  const got = O.resolveOverrides(p, [o]);
  assert.strictEqual(got[0].state, "suspended");
  assert.strictEqual(got[0].reason, "ineligible", "offer delete only — there is nothing to re-confirm onto");
});

test("#88 U7 (R8): the ladder reaches a crafted override through its pool key", () => {
  const p = loadPool();
  let target = null;
  O.eachPoolAffix(p, (rec) => {
    if (!target && rec.channel === "seal" && rec.affix.stat === "Charisma"
        && rec.affix.bonus_type === "Insight") target = rec;
  });
  const o = { ...O.poolOverrideKey(target), to: "Quality" };
  assert.strictEqual(O.resolveOverrides(p, [o])[0].state, "active");

  // Applied is the steady state, so the ladder must read through the stamp here
  // exactly as it does for items.
  O.applyOverrides(p, [o]);
  assert.strictEqual(O.resolveOverrides(p, [o])[0].state, "active",
    "a LIVE crafted override must not read as satisfied");
  O.withdrawOverrides(p);

  // Upstream adopts it.
  target.affix.bonus_type = "Quality";
  assert.strictEqual(O.resolveOverrides(p, [o])[0].state, "satisfied");
  // …or moves it elsewhere.
  target.affix.bonus_type = "Sacred";
  const drifted = O.resolveOverrides(p, [o])[0];
  assert.strictEqual(drifted.reason, "drift");
  assert.strictEqual(drifted.now, "Sacred");
  // …or retires the row outright.
  p.seal = p.seal.filter((e) => e !== target.entry);
  assert.strictEqual(O.resolveOverrides(p, [o])[0].reason, "retired-target");
});

// ---- #88 U8 (R30) — the stale marker ---------------------------------------
// A displayed result is a claim about a specific set of overrides. When that set
// changes the claim is stale — marked, never silently re-solved.

test("#88 U8 (R30): the same set in a different order is not stale", () => {
  const A = { variant_id: "X", name: "Armor Class", from: "Armor", to: "Enhancement", count: 1 };
  const B = { pool_key: "seal||G||d||Charisma||Insight||7", name: "Charisma", from: "Insight", to: "Quality", count: 2 };
  assert.ok(O.sameOverrideSet([A, B], [B, A]), "declaration order is not part of the set");
  assert.ok(O.sameOverrideSet([], []), "two empty sets");
  assert.ok(O.sameOverrideSet(null, []), "absent and empty are the same set");
});

test("#88 U8 (R30/AE22): adding, removing, or re-aiming an override makes the set differ", () => {
  const A = { variant_id: "X", name: "Armor Class", from: "Armor", to: "Enhancement", count: 1 };
  const A2 = { variant_id: "X", name: "Armor Class", from: "Armor", to: "Sacred", count: 1 };
  const B = { variant_id: "Y", name: "Dodge", from: "Armor", to: "Quality", count: 1 };
  assert.ok(!O.sameOverrideSet([A], []), "created");
  assert.ok(!O.sameOverrideSet([], [A]), "deleted");
  assert.ok(!O.sameOverrideSet([A], [A2]), "re-aimed at a different replacement type");
  assert.ok(!O.sameOverrideSet([A], [B]), "a different affix entirely");
  assert.ok(!O.sameOverrideSet([A], [A, B]), "one added beside it");
});

test("#88 U8 (AE9/R30): a suspension changes the set, because it changes what applied", () => {
  // The set compared is what APPLIED, so an override that suspended between the
  // solve and now is absent from today's list — which is exactly the difference
  // that must mark the shown result stale rather than leaving it looking current.
  const A = { variant_id: "X", name: "Armor Class", from: "Armor", to: "Enhancement", count: 1 };
  assert.ok(!O.sameOverrideSet([A], []));
});

// review #2 — the replacement type is player-supplied text arriving from a saved
// character or an imported backup, and it is written onto the SHARED pool. The
// three reserved tokens are not bonus types at all: `Bool` means presence, `-`
// is the DR bypass qualifier, `Penalty` is sign-preserving. Writing one of them
// into an affix's type field makes a numeric affix read as a presence feature on
// every surface that renders it.
test("review #2: a reserved token is refused as a replacement type", () => {
  const base = { variant_id: "Aberrant Robe", name: "Armor Class", from: "Armor", value: "5" };
  for (const to of ["Bool", "Penalty", "-"]) {
    assert.ok(!O.isWellFormed({ ...base, to }), `${to} must not pass the load boundary`);
  }
  assert.ok(O.isWellFormed({ ...base, to: "Enhancement" }), "an ordinary type still passes");
  assert.ok(O.isWellFormed({ ...base, to: "Untyped" }),
    "…and so does the explicit Untyped token, which IS a real bucket (#235)");
});

test("review #2: a reserved token cannot reach the pool through applyOverrides", () => {
  const p = loadPool();
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const rep = O.applyOverrides(p, [{ ...O.overrideKey(v, a), to: "Bool" }]);
  assert.deepStrictEqual(rep.applied, [], "nothing applied");
  assert.strictEqual(rep.ineligible.length, 1, "and it is reported rather than silently dropped");
  assert.strictEqual(v.affixes.find((x) => x.name === "Armor Class").type, "Armor",
    "the pool still carries the catalog's type");
});

// review #9 — the load path builds ONE crafted-pool index per pass. Before this,
// both consumers walked all ~1,100 crafted rows per override, so a character's
// load cost scaled with overrides x pool rather than overrides + pool.
test("review #9: many crafted overrides cost one pool walk, not one each", () => {
  const p = loadPool();
  const targets = [];
  O.eachPoolAffix(p, (rec) => { if (targets.length < 40) targets.push(rec); });
  assert.strictEqual(targets.length, 40, "40 distinct crafted rows to override");
  const list = targets.map((t) => ({ ...O.poolOverrideKey(t), to: "Quality" }));

  const t0 = Date.now();
  const rep = O.applyOverrides(p, list);
  const resolved = O.resolveOverrides(p, list);
  const ms = Date.now() - t0;

  assert.strictEqual(rep.applied.length + rep.ineligible.length + rep.unmatched.length, 40,
    "every override is accounted for");
  assert.strictEqual(resolved.length, 40);
  // Generous ceiling: the point is to catch a regression to per-override walking,
  // which measured ~3ms x 40 x 2 consumers before the index. Not a benchmark.
  assert.ok(ms < 400, `40 crafted overrides took ${ms}ms — a per-override pool walk is back`);
  O.withdrawOverrides(p);
});

// ---------------------------------------------------------------------------
// #422 / #423 — two rulings from the review of #421, settled and now enforced.
// ---------------------------------------------------------------------------

test("#422: a sibling at the replacement type does not make an override satisfied", () => {
  // Two occurrences of one name+value under different types are reachable: 21
  // crafted key groups and 52 item variants carry that shape on the shipped
  // dataset. When the override's OWN occurrence has drifted and only a sibling
  // sits at the replacement, "the catalog adopted this, you can drop it" is a
  // false report about a correction that is still doing nothing.
  const pool = { items: [{ variant_id: "V", affixes: [
    { name: "Abjuration Focus", value: 1, bonus_type: "Enhancement" },
    { name: "Abjuration Focus", value: 1, bonus_type: "Sacred" },
  ] }] };
  const o = { variant_id: "V", name: "Abjuration Focus", value: 1, from: "Profane", to: "Enhancement" };
  const got = O.resolveMatch(pool, o);
  assert.strictEqual(got.state, "suspended", "a partial move is not satisfaction");
  assert.strictEqual(got.reason, "drift", "…it falls through to drift, which offers re-confirm");
  assert.ok(got.now, "and drift names what the occurrence moved to");
});

test("#422: satisfied still fires when the WHOLE occurrence set has moved", () => {
  const pool = { items: [{ variant_id: "V", affixes: [
    { name: "Abjuration Focus", value: 1, bonus_type: "Enhancement" },
    { name: "Abjuration Focus", value: 1, bonus_type: "Enhancement" },
  ] }] };
  const o = { variant_id: "V", name: "Abjuration Focus", value: 1, from: "Profane", to: "Enhancement" };
  const got = O.resolveMatch(pool, o);
  assert.strictEqual(got.state, "satisfied",
    "every occurrence adopted the replacement, so the override has nothing left to do");
});

test("#423: R7's load-generated exclusion reaches the crafted channels", () => {
  // 278 eligible crafted rows carried a `via` expansion receipt — 184 Viktranium,
  // 54 dino inserts, 40 Nearly Complete — so the identical affix was refused on an
  // item and offered in the pool. A universal expansion source produces every
  // sibling, which makes its type one catalog-level claim rather than a per-player
  // correction.
  assert.strictEqual(O.poolAffixEligible({ bonus_type: "Enhancement" }), true,
    "an ordinary crafted row is still overridable");
  assert.strictEqual(O.poolAffixEligible({ bonus_type: "Enhancement", via: "Viktranium" }), false,
    "an expansion-generated crafted row is not — same rule the item predicate applies");
});

// review #9 (correctness half) — the index is built over ALL rows, including the
// ineligible ones, so classification happens at the point of decision rather than
// by silent omission during the walk.
//
// The crafted `ineligible` rung used to be unreachable: crafted eligibility was
// decided purely on the type field, and the ladder consults eligibility only on
// rows still carrying the RECORDED type — so a moved type was drift by definition
// and an unmoved one eligible by definition. #423 settled the open question about
// `via`-carrying crafted rows in favour of excluding them, which is the non-type
// class that gives the rung a job.
test("review #9: a crafted row upstream re-typed to a reserved token is drift, and named", () => {
  const p = loadPool();
  let target = null;
  O.eachPoolAffix(p, (rec) => {
    if (!target && rec.channel === "seal" && rec.affix.bonus_type === "Insight") target = rec;
  });
  const o = { ...O.poolOverrideKey(target), to: "Quality" };
  target.affix.bonus_type = "Bool";            // a refresh reclassifies the row
  const got = O.resolveOverrides(p, [o])[0];
  assert.strictEqual(got.state, "suspended");
  assert.strictEqual(got.reason, "drift", "the type moved, so the ladder says so");
  assert.strictEqual(got.now, "Bool", "…and names what it moved to, however unusable");
  const rep = O.applyOverrides(p, [o]);
  assert.deepStrictEqual(rep.applied, [], "a suspended override contributes nothing (R29)");
});

// ---- #88 U10 (R3/R6) — what the creation picker offers ----------------------
// One predicate, shared by both creation surfaces. Indistinguishable occurrences
// present as ONE entry (R3) because they are genuinely one decision — R2 already
// says they retype together. Ineligible affixes are not offered at all, and an
// item with none offers no control rather than an empty picker (AE20).

test("#88 U10 (R3): indistinguishable occurrences present as one entry with a count", () => {
  const p = loadPool();
  // A variant carrying the same name+type+value twice: one decision, one row.
  const v = p.items.find((x) => {
    const seen = {};
    return (x.affixes || []).some((a) => {
      if (!O.isEligible(a, x)) return false;
      const k = `${a.name}||${a.type}||${a.value}`;
      if (seen[k]) return true;
      seen[k] = 1; return false;
    });
  });
  assert.ok(v, "the catalog has a variant with a duplicate eligible affix");
  const entries = O.pickerEntries(v);
  const dup = entries.find((e) => e.count > 1);
  assert.ok(dup, "the duplicate collapsed into one entry");
  assert.ok(entries.length < O.eligibleAffixes(v).length, "…so the picker is shorter than the affix list");
  assert.ok(dup.key && dup.key.variant_id && dup.key.name && dup.key.from,
    "and each entry carries a ready-to-use override identity");
});

test("#88 U10 (R6/AE11): only eligible affixes are offered", () => {
  const p = loadPool();
  const v = p.items.find((x) => (x.affixes || []).some((a) => O.isEligible(a, x))
    && (x.affixes || []).some((a) => !O.isEligible(a, x)));
  const entries = O.pickerEntries(v);
  const offered = new Set(entries.map((e) => e.name + "||" + e.from));
  for (const a of v.affixes) {
    if (O.isEligible(a, v)) continue;
    assert.ok(!offered.has(a.name + "||" + O.catalogTypeOrLive(a)),
      `${a.name} is ineligible and must not be offered`);
  }
});

test("#88 U10 (AE20): an item with no eligible affix yields no entries at all", () => {
  assert.deepStrictEqual(O.pickerEntries({ variant_id: "Empty", affixes: [] }), []);
  assert.deepStrictEqual(O.pickerEntries(null), []);
});

test("#88 U10: an entry already carrying an override says so rather than offering a duplicate", () => {
  const p = loadPool();
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const o = { ...O.overrideKey(v, a), to: "Enhancement" };
  const before = O.pickerEntries(v, []).find((e) => e.name === "Armor Class");
  assert.strictEqual(before.overriddenTo, null, "nothing declared yet");
  const after = O.pickerEntries(v, [o]).find((e) => e.name === "Armor Class");
  assert.strictEqual(after.overriddenTo, "Enhancement", "…and now the row names what it was set to");
});

test("#88 U10: the picker reads the CATALOG type, so an applied override does not shift the row", () => {
  const p = loadPool();
  const v = p.items.find((x) => x.variant_id === "Aberrant Robe");
  const a = v.affixes.find((x) => x.name === "Armor Class" && x.type === "Armor");
  const o = { ...O.overrideKey(v, a), to: "Enhancement" };
  O.applyOverrides(p, [o]);
  const e = O.pickerEntries(v, [o]).find((x) => x.name === "Armor Class");
  assert.strictEqual(e.from, "Armor", "the row still names what the catalog says");
  assert.strictEqual(e.overriddenTo, "Enhancement");
  O.withdrawOverrides(p);
});

test("#88 U10 (R8): a crafted pool row is offered through the same shape", () => {
  const p = loadPool();
  const entries = O.poolPickerEntries(p, "seal");
  assert.ok(entries.length > 0, "the seal channel offers rows");
  const e = entries[0];
  assert.ok(e.key.pool_key && e.key.name && e.key.from, "a ready-to-use pool identity");
  assert.strictEqual(e.channel, "seal");
  assert.ok(entries.every((x) => x.count >= 1));
  // The same collapse rule: byte-identical duplicate rows are one decision.
  const keys = entries.map((x) => x.key.pool_key);
  assert.strictEqual(new Set(keys).size, keys.length, "one entry per key");
});

// ---- #88 U11 (R34/R35) — one action set per lifecycle state ------------------
// The manager is the only place an override can be audited, re-confirmed, or
// deleted, so getting the action set wrong per state is not cosmetic: offering
// re-confirm on a retired target asks the player to confirm against an affix that
// no longer exists, and withholding it from a drifted one leaves delete as the
// only way out of a correction that is still true.
const _ovr = (over) => Object.assign(
  { variant_id: "Aberrant Robe", name: "Armor Class", from: "Armor", value: "5", to: "Enhancement" }, over || {});

test("#88 U11 (R35): re-confirm is offered ONLY on a drift-suspended row", () => {
  const rows = O.managerRows([
    { override: _ovr(), state: "active", reason: null, now: null },
    { override: _ovr({ name: "Dodge" }), state: "suspended", reason: "drift", now: "Profane" },
    { override: _ovr({ name: "PRR" }), state: "suspended", reason: "retired-target", now: null },
    { override: _ovr({ name: "MRR" }), state: "suspended", reason: "ineligible", now: null },
    { override: _ovr({ name: "Fortification" }), state: "satisfied", reason: null, now: null },
  ]);
  const by = Object.fromEntries(rows.map((r) => [r.override.name, r.actions]));
  assert.ok(!by["Armor Class"].includes("reconfirm"), "active: nothing to re-confirm against");
  assert.ok(by.Dodge.includes("reconfirm"), "drift: the one state re-confirm is for");
  assert.ok(!by.PRR.includes("reconfirm"), "retired target: no affix left to confirm against (AE6)");
  assert.ok(!by.MRR.includes("reconfirm"), "ineligible: delete only");
  assert.ok(!by.Fortification.includes("reconfirm"), "satisfied: the catalog already agrees");
});

test("#88 U11 (R34): every row can be deleted and can emit a report", () => {
  const rows = O.managerRows([
    { override: _ovr(), state: "active", reason: null, now: null },
    { override: _ovr({ name: "PRR" }), state: "suspended", reason: "retired-target", now: null },
  ]);
  for (const r of rows) {
    assert.ok(r.actions.includes("delete"), `${r.override.name} can always be deleted`);
    assert.ok(r.actions.includes("report"), "…and its correction report stays available (R18)");
  }
});

test("#88 U11: each row carries a plain-language state the player can act on", () => {
  const rows = O.managerRows([
    { override: _ovr(), state: "active", reason: null, now: null },
    { override: _ovr({ name: "Dodge" }), state: "suspended", reason: "drift", now: "Profane" },
    { override: _ovr({ name: "Fortification" }), state: "satisfied", reason: null, now: null },
  ]);
  const by = Object.fromEntries(rows.map((r) => [r.override.name, r.label]));
  assert.ok(/in force/i.test(by["Armor Class"]));
  assert.ok(/Profane/.test(by.Dodge), "drift names what upstream moved to");
  assert.ok(/no longer doing anything|catalog agrees/i.test(by.Fortification));
  assert.ok(rows.every((r) => r.label && !/undefined/.test(r.label)));
});

test("#88 U11: an empty list yields no rows, not a placeholder row", () => {
  assert.deepStrictEqual(O.managerRows([]), []);
  assert.deepStrictEqual(O.managerRows(null), []);
});


// ---------------------------------------------------------------------------
// #426 — the crafted creation surface. poolPickerEntries collapses a whole
// channel; a picker opens on ONE row and must offer only that row's affixes.
// ---------------------------------------------------------------------------

test("#426: a crafted row's picker offers that row's affixes, keyed to the pool", () => {
  const B = require("../web/browse.js");
  const p = loadPool();
  const opt = (p.viktranium || [])[0];
  assert.ok(opt, "the built pool carries viktranium options");
  const row = B.vikRow(opt);
  const entries = O.poolPickerEntriesFor(p, row, []);
  assert.ok(entries.length, "the row is servable");
  assert.ok(entries.length <= (row.affixes || []).length,
    "…and offers no more than the row displays — the disc addresses a GROUP, the row is one option");
  for (const e of entries) {
    assert.ok(typeof e.key.pool_key === "string" && e.key.pool_key,
      "entries are pool_key-shaped, which createOverride already accepts");
    assert.ok(e.key.pool_key.startsWith("viktranium||"), "keyed to the right channel");
  }
});

test("#426: matching is on discriminators, never on the synthesized title", () => {
  const B = require("../web/browse.js");
  const p = loadPool();
  const row = B.vikRow((p.viktranium || [])[0]);
  const before = O.poolPickerEntriesFor(p, row, []).length;
  // The title is lossy — it embeds a quarterstaff tag and falls back through
  // several sources. Rewriting it must not change what the picker can serve.
  row.variant_id = "something else entirely";
  assert.strictEqual(O.poolPickerEntriesFor(p, row, []).length, before,
    "the title is display text, not identity");
  // Removing the provenance, however, makes the row unaddressable.
  delete row.pool_provenance;
  assert.deepStrictEqual(O.poolPickerEntriesFor(p, row, []), [],
    "without provenance there is nothing to resolve against");
});

test("#426: the gate offers the control on exactly the rows the picker can serve", () => {
  // The invariant that keeps #424's fix intact in both directions. A group's
  // discriminators address many options while a row is one of them, so a
  // group-level gate answered "yes" for 80 of 445 rows whose own affixes were all
  // excluded — the control appeared and opened an empty picker, which is the false
  // offer #424 removed. The other direction matters too: a servable row with no
  // control is a capability silently withheld.
  const B = require("../web/browse.js");
  const p = loadPool();
  const idx = O.poolAddressable(p);
  const offeredButEmpty = [];
  const hiddenButServable = [];
  const sweep = (rows, build) => {
    for (const e of rows || []) {
      const row = build(e);
      const gated = O.isPoolAddressable(idx, row);
      const n = O.poolPickerEntriesFor(p, row, []).length;
      if (gated && n === 0) offeredButEmpty.push(row.variant_id);
      if (!gated && n > 0) hiddenButServable.push(row.variant_id);
    }
  };
  sweep(p.viktranium, B.vikRow);
  sweep(p.dino_inserts, B.dinoInsertRow);
  sweep(p.nearly_complete, B.ncRow);
  assert.deepStrictEqual(offeredButEmpty, [],
    "a row offered the control must have something to correct");
  assert.deepStrictEqual(hiddenButServable, [],
    "…and a row with something to correct must be offered it");
});

test("#426: the addressability index answers per row in O(1), and excludes the ineligible", () => {
  const p = loadPool();
  const idx = O.poolAddressable(p);
  assert.ok(Object.keys(idx).length > 0, "the index is populated");
  assert.strictEqual(O.isPoolAddressable(idx, null), false, "no row, not addressable");
  assert.strictEqual(O.isPoolAddressable(idx, { pool_provenance: null, affixes: [] }), false,
    "no provenance, not addressable");
  assert.strictEqual(O.isPoolAddressable(idx, {
    pool_provenance: { channel: "viktranium", disc: ["nope", "nope", "nope"] },
    affixes: [{ name: "Accuracy", type: "Competence", value: 8 }],
  }), false, "an unknown discriminator tuple is not addressable");
  // #423 excluded via-carrying rows from eligibility; the index is built from the
  // same walk, so a group whose affixes are all excluded is absent — which the
  // display row could not determine itself, since the projection drops `via`.
  let eligible = 0;
  O.eachPoolAffix(p, () => { eligible++; });
  assert.ok(eligible > 0 && Object.keys(idx).length <= eligible,
    "one token per addressable group, never more than the eligible population");
});


// ---- #687 — saved pool overrides on the two retired channels re-address ----
test("#687: a saved override on a retired Legendary Green Steel channel is re-addressed, everything else is untouched", () => {
  const tf = { pool_key: "thunder_forged||2||Melee Power||Artifact||25", name: "Melee Power", from: "Artifact", to: "Insight", value: "25" };
  const gs = { pool_key: "green_steel||T3 (Equipment)||Wizardry||Profane||151", name: "Wizardry", from: "Profane", to: "Enhancement", value: "151" };
  const item = { variant_id: "Some Item", name: "Strength", from: "Insight", to: "Quality", value: "3" };
  const modern = { pool_key: "legendary_green_steel||accessory||1||Constitution||Enhancement||8", name: "Constitution", from: "Enhancement", to: "Quality", value: "8" };
  assert.strictEqual(O.migrateOverride(tf).pool_key, "legendary_green_steel||weapon||2||Melee Power||Artifact||25");
  assert.strictEqual(O.migrateOverride(gs).pool_key, "legendary_green_steel||accessory||3||Wizardry||Profane||151");
  assert.strictEqual(O.migrateOverride(item), item, "an item override is the same object");
  assert.strictEqual(O.migrateOverride(modern), modern, "a modern pool key is the same object");
  assert.strictEqual(tf.pool_key, "thunder_forged||2||Melee Power||Artifact||25", "the saved record is not mutated");
  assert.ok(O.isWellFormed(O.migrateOverride(tf)) && O.isWellFormed(O.migrateOverride(gs)));
  // The re-addressed key is a key the live pool actually mints.
  const p = loadPool();
  const keys = new Set();
  O.eachPoolAffix(p, (rec) => keys.add(rec.key), true);
  const sample = [...keys].find((k) => k.startsWith("legendary_green_steel||weapon||2||"));
  assert.ok(sample, "the live pool mints weapon tier-2 keys under the new channel");
});


// ---- #743: readStat, and why it prefers the OPPOSITE field to readType -------
//
// Two pools carry BOTH field names, and each would be read wrongly by the rule
// that is correct for bonus type. This is a live-data guard, not a fixture one:
// it reads the built dataset, so a pipeline change that starts stamping `name`
// on item affixes (or drops `stat` from a pool) fails here rather than silently
// emptying a source family out of every reachability answer.

test("#743: readStat prefers `stat`, so a seal's empty `name` never wins", () => {
  assert.strictEqual(O.readStat({ name: "", stat: "Legendary Ash" }), "Legendary Ash");
});

test("#743: readStat ignores an essence row's DISPLAY label in `name`", () => {
  assert.strictEqual(
    O.readStat({ name: "Essence Crafting: Charisma", stat: "Charisma" }), "Charisma");
});

test("#743: readStat still reads a worn item affix, which has only `name`", () => {
  assert.strictEqual(O.readStat({ name: "Assassinate", type: "Enhancement" }), "Assassinate");
});

test("#743: no item affix in the built dataset carries `stat`", () => {
  // The premise that makes "stat wins" safe for worn affixes. If this ever goes
  // red, readStat's preference has to be re-derived, not patched at a call site.
  const ds = JSON.parse(fs.readFileSync(
    path.join(__dirname, "..", "web", "data", "items.json"), "utf8"));
  let withStat = 0, total = 0;
  for (const it of ds.items) for (const a of (it.affixes || [])) {
    total++;
    if (Object.prototype.hasOwnProperty.call(a, "stat")) withStat++;
  }
  assert.ok(total > 0, "expected item affixes to inspect");
  assert.strictEqual(withStat, 0, `${withStat} of ${total} item affixes carry \`stat\``);
});

test("#743: every seal and essence row still resolves to a real stat name", () => {
  const ds = JSON.parse(fs.readFileSync(
    path.join(__dirname, "..", "web", "data", "items.json"), "utf8"));
  // #844 — essence rows are ATOMIC: the stat lives on each `affixes` entry, which
  // is what reaches `readStat` through `_affixesOf`; the row itself carries only
  // the display label.
  const essenceAffixes = (ds.essence_crafting || []).flatMap((r) => r.affixes || []);
  assert.ok(essenceAffixes.length > 400, "expected the atomic essence affixes");
  for (const row of [...(ds.seal || []), ...essenceAffixes]) {
    const s = O.readStat(row);
    assert.ok(s && String(s).trim(), `row resolved to an empty stat: ${JSON.stringify(row).slice(0, 120)}`);
    assert.ok(!/^Essence Crafting:/.test(s), `resolved to a display label, not a stat: ${s}`);
  }
});

test("saved Lunar gem overrides follow verified source labels and heroic damage", () => {
  for (const [tier, value] of [["Heroic", "5"], ["Legendary", "10"]]) {
    const old = {variant_id: "Lunar Gem of Natural Armor (" + tier + ")", name: "Armor Class",
      from: "Profane Natural", value, to: "Equipment"};
    assert.deepStrictEqual(O.migrateOverride(old), {...old, from: "Profane"});
  }
  const old = {variant_id: "Lunar Gem of Weapon Damage (Heroic)", name: "Deadly",
    from: "Profane", value: "1", to: "Quality"};
  assert.deepStrictEqual(O.migrateOverride(old), {...old, value: "2"});
});


test("saved Spell Agility overrides find the same engraving under its verified type", () => {
  for (const value of [5, 10, 15]) {
    const old = {variant_id: "Sapphire of Spell Agility +" + value + "%", name: "Arcane Casting Dexterity",
      from: "Untyped", value, to: "Quality"};
    assert.deepStrictEqual(O.migrateOverride(old), {...old, from: "Enhancement"});
  }
});

test("legacy charge overrides follow only the corrected named topazes", () => {
  for (const [variant_id, name] of [["Topaz of Minor Rage", "Rage Charges"],
                                    ["Topaz of Lesser Dragonmarks", "Lesser Dragonmark Charges"]]) {
    const old = { variant_id, name, value: 1, from: "Untyped", to: "Quality" };
    assert.deepStrictEqual(O.migrateOverride(old), {...old, from: "Enhancement"});
    const unrelated = {...old, variant_id: "Other"};
    assert.deepStrictEqual(O.migrateOverride(unrelated), unrelated);
  }
});
