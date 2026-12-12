// U1 — wizard step-machine pure helpers. Run: node tests/wizard.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { armorTypesFor, canSolve, DRUID_ARMOR, bundleStaleNames, staleBundleText, railModel, saveControl, resolveBannerShowing, resolveBannerPrimary, savedStep, stepOnLoad, nameCollides, runBelongsTo, overwriteConfirmText, missingRequired, missingRequiredMessage, weaponGroupSummary, WIZARD_STEPS, canAdvance, nextStep, prevStep, wizIsForged, buildQuery, cleanBoundMap, cleanCreditMap, creditKey, creditIsUsable, isPresenceOnly, isUntypedOnly, canDeclareCredit, advancedRowModel, advancedBadgeText, openPanels, openPanelToggle, openPanelSweep, openPanelClear, panelOpenAttr, stepAfterLoad, curatedStats, pickerVocabulary, setAugSummaryLabel, setAugStatus, PRESET_BUNDLES, BUNDLE_CONTAINERS, bundleContainerHTML, bundleBoxHTML, savedBundlesHTML, bundleFromRanking, storedItemsModel, storedItemsHTML, applySavedBundle, applyBundleConfirmText, deleteBundleConfirmText, BUNDLE_GROUPS, resolveBundle, addBundle, twfMigrationNeeded, styleMissingOnLoad, pinWornSlotOf, pinHandsFor, pinIdOf, applyPin, applyPinId, removePinFrom, reconcilePinLegality, dualPinMutexConflict, resolvePriorityAdd, addBlocks, blockDisplacesPinText, removeBlock, pinBlockedConflict, blockPinOverlap, blockStale, blockLoadMessage, noDropNote, rungFromInputs, healUtilityContainer, UTILITY_CONTAINER_CAP, containerList, containerAddable, containerEdit, containerSummary, containerAddHint, renameRefusalText, farmingTakeover, farmingTakeoverText, saveOkText, saveErrorText, pinnableSets, addSetPins, removeSetPin, setPinStale, setPinSlowNotice, dragScrollVelocity, DRAG_SCROLL_EDGE, DRAG_SCROLL_MAX, dropIndexFor, groupsOf, spanOf, movePriorityGroup, snapDropToGroup, dropIndexForRun, linksAfterDelete, linksAfterBundle, pruneLinks, datalistStats } = require("../web/wizard.js");
const { normalizeDataset, buildPickerVocabulary } = require("../web/dataset.js");
const realData = normalizeDataset(JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "web", "data", "items.json"), "utf-8")));

/** #450 — slice a source region between two markers, with the closing search
 *  ANCHORED to the opening index.
 *
 *  The unanchored form — `src.slice(src.indexOf(A), src.indexOf(B))` — searches
 *  for B from position 0, so any earlier occurrence of B captures the closing
 *  bound, the range inverts, and `slice` returns "" rather than throwing. That
 *  has already cost this repo a confusing red (#348, where an unrelated feature
 *  inverted a guard about focus) and, in four cases, a silent green (#450).
 *
 *  Both markers are asserted present, so a renamed marker fails here naming the
 *  marker, instead of somewhere downstream naming a behaviour that is fine.
 */
function srcBetween(src, open, close, label) {
  const a = src.indexOf(open);
  assert.ok(a >= 0, `${label || "srcBetween"}: opening marker not found — ${open}`);
  const b = src.indexOf(close, a);
  assert.ok(b >= a, `${label || "srcBetween"}: closing marker not found after the opening — ${close}`);
  return src.slice(a, b);
}

/** #450 — the fixed-window variant: from a marker, forward N characters. Locates
 *  the marker ONCE (the two-call form can disagree with itself) and refuses a
 *  missing marker, which would otherwise make the start negative — and `slice`
 *  reads a negative start as an offset from the END of the string. */
function srcFrom(src, open, len, label) {
  const a = src.indexOf(open);
  assert.ok(a >= 0, `${label || "srcFrom"}: marker not found — ${open}`);
  return src.slice(a, a + len);
}

const baseState = () => ({ ml: 34, race: "Human", armor: "", oath: "", alignment: "",
  style: "", weaponTypes: [], offHand: [], offHandWeapons: [],
  priorities: ["Constitution"], slotConstraints: {} });

// plan 005 — a minimal picker vocabulary with two known presence stats, for the
// Advanced-row model and the presence-bound guard. Declared up here because tests
// run at call time, and several call sites precede the plan-005 block below.
const presenceVocab = { canonical: (v) => v, presence: new Set(["Blurry", "Ghostly"]) };

const { test } = require("./_harness");

test("WIZARD_STEPS order", () => {
  assert.deepStrictEqual(WIZARD_STEPS, ["intro", "character", "pool", "priorities", "results"]);
});

// #428 U6 (KD6) — armor JOINED this gate. The pre-#428 expectation ("race and a
// positive ML are enough") is superseded, not merely extended: a player who
// advanced without armor could solve for a loadout they cannot wear, because
// armor drives the dodge cap and filters what is equippable.
test("canAdvance(character): needs a race, a positive ML, an armor type and a style", () => {
  const ok = { characterName: "Sook", race: "Human", ml: 34, armor: "light", style: "one-hand" };
  assert.ok(!canAdvance("character", { ...ok, race: "" }));
  assert.ok(!canAdvance("character", { ...ok, ml: 0 }));
  assert.ok(!canAdvance("character", { ...ok, armor: "" }));
  // #689 — style joined this gate. An unset style meant UNCONSTRAINED, which handed
  // a player who declared Two Weapon Fighting a tower shield.
  assert.ok(!canAdvance("character", { ...ok, style: "" }));
  assert.ok(canAdvance("character", ok));
  // …except for the Forged, who wear a docent and have no armor pick to make.
  assert.ok(canAdvance("character", { ...ok, race: "Warforged", armor: "" }));
});

test("canAdvance(pool): owned mode requires an uploaded inventory", () => {
  assert.ok(canAdvance("pool", { pool: "all" }));
  assert.ok(!canAdvance("pool", { pool: "owned", ownedNames: null }));
  assert.ok(canAdvance("pool", { pool: "owned", ownedNames: new Set() }));
});

test("canAdvance(priorities): needs at least one ranked stat", () => {
  assert.ok(!canAdvance("priorities", { priorities: [] }));
  assert.ok(canAdvance("priorities", { priorities: ["Constitution"] }));
});

test("#91 (review fix) canAdvance(priorities): a sentinel-only list does not satisfy the gate", () => {
  // A freshly-born priority list is [UTILITY_SENTINEL] (newPriorityList) — the
  // player has ranked nothing. `length > 0` alone would wrongly pass this.
  const { UTILITY_SENTINEL: SENT } = require("../web/model.js");
  assert.ok(!canAdvance("priorities", { priorities: [SENT] }),
    "sentinel-only must block, exactly like an empty list did pre-feature");
  assert.ok(canAdvance("priorities", { priorities: [SENT, "Constitution"] }),
    "one real stat alongside the sentinel passes");
  assert.ok(canAdvance("priorities", { priorities: ["Constitution", SENT] }),
    "order does not matter");
});

test("#91 (review fix) canAdvance(priorities): removing the last real stat re-blocks", () => {
  const { UTILITY_SENTINEL: SENT } = require("../web/model.js");
  let priorities = [SENT, "Constitution"];
  assert.ok(canAdvance("priorities", { priorities }));
  priorities = priorities.filter((p) => p !== "Constitution");   // player removes the only real stat
  assert.deepStrictEqual(priorities, [SENT]);
  assert.ok(!canAdvance("priorities", { priorities }),
    "back down to sentinel-only re-blocks the gate");
});


test("nextStep / prevStep clamp at the ends", () => {
  assert.strictEqual(nextStep("intro"), "character");
  assert.strictEqual(nextStep("priorities"), "results");
  assert.strictEqual(nextStep("results"), "results");
  assert.strictEqual(prevStep("character"), "intro");
  assert.strictEqual(prevStep("intro"), "intro");
});

test("wizIsForged", () => {
  assert.ok(wizIsForged("Warforged") && wizIsForged("bladeforged"));
  assert.ok(!wizIsForged("Elf") && !wizIsForged(""));
});

// ---------------------------------------------------------------------------
// #346 (U1/U2) — the crafting/augment ladder at the query boundary.

test("#346: buildQuery threads the rung and fails open to the top", () => {
  assert.strictEqual(buildQuery(baseState()).craftingRung, "everything",
    "an absent rung (pre-feature state) reads as the top rung");
  for (const r of ["everything", "no-niche-crafting", "no-solar-lunar", "printed-only"]) {
    assert.strictEqual(buildQuery({ ...baseState(), craftingRung: r }).craftingRung, r);
  }
  assert.strictEqual(buildQuery({ ...baseState(), craftingRung: "nonsense" }).craftingRung, "everything",
    "a hand-edited value fails open rather than reaching the solver");
});

// KTD4 — the control retains the player's typed ceiling, but the SOLVED query
// must not carry it on a rung that placed no augments, or the results assert a
// restriction that did nothing. This is the honesty half of R6.
test("#346: a rung that excludes augments nulls the ceiling in the solved query", () => {
  const withCeiling = { ...baseState(), ml: 34, augCeiling: 30 };
  assert.strictEqual(buildQuery({ ...withCeiling, craftingRung: "everything" }).augCeiling, 30);
  assert.strictEqual(buildQuery({ ...withCeiling, craftingRung: "no-niche-crafting" }).augCeiling, 30);
  assert.strictEqual(buildQuery({ ...withCeiling, craftingRung: "no-solar-lunar" }).augCeiling, 30,
    "the Solar/Lunar rung still admits 819 augments, so the ceiling still means something");
  assert.strictEqual(buildQuery({ ...withCeiling, craftingRung: "printed-only" }).augCeiling, null,
    "the bottom rung places no augment, so the solve carries no augment restriction");
});

// R6 — the typed value survives the round trip. The player who sets a ceiling,
// drops to printed-only, then climbs back must find their number intact; only
// the QUERY forgets it, never the state.
test("#346: the ceiling value survives a trip down to the bottom rung and back", () => {
  const state = { ...baseState(), ml: 34, augCeiling: 28, craftingRung: "everything" };
  state.craftingRung = "printed-only";
  assert.strictEqual(buildQuery(state).augCeiling, null, "the solve forgets it");
  assert.strictEqual(state.augCeiling, 28, "the state does not");
  state.craftingRung = "no-solar-lunar";
  assert.strictEqual(buildQuery(state).augCeiling, 28, "climbing back restores it to the solve");
});

// #346 (U3, KTD3, AE6) — the migration. This is the highest-consequence line in
// the feature: a wrong derivation silently changes the loadout of every saved
// character, with no signal to the player that anything moved.
test("#346: a pre-ladder save migrates to the rung its boolean meant", () => {
  assert.strictEqual(rungFromInputs({}), "everything",
    "a save from before #245 (no boolean at all) loads unrestricted");
  assert.strictEqual(rungFromInputs({ excludeCraftingSystems: false }), "everything",
    "the checkbox unticked meant nothing was excluded");
  assert.strictEqual(rungFromInputs({ excludeCraftingSystems: true }), "no-niche-crafting",
    "the checkbox ticked meant exactly the niche-crafting rung — never lower");
});

test("#346: a stored rung always wins over the legacy boolean", () => {
  assert.strictEqual(rungFromInputs({ craftingRung: "printed-only", excludeCraftingSystems: true }),
    "printed-only", "a stale boolean beside a rung cannot override it");
  assert.strictEqual(rungFromInputs({ craftingRung: "everything", excludeCraftingSystems: true }),
    "everything", "including when the boolean would imply a LOWER rung");
  assert.strictEqual(rungFromInputs({ craftingRung: "nonsense", excludeCraftingSystems: true }),
    "everything", "a hand-edited rung fails open rather than falling back to the boolean");
  assert.strictEqual(rungFromInputs(null), "everything", "a missing record does not throw");
});

test("buildQuery threads the optional mlFloor (blank/0 -> null)", () => {
  assert.strictEqual(buildQuery({ ...baseState(), mlFloor: 30 }).mlFloor, 30);
  assert.strictEqual(buildQuery({ ...baseState(), mlFloor: "" }).mlFloor, null);
  assert.strictEqual(buildQuery(baseState()).mlFloor, null);
});

test("#339: buildQuery owns the augCeiling clamp — emitted only when positive and STRICTLY below the cap", () => {
  assert.strictEqual(buildQuery({ ...baseState(), ml: 36, augCeiling: 32 }).augCeiling, 32, "a real ceiling threads through");
  assert.strictEqual(buildQuery({ ...baseState(), ml: 30, augCeiling: 32 }).augCeiling, null,
    "a STALE ceiling above a later-lowered cap re-normalizes to unrestricted at query time");
  assert.strictEqual(buildQuery({ ...baseState(), ml: 36, augCeiling: 36 }).augCeiling, null, "ceiling equal to the cap is unrestricted");
  assert.strictEqual(buildQuery({ ...baseState(), ml: 36, augCeiling: 40 }).augCeiling, null, "ceiling above the cap is unrestricted");
  assert.strictEqual(buildQuery({ ...baseState(), augCeiling: 0 }).augCeiling, null, "0/blank means unrestricted");
  assert.strictEqual(buildQuery({ ...baseState(), augCeiling: "" }).augCeiling, null);
  assert.strictEqual(buildQuery(baseState()).augCeiling, null, "a pre-feature state (no field) is unrestricted");
});

test("U4: buildQuery reflects the Include-an-Artifact flag", () => {
  const on = buildQuery({ ...baseState(), includeArtifact: true });
  assert.strictEqual(on.includeArtifact, true);
  const off = buildQuery({ ...baseState(), includeArtifact: false });
  assert.strictEqual(off.includeArtifact, false);
});

test("U4: buildQuery defaults includeArtifact to false when unset", () => {
  // A fresh state with no includeArtifact -> query is false, so the default run
  // excludes Artifacts (R2 default). Coerced boolean, never undefined.
  const q = buildQuery(baseState());
  assert.strictEqual(q.includeArtifact, false);
});

// ---- U3 — combat style / weapon-type / off-hand constraints ----
test("U3: buildQuery emits style/weaponTypes/offHand/offHandWeapons and drops weaponSetup", () => {
  const q = buildQuery({ ...baseState(), style: "one-hand",
    weaponTypes: ["Long Swords", "Rapiers"], offHand: ["Tower shields"], offHandWeapons: ["Short Swords"] });
  assert.strictEqual(q.style, "one-hand");
  assert.deepStrictEqual(q.weaponTypes, ["Long Swords", "Rapiers"]);
  assert.deepStrictEqual(q.offHand, ["Tower shields"]);
  assert.deepStrictEqual(q.offHandWeapons, ["Short Swords"], "TWF off-hand weapon set threads through");
  assert.ok(!("weaponSetup" in q), "the inert weaponSetup flag is gone");
});

test("U3: an unconstrained state emits null style + empty sets", () => {
  const q = buildQuery(baseState());
  assert.strictEqual(q.style, null);
  assert.deepStrictEqual(q.weaponTypes, []);
  assert.deepStrictEqual(q.offHand, []);
  assert.deepStrictEqual(q.offHandWeapons, []);
});

test("U3: buildQuery copies the arrays (mutating the query never edits state)", () => {
  const st = { ...baseState(), style: "two-hand", weaponTypes: ["Falchions"] };
  const q = buildQuery(st);
  q.weaponTypes.push("Mauls");
  assert.deepStrictEqual(st.weaponTypes, ["Falchions"], "state array untouched");
});

// ---- U4 — druidic oath / anathema ----
// #162: the old cloth+light APPROXIMATION is superseded. Per
// https://ddowiki.com/page/Druid a druid is proficient with Light AND Medium armor,
// and separately cannot use metal armor, a metal shield, or a rune arm. Proficiency
// rides armorTypes here; the metal restriction rides `oath` + the wiki-sourced
// material map (see variantConflict in web/model.js).
test("U4: the Druid oath allows cloth, light, and medium (proficiency, not metalness)", () => {
  const q = buildQuery({ ...baseState(), oath: "druid" });
  assert.deepStrictEqual(q.armorTypes, ["cloth", "light", "medium"],
    "medium is a druid proficiency; non-metal medium armor must stay available");
  assert.strictEqual(q.oath, "druid", "the oath must reach the query for the metal gate");
});

test("U4: the oath overrides a conflicting armor-proficiency chip", () => {
  const q = buildQuery({ ...baseState(), armor: "heavy", oath: "druid" });
  assert.deepStrictEqual(q.armorTypes, ["cloth", "light", "medium"],
    "oath wins over the heavy chip — druids have no heavy proficiency");
});

// ---- #699 — the oath narrows the declared armor, it never widens it ----
// Reported 2026-09-04 ("gave me light armour when I'd selected cloth"): with a
// cloth chip and the druid oath, buildQuery emitted ["cloth","light","medium"]
// and the solver placed Light Armor of the Artblade's Reflection. The declared
// armor is the ceiling the R7 gate reads; the oath can only remove from it.
test("#699: cloth + druid oath stays cloth — the oath cannot grant light or medium", () => {
  const q = buildQuery({ ...baseState(), armor: "cloth", oath: "druid" });
  assert.deepStrictEqual(q.armorTypes, ["cloth"], "a monk who said cloth gets cloth");
  assert.strictEqual(q.oath, "druid", "the metal gate still reads the oath");
});

test("#699: light and medium chips each narrow the druid set to themselves", () => {
  assert.deepStrictEqual(buildQuery({ ...baseState(), armor: "light", oath: "druid" }).armorTypes, ["light"]);
  assert.deepStrictEqual(buildQuery({ ...baseState(), armor: "medium", oath: "druid" }).armorTypes, ["medium"]);
});

test("#699: armorTypesFor — the declared chip is the ceiling; heavy or nothing falls back to the #162 set", () => {
  assert.deepStrictEqual(armorTypesFor("cloth", "druid"), ["cloth"]);
  assert.deepStrictEqual(armorTypesFor("heavy", "druid"), DRUID_ARMOR, "heavy is not a druid proficiency: #162's replacement stands");
  assert.deepStrictEqual(armorTypesFor("", "druid"), DRUID_ARMOR, "no chip: the oath's own set");
  assert.deepStrictEqual(armorTypesFor("light", ""), ["light"], "no oath: the chip alone");
  assert.strictEqual(armorTypesFor("", ""), undefined, "nothing declared: unconstrained, as before");
  assert.notStrictEqual(armorTypesFor("", "druid"), DRUID_ARMOR, "a copy, never the shared constant");
});

// ---- #700 — the solve path honours every step's gate, not just the last one's ----
test("#700: canSolve refuses a state whose required character field is blank", () => {
  const complete = { ...baseState(), characterName: "Shuri", armor: "cloth", style: "one-hand" };
  assert.strictEqual(canSolve(complete), true, "a complete character with a ranked stat solves");
  assert.strictEqual(canSolve({ ...complete, armor: "" }), false, "armor toggled off: refuse, do not solve unconstrained");
  assert.strictEqual(canSolve({ ...complete, style: "" }), false, "no style (#689): refuse");
  assert.strictEqual(canSolve({ ...complete, priorities: [] }), false, "nothing ranked: refuse (the old gate)");
  assert.strictEqual(canSolve({ ...complete, race: "Bladeforged", armor: "" }), true, "a Forged race needs no armor chip");
});

test("U4: with no oath, armorTypes behaves exactly as before", () => {
  assert.deepStrictEqual(buildQuery({ ...baseState(), armor: "heavy" }).armorTypes, ["heavy"]);
  assert.strictEqual(buildQuery(baseState()).armorTypes, undefined, "no armor, no oath => undefined");
});

test("U4: a Forged race ignores the oath (docent body slot, gate moot)", () => {
  const q = buildQuery({ ...baseState(), race: "Bladeforged", oath: "druid" });
  assert.strictEqual(q.armorTypes, undefined);
});

// ---- U1 (Plan B) — load-to-Results routing (AE1, AE8) ----
test("U1: an optimal snapshot lands straight on Results", () => {
  assert.strictEqual(stepAfterLoad({ status: "optimal" }), "results");
});

test("U1: a non-optimal or missing snapshot routes to priorities (never blank Results)", () => {
  assert.strictEqual(stepAfterLoad({ status: "infeasible" }), "priorities");
  assert.strictEqual(stepAfterLoad({ status: "no_solution" }), "priorities");
  assert.strictEqual(stepAfterLoad({}), "priorities", "a snapshot with no status is not optimal");
  assert.strictEqual(stepAfterLoad(null), "priorities", "no saved snapshot");
  assert.strictEqual(stepAfterLoad(undefined), "priorities");
});

test("U1: load routing never targets pool/priorities-skippable intermediate steps", () => {
  // The only two landing steps are results (solved) or priorities (re-solve) —
  // load never drops the user on intro/character/pool.
  const landing = stepAfterLoad({ status: "optimal" });
  assert.ok(landing === "results" || landing === "priorities");
  assert.ok(!["intro", "character", "pool"].includes(stepAfterLoad({ status: "optimal" })));
  assert.ok(!["intro", "character", "pool"].includes(stepAfterLoad(null)));
});

// U4 — priority-picker vocabulary prefers the build's curated rankable list.
test("curatedStats: uses metadata.rankable_affixes when present", () => {
  const ds = {
    metadata: { rankable_affixes: ["Constitution", "Dodge", "Strength"] },
    items: [{ affixes: [{ stat: "Bal" }, { stat: "Strength" }] }],
  };
  assert.deepStrictEqual(curatedStats(ds), ["Constitution", "Dodge", "Strength"]);
  // parser garbage present in items[] must NOT appear (gate came from metadata)
  assert.ok(!curatedStats(ds).includes("Bal"));
});

test("curatedStats: falls back to dataset stats when metadata is absent", () => {
  const ds = { items: [{ affixes: [{ stat: "Dodge" }, { stat: "Accuracy" }] }] };
  assert.deepStrictEqual(curatedStats(ds), ["Accuracy", "Dodge"]);
});

test("curatedStats: returns a copy (mutating it never edits the dataset)", () => {
  const ds = { metadata: { rankable_affixes: ["Strength"] }, items: [] };
  curatedStats(ds).push("Mutated");
  assert.deepStrictEqual(ds.metadata.rankable_affixes, ["Strength"]);
});

// ---- U5 — picker vocabulary: union of every affix source, canonicalized --------

test("U5 picker: a CRAFTING-ONLY affix is selectable (union includes crafting pools)", () => {
  // "Strikethrough Chance" is supplied only by a crafting pool (no worn/weapon item
  // carries it), so the pre-U5 item-only scan could never offer it even though the
  // solver matches it. The union must now surface it as a suggestion.
  const v = buildPickerVocabulary(realData);
  const onItem = (realData.items || []).some((it) =>
    (it.affixes || []).some((a) => (a.name != null ? a.name : a.stat) === "Strikethrough Chance"));
  assert.ok(!onItem, "precondition: Strikethrough Chance is not on any worn/weapon item");
  assert.ok(v.suggestions.includes("Strikethrough Chance"),
    "a crafting-only rankable affix is now a picker suggestion");
  assert.ok(v.known.has("Strikethrough Chance"), "and is a known (typeable) target");
});

test("picker: build-around presence (Bool) effects are suggested + flagged on/off", () => {
  // Discrete named on/off effects players chase (Ghost Touch, Bone Paws...) ARE now
  // suggested and flagged in `presence` so the UI can badge them.
  const v = buildPickerVocabulary(realData);
  const found = ["Ghost Touch", "Bone Paws", "Freedom of Movement", "True Seeing", "Deathblock"]
    .find((n) => v.known.has(n));
  assert.ok(found, "precondition: a build-around presence effect exists in the dataset");
  assert.ok(v.suggestions.includes(found), `presence effect "${found}" is a suggestion`);
  assert.ok(v.presence.has(found), `and "${found}" is flagged as on/off`);
});

test("picker: rankability + presence classification (synthetic)", () => {
  // Rankable magnitude -> suggested. Penalty/Sneak descriptors -> excluded. A DISCRETE
  // Bool ("Ghost Touch") -> suggested + flagged presence. A SENTENCE Bool -> hidden
  // (typeable only). All remain typeable via `known`.
  const ds = {
    metadata: {}, items: [],
    legendary_green_steel: [
      { stat: "Wildcard Power", bonus_type: "Untyped", value: 10 },
      { stat: "Armor Class Penalty", bonus_type: "Penalty", value: -5 },
      { stat: "Extra Sneak Damage", bonus_type: "Sneak Attack", value: 8 },
      { stat: "Ghost Touch", bonus_type: "Bool", value: 1 },
      { stat: "5% chance to gain 150 temporary hit points when you are hit", bonus_type: "Bool", value: 1 },
    ],
  };
  const v = buildPickerVocabulary(ds);
  assert.deepStrictEqual(v.suggestions.sort(), ["Ghost Touch", "Wildcard Power"],
    "rankable magnitude + discrete presence are suggested; penalty/sneak/sentence are not");
  assert.ok(v.presence.has("Ghost Touch"), "the discrete Bool is flagged on/off");
  assert.ok(!v.presence.has("Wildcard Power"), "a magnitude affix is not flagged on/off");
  for (const n of ["Wildcard Power", "Armor Class Penalty", "Extra Sneak Damage", "Ghost Touch",
    "5% chance to gain 150 temporary hit points when you are hit"]) {
    assert.ok(v.known.has(n), `${n} is typeable`);
  }
});

test("U5 picker: a free-typed variant is canonicalized through the alias table", () => {
  const ds = {
    metadata: {}, items: [], _affixAliases: { "blood rage": "Blood Rage" },
    legendary_green_steel: [{ stat: "Blood Rage", bonus_type: "Enhancement", value: 4 }],
  };
  const v = buildPickerVocabulary(ds);
  assert.strictEqual(v.canonical("blood rage"), "Blood Rage");
  assert.ok(v.known.has("Blood Rage"), "canonical target is known");
  assert.ok(v.suggestions.includes("Blood Rage"));
});

test("U5 pickerVocabulary (wizard) delegates to the shared builder", () => {
  // The wizard's resolver returns the same shape the picker consumes.
  const out = pickerVocabulary(realData);
  assert.ok(Array.isArray(out.suggestions) && out.suggestions.length > 0);
  assert.ok(out.known instanceof Set && typeof out.canonical === "function");
  assert.ok(out.suggestions.includes("Strikethrough Chance"));
});

// ---- composable preset bundles (gear-planner style) ------------------------

/** #507 — count gear records that supply each target directly or through a
 * parsed set threshold. The picker registry also contains expanded-away names. */
function affixCarrierCounts(data) {
  const counts = Object.create(null);
  for (const rec of data.items || []) {
    const names = new Set((rec.affixes || []).map(a => a.name));
    for (const tier of rec.parsed_set_bonuses || []) {
      for (const affix of tier.affixes || []) names.add(affix.stat);
    }
    for (const name of names) if (name) counts[name] = (counts[name] || 0) + 1;
  }
  return counts;
}

test("bundles: every UI bundle resolves to >=1 target the dataset actually CARRIES", () => {
  const rv = buildPickerVocabulary(realData);
  const carriers = affixCarrierCounts(realData);
  // Enumerate from BUNDLE_GROUPS itself rather than a hardcoded list of group
  // names: the hardcoded version silently skipped any NEW group, so plan 005's
  // `attributes` row would have shipped unguarded and a later dead target in it
  // would have gone green.
  const allKeys = Object.values(BUNDLE_GROUPS).flat();
  assert.deepStrictEqual([...new Set(allKeys)].length, allKeys.length, "no bundle is listed in two groups");
  assert.ok(allKeys.length >= 20, "a rich set of bundles exists");
  for (const key of allKeys) {
    assert.ok(PRESET_BUNDLES[key], `bundle "${key}" is defined`);
    const resolved = resolveBundle(key, rv);
    assert.ok(resolved.length >= 1, `bundle "${key}" resolves to at least one known affix`);
    assert.ok(resolved.every((n) => rv.known.has(n)), `bundle "${key}" resolves to all-known targets`);
    // #507 — the assertion this test USED to stop at was `known`, and it was green
    // for the life of the feature while `Basic` shipped `Resistance` and `Caster`
    // shipped `Spell Focus Mastery`, both with zero carriers. Registry membership is
    // not evidence a target can score; carriers are.
    for (const name of resolved) {
      assert.ok((carriers[name] || 0) > 0,
        `bundle "${key}" resolves to "${name}", which NO record carries as an affix`
        + " — it would rank as a silent zero. Expanded-away labels must migrate to"
        + " the stats they stand for (see resolveBundle, #507).");
    }
  }
});

test("#507: an expanded-away label in a bundle migrates IN PLACE to its components", () => {
  const rv = buildPickerVocabulary(realData);

  // Basic — the reported case. `Resistance` is the SOURCE of the three saves, not
  // an affix any record carries.
  const basic = resolveBundle("Basic", rv);
  assert.ok(PRESET_BUNDLES.Basic.includes("Resistance"),
    "the bundle still LISTS the engraved name — this fix resolves it, it does not edit the list");
  assert.ok(!basic.includes("Resistance"), "Resistance does not survive as a target");
  for (const save of ["Fortitude Save", "Reflex Save", "Will Save"]) {
    assert.ok(basic.includes(save), `Basic resolves to ${save}`);
  }
  // IN PLACE, not appended: `Resistance` sat 8th, between False Life and Freedom
  // of Movement. A bundle's order is a real recommendation ("#1 is maximized
  // first"), so the components inherit its rank rather than landing at the end.
  assert.strictEqual(basic.indexOf("False Life") + 1, basic.indexOf("Fortitude Save"),
    "the expansion starts exactly where Resistance sat");
  assert.strictEqual(basic.indexOf("Will Save") + 1, basic.indexOf("Freedom of Movement"),
    "what followed Resistance still follows the expansion");

  // Caster — the SAME defect, unreported, and the exact name #250 was written about.
  const caster = resolveBundle("Caster", rv);
  assert.ok(!caster.includes("Spell Focus Mastery"), "Spell Focus Mastery does not survive as a target");
  for (const school of ["Abjuration Focus", "Conjuration Focus", "Enchantment Focus",
    "Evocation Focus", "Illusion Focus", "Necromancy Focus", "Transmutation Focus"]) {
    assert.ok(caster.includes(school), `Caster resolves to ${school}`);
  }
  assert.strictEqual(caster.indexOf("Spell Penetration") + 1, caster.indexOf("Abjuration Focus"),
    "the school expansion starts where Spell Focus Mastery sat");
});

test("#507: resolveBundle stays idempotent and addBundle stays additive after migrating", () => {
  const rv = buildPickerVocabulary(realData);
  // Re-resolving an already-migrated list must not expand a second time or reorder.
  const once = resolveBundle("Basic", rv);
  assert.deepStrictEqual(addBundle("Basic", once, rv), once,
    "re-adding a migrated bundle is still a no-op");
  // A player who already ranked one component keeps their position; the rest append.
  const seeded = addBundle("Basic", ["Reflex Save"], rv);
  assert.strictEqual(seeded[0], "Reflex Save", "the existing priority keeps rank 1");
  assert.strictEqual(seeded.filter((n) => n === "Reflex Save").length, 1, "no duplicate");
  for (const save of ["Fortitude Save", "Will Save"]) assert.ok(seeded.includes(save), save);
});

test("resolveBundle canonicalizes, dedupes, and drops dataset-absent names", () => {
  const stub = { canonical: (n) => ({ Str: "Strength" }[n] || n), known: new Set(["Strength"]) };
  PRESET_BUNDLES.__test = ["Str", "Ghostwalk", "Strength"]; // canonical dup + unknown
  assert.deepStrictEqual(resolveBundle("__test", stub), ["Strength"], "Str->Strength once, unknown dropped, dup removed");
  delete PRESET_BUNDLES.__test;
  assert.deepStrictEqual(resolveBundle("Nope", stub), [], "unknown bundle key -> []");
});

test("U1: Seeker is in the Melee preset and resolves against the dataset", () => {
  const rv = buildPickerVocabulary(realData);
  assert.ok(PRESET_BUNDLES.Melee.includes("Seeker"), "Seeker is listed in the Melee preset");
  assert.ok(resolveBundle("Melee", rv).includes("Seeker"), "Seeker survives resolveBundle (dataset carries it)");
});

test("addBundle is additive: appends new affixes, preserves existing, no dupes", () => {
  const rv = buildPickerVocabulary(realData);
  const melee = resolveBundle("Melee", rv);
  const base = ["Constitution"];
  const out = addBundle("Melee", base, rv);
  assert.strictEqual(out[0], "Constitution", "existing priority stays first");
  assert.ok(melee.every((n) => out.includes(n)), "the bundle's affixes are appended");
  // adding the same bundle again is a no-op (dedup)
  assert.deepStrictEqual(addBundle("Melee", out, rv), out, "re-adding a bundle changes nothing");
});

test("bundle disclosure: retired — every row is visible from the start", () => {
  // The reveal map is gone, not inert. It never worked (a class `display: flex`
  // beat the UA `[hidden]` rule), the flat layout is the chosen behavior, and a
  // dead map with tests pinning its contents is the unfalsifiable shape #185
  // shipped eight of.
  assert.strictEqual(require("../web/wizard.js").BUNDLE_REVEALS, undefined,
    "BUNDLE_REVEALS is no longer exported");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  assert.ok(!/BUNDLE_REVEALS/.test(src), "and no longer referenced anywhere");
  assert.ok(!/data-group="[a-z]+" hidden/.test(src), "no bundle row ships hidden");
});

// --- U3 pre-solve item pinning (pure core) --------------------------------
const cardOf = (slot) => (slot === "Ring" ? 2 : 1);
const mkItem = (id, slot, opts = {}) => ({ variant_id: id, source_item: id, slot, category: opts.category || "item" });

test("U3/KTD4 pinWornSlotOf maps a weapon to Main Hand, not its raw slot", () => {
  assert.strictEqual(pinWornSlotOf(mkItem("Sword", "Weapon", { category: "weapon" })), "Main Hand");
  assert.strictEqual(pinWornSlotOf(mkItem("Orb", "Off Hand")), "Off Hand");
  assert.strictEqual(pinWornSlotOf(mkItem("R1", "Ring")), "Ring");
});

test("U3/B2 applyPin pins a single-slot item by its worn slot", () => {
  const sc = {};
  applyPin(sc, mkItem("Hydra's Heart", "Trinket"), cardOf);
  assert.deepStrictEqual(sc, { Trinket: { type: "pin", variant_id: "Hydra's Heart" } });
});

test("U3/KTD4 applyPin pins a weapon to Main Hand (guards the silent no-op)", () => {
  const sc = {};
  applyPin(sc, mkItem("Legendary Sword", "Weapon", { category: "weapon" }), cardOf);
  assert.deepStrictEqual(sc, { "Main Hand": { type: "pin", variant_id: "Legendary Sword" } });
  assert.ok(!sc.Weapon, "must NOT key by the raw 'Weapon' slot");
});

test("U3/B5 applyPin appends up to two different rings, then keeps the newest two", () => {
  const sc = {};
  applyPin(sc, mkItem("R1", "Ring"), cardOf);
  applyPin(sc, mkItem("R2", "Ring"), cardOf);
  assert.deepStrictEqual(sc.Ring, { type: "pin", variant_ids: ["R1", "R2"] });
  applyPin(sc, mkItem("R1", "Ring"), cardOf);                 // duplicate -> no-op
  assert.deepStrictEqual(sc.Ring, { type: "pin", variant_ids: ["R1", "R2"] });
  applyPin(sc, mkItem("R3", "Ring"), cardOf);                 // third -> drop oldest
  assert.deepStrictEqual(sc.Ring, { type: "pin", variant_ids: ["R2", "R3"] });
});

test("U3 applyPin replaces a single-cardinality slot on re-pin", () => {
  const sc = {};
  applyPin(sc, mkItem("T1", "Trinket"), cardOf);
  applyPin(sc, mkItem("T2", "Trinket"), cardOf);
  assert.deepStrictEqual(sc.Trinket, { type: "pin", variant_id: "T2" });
});

test("U3/B3 removePinFrom clears a slot, or prunes one ring keeping the other", () => {
  const single = { Trinket: { type: "pin", variant_id: "T1" } };
  removePinFrom(single, "Trinket", "T1", cardOf);
  assert.deepStrictEqual(single, {}, "removing the only pin deletes the slot");
  const rings = { Ring: { type: "pin", variant_ids: ["R1", "R2"] } };
  removePinFrom(rings, "Ring", "R1", cardOf);
  assert.deepStrictEqual(rings.Ring, { type: "pin", variant_ids: ["R2"] }, "the other ring survives as a list");
});

test("U3/B6 buildQuery threads slotConstraints (incl. a two-ring list) into the query", () => {
  const st = { ...baseState(), slotConstraints: {
    Trinket: { type: "pin", variant_id: "Hydra's Heart" },
    Ring: { type: "pin", variant_ids: ["R1", "R2"] },
  } };
  const q = buildQuery(st);
  assert.deepStrictEqual(q.slotConstraints.Trinket, { type: "pin", variant_id: "Hydra's Heart" });
  assert.deepStrictEqual(q.slotConstraints.Ring, { type: "pin", variant_ids: ["R1", "R2"] });
});

test("U1: cleanBoundMap keeps finite non-negative values, drops the rest", () => {
  assert.deepStrictEqual(cleanBoundMap({ A: 5, B: 0, C: "", D: null, E: -2, F: "x", G: "7" }), { A: 5, B: 0, G: 7 });
  assert.deepStrictEqual(cleanBoundMap(undefined), {});
  assert.deepStrictEqual(cleanBoundMap(null), {});
});

test("U1/U4: buildQuery emits cleaned targetCaps/targetFloors maps", () => {
  const st = { ...baseState(), targetCaps: { Dodge: 4, Bad: -1, Blank: "" }, targetFloors: { PRR: 300 } };
  const q = buildQuery(st);
  assert.deepStrictEqual(q.targetCaps, { Dodge: 4 }, "negative/blank dropped");
  assert.deepStrictEqual(q.targetFloors, { PRR: 300 });
});

test("U1/U4: buildQuery defaults caps/floors to empty maps when absent", () => {
  const q = buildQuery(baseState());
  assert.deepStrictEqual(q.targetCaps, {});
  assert.deepStrictEqual(q.targetFloors, {});
});

test("U3: buildQuery emits the ML floor from state", () => {
  assert.strictEqual(buildQuery({ ...baseState(), mlFloor: 32 }).mlFloor, 32);
  assert.strictEqual(buildQuery({ ...baseState(), mlFloor: 0 }).mlFloor, null, "0/blank means consider all");
});


// --- R4a: pre-solve pin-legality reconciliation (U4) -----------------------
test("R4a: reconcilePinLegality drops an illegal pin, keeps a legal one", () => {
  const query = buildQuery({ ...baseState(), race: "Human", armor: "heavy" });
  const items = {
    DOC: { source_item: "Adamantine Docent", variant_id: "DOC", slot: "Armor", type: "Docents", verification: "verified", ml: 10, affixes: [] },
    TRK: { source_item: "Good Trinket", variant_id: "TRK", slot: "Trinket", verification: "verified", ml: 10, affixes: [] },
  };
  const itemByPinId = (id) => items[id] || null;
  const sc = { Armor: { type: "pin", variant_id: "DOC" }, Trinket: { type: "pin", variant_id: "TRK" } };
  const dropped = reconcilePinLegality(sc, itemByPinId, query, () => 1);
  assert.deepStrictEqual(dropped, [{ slot: "Armor", id: "DOC" }]); // docent illegal for non-Forged
  assert.strictEqual(sc.Armor, undefined);                          // illegal pin freed
  assert.deepStrictEqual(sc.Trinket, { type: "pin", variant_id: "TRK" }); // legal pin kept
});

test("R4a: reconcilePinLegality prunes one illegal Ring member, keeps the legal one", () => {
  const query = buildQuery({ ...baseState(), race: "Human" }); // mlCap 34
  const items = {
    R1: { source_item: "Legal Ring", variant_id: "R1", slot: "Ring", verification: "verified", ml: 10, affixes: [] },
    R2: { source_item: "Overcap Ring", variant_id: "R2", slot: "Ring", verification: "verified", ml: 99, affixes: [] },
  };
  const itemByPinId = (id) => items[id] || null;
  const sc = { Ring: { type: "pin", variant_ids: ["R1", "R2"] } };
  const cardOf = (slot) => (slot === "Ring" ? 2 : 1);
  const dropped = reconcilePinLegality(sc, itemByPinId, query, cardOf);
  assert.deepStrictEqual(dropped, [{ slot: "Ring", id: "R2" }]);   // R2 above ML cap
  assert.deepStrictEqual(sc.Ring, { type: "pin", variant_ids: ["R1"] }); // R2 pruned, R1 kept
});

test("R4a: reconcilePinLegality keeps an unresolvable (stale) pin — fail-open, not dropped", () => {
  const query = buildQuery({ ...baseState(), race: "Human" });
  const itemByPinId = () => null;                 // pin id resolves to no catalog item
  const sc = { Trinket: { type: "pin", variant_id: "GHOST" } };
  const dropped = reconcilePinLegality(sc, itemByPinId, query, () => 1);
  assert.deepStrictEqual(dropped, []);            // nothing dropped (post-solve sweep owns stale)
  assert.deepStrictEqual(sc.Trinket, { type: "pin", variant_id: "GHOST" }); // pin intact
});

test("U2: buildQuery threads the Sword & Board style so the off-hand/main-hand gates fire", () => {
  const q = buildQuery({ ...baseState(), style: "sword-board" });
  assert.strictEqual(q.style, "sword-board");
});

test("U3: reconcilePinLegality keeps a pinned below-floor item (pin overrides the floor)", () => {
  const sc = { Ring: { type: "pin", variant_id: "LOW" } };
  // query.slotConstraints carries the pin so queryGates builds the pinnedIds set
  const query = buildQuery({ ...baseState(), ml: 34, mlFloor: 30, slotConstraints: sc });
  const items = { LOW: { source_item: "Low Ring", variant_id: "LOW", slot: "Ring", verification: "verified", ml: 20, affixes: [] } };
  const itemByPinId = (id) => items[id] || null;
  const dropped = reconcilePinLegality(sc, itemByPinId, query, () => 1);
  assert.deepStrictEqual(dropped, [], "below-floor pin not suppressed by reconcile");
  assert.deepStrictEqual(sc.Ring, { type: "pin", variant_id: "LOW" }, "pin intact");
});

test("U4/AE10: dual-pin mutex — a pinned 2H main + pinned off-hand conflicts; otherwise not", () => {
  const items = {
    GS: { source_item: "Greatsword", variant_id: "GS", category: "weapon", type: "Great Swords" },
    SH: { source_item: "Shield", variant_id: "SH", type: "Large shields" },
    LS: { source_item: "Longsword", variant_id: "LS", category: "weapon", type: "Long Swords" },
  };
  const byId = (id) => items[id] || null;
  assert.strictEqual(dualPinMutexConflict([{ slot: "Main Hand", id: "GS" }, { slot: "Off Hand", id: "SH" }], byId), true, "2H main + off-hand conflicts");
  assert.strictEqual(dualPinMutexConflict([{ slot: "Main Hand", id: "LS" }, { slot: "Off Hand", id: "SH" }], byId), false, "1H main + off-hand is fine");
  assert.strictEqual(dualPinMutexConflict([{ slot: "Main Hand", id: "GS" }], byId), false, "only the 2H pinned: no conflict");
  assert.strictEqual(dualPinMutexConflict([{ slot: "Off Hand", id: "SH" }], byId), false, "only the off-hand pinned: no conflict");
});

// ---------------------------------------------------------------------------
// U4 / issue #105 — consistent back/advance navigation on every wizard step.
// The step render functions live inside the DOM-guarded closure (not exported),
// so we assert on their source markup: every step must carry the shared
// `.wz-actions` / `.wz-spacer` row with the ADVANCE control bottom-right (after
// the spacer) and, where present, the BACK control bottom-left (before it).
const WIZARD_SRC = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");

test("U1: every bundle group renders a container, and its count matches its contents", () => {
  const rv = buildPickerVocabulary(realData);
  // Derived from BUNDLE_GROUPS, not a hardcoded list: a group added there and
  // never given a container would otherwise render nowhere and go unnoticed.
  const listed = BUNDLE_CONTAINERS.map((g) => g.group).sort();
  assert.deepStrictEqual(listed, Object.keys(BUNDLE_GROUPS).sort(),
    "every group has a container and every container names a real group");
  for (const g of BUNDLE_CONTAINERS) {
    const keys = BUNDLE_GROUPS[g.group];
    const html = bundleContainerHTML(g.group, g.label, keys);
    assert.ok(html.includes(`data-group="${g.group}"`), `${g.group}: the container is tagged`);
    assert.ok(html.includes(g.label), `${g.group}: its heading is rendered`);
    const alias = { schools: "Spell Focus Mastery", spellpower: "Potency" }[g.group];
    const shortcuts = [...html.matchAll(/data-priority-alias="([^"]+)"/g)].map((m) => m[1]);
    assert.deepStrictEqual(shortcuts, alias ? [alias] : []);
    const count = keys.length + shortcuts.length;
    assert.ok(html.includes(`data-count="${g.group}">${count}<`), `${g.group}: count includes each choice`);
    const chips = (html.match(/data-bundle="/g) || []).length;
    assert.strictEqual(chips, keys.length, `${g.group}: one chip per bundle`);
  }
});

test("U1: the packages group gets a heading it never had", () => {
  // It shipped as an untagged row above four tagged ones, which is half of why
  // the area read as loose chips rather than as groups.
  const pkg = BUNDLE_CONTAINERS.find((g) => g.group === "packages");
  assert.ok(pkg && pkg.label, "packages has a heading");
  const html = bundleContainerHTML("packages", pkg.label, BUNDLE_GROUPS.packages);
  assert.ok(html.includes("wz-bundle-tag"), "and renders it in the header");
});

test("U1: no container can be collapsed, and no rule hides a container body", () => {
  // The standing decision against reinstating the reveal. Asserted on BOTH the
  // markup and the stylesheet, because either one alone could reintroduce it:
  // a <details> in the markup, or a `display: none` keyed to the box in CSS.
  const html = BUNDLE_CONTAINERS
    .map((g) => bundleContainerHTML(g.group, g.label, BUNDLE_GROUPS[g.group])).join("");
  for (const bad of ["<details", "<summary", "aria-expanded", "data-collapse", "hidden"]) {
    assert.ok(!html.includes(bad), `container markup must not carry ${bad}`);
  }
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const boxRules = css.split("\n").filter((l) => /\.wz-bundle-(box|body|head|grid)/.test(l));
  assert.ok(boxRules.length, "the container rules exist");
  for (const rule of boxRules) {
    assert.ok(!/display:\s*none/.test(rule),
      `no container rule may hide its body — found: ${rule.trim()}`);
  }
});

test("U1: the grid sizes to volume and viewport, with no JavaScript measuring", () => {
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const grid = srcBetween(css, ".wz-bundle-grid {", "}", "bundle grid");
  assert.ok(/grid-template-columns:\s*repeat\(auto-fit/.test(grid),
    "auto-fit is what fits as many columns as the width allows");
  assert.ok(/minmax\(/.test(grid), "and minmax is what collapses it to one column when narrow");
  // The sizing must not be computed in JS — that would drift from the CSS and
  // reintroduce the render-vs-handler split the repo has been bitten by.
  const region = srcBetween(WIZARD_SRC, "function bundleContainerHTML", "\n}", "container renderer");
  for (const b of ["offsetWidth", "clientWidth", "getBoundingClientRect", "matchMedia"]) {
    assert.ok(!region.includes(b), `the renderer must not measure the viewport (${b})`);
  }
});

test("U7: every stored kind appears, and an empty one renders as empty", () => {
  // Omitting an empty group would make "what is stored" and "what this panel
  // shows" two different questions, and a player sent here by the storage-full
  // message could not tell an empty store from one the panel forgot.
  const model = storedItemsModel({ builds: [], bundles: [], versions: [], farming: {} });
  assert.deepStrictEqual(model.map((g) => g.kind), ["builds", "bundles", "versions", "farming"]);
  for (const g of model) assert.strictEqual(g.items.length, 0);
  const html = storedItemsHTML(model, "panel");
  for (const kind of ["builds", "bundles", "versions", "farming"]) {
    assert.ok(html.includes(`data-kind="${kind}"`), `${kind} renders even when empty`);
  }
  assert.strictEqual((html.match(/wz-stored-empty/g) || []).length, 4, "each says so in words");
  assert.ok(!html.includes("data-del-kind"), "and offers nothing to delete");
});

test("U7: each stored item carries its own delete, routed by kind", () => {
  const model = storedItemsModel({
    builds: [{ name: "Tank", savedAt: "2026-08-25T00:00:00Z" }],
    bundles: [{ id: "b1", name: "Reaper", affixes: ["Constitution"] }],
    versions: [{ id: "v1", name: "snap", kind: "auto" }],
    farming: { Tank: { "Item A": true, "Item B": true } },
  });
  assert.deepStrictEqual(model.map((g) => g.items.length), [1, 1, 1, 1]);
  const html = storedItemsHTML(model, "panel");
  for (const [kind, id] of [["builds", "Tank"], ["bundles", "b1"], ["versions", "v1"], ["farming", "Tank"]]) {
    assert.ok(new RegExp(`data-del-kind="${kind}"[^>]*data-del-id="${id}"`).test(html),
      `${kind}/${id} has a delete bound to its own kind`);
  }
});

test("U7: the notes count what the row actually holds, and pluralize", () => {
  const model = storedItemsModel({
    bundles: [{ id: "b1", name: "One", affixes: ["Constitution"] },
      { id: "b2", name: "Two", affixes: ["Constitution", "Dodge"] }],
    farming: { Solo: { A: true }, Many: { A: true, B: true, C: true } },
  });
  const bundles = model.find((g) => g.kind === "bundles").items;
  assert.deepStrictEqual(bundles.map((i) => i.note), ["1 stat", "2 stats"]);
  // Farming notes carry the #518 marker when the key names no saved build, so
  // this model passes the builds it should be reconciled against.
  const withBuilds = storedItemsModel({
    builds: [{ name: "Solo" }, { name: "Many" }],
    farming: { Solo: { A: true }, Many: { A: true, B: true, C: true } },
  });
  const farm = withBuilds.find((g) => g.kind === "farming").items;
  assert.deepStrictEqual(farm.map((i) => i.note), ["1 tick", "3 ticks"]);
  assert.deepStrictEqual(farm.map((i) => i.orphan), [false, false]);
});

test("#518: a farming entry with no saved build is marked, not hidden", () => {
  // Progress is filed under whatever was in the build-name field at tick time,
  // and that field does not have to name a saved build — so entries accrue under
  // names that were typed and never saved. Deleting a build cascades its own
  // progress; an entry that was never a build has no delete to ride on.
  const model = storedItemsModel({
    builds: [{ name: "Tank" }],
    farming: { Tank: { A: true }, "Tank v2": { B: true } },
  });
  const farm = model.find((g) => g.kind === "farming").items;
  const real = farm.find((i) => i.id === "Tank");
  const orphan = farm.find((i) => i.id === "Tank v2");
  assert.strictEqual(real.orphan, false, "a key naming a saved build is not an orphan");
  assert.ok(!/no saved build/.test(real.note));
  assert.strictEqual(orphan.orphan, true);
  assert.ok(/no saved build/.test(orphan.note), "and the row says why it is flagged");

  // Marked, not removed. The ticks are real work, and the player is the one who
  // knows whether that name still means something to them.
  assert.strictEqual(farm.length, 2, "an orphan is still listed");
  const html = storedItemsHTML(model, "panel");
  assert.ok(html.includes('data-del-kind="farming"') && html.includes('data-del-id="Tank v2"'),
    "and still deletable, which is what makes the marking actionable");
  assert.ok(/is-orphan/.test(html), "the marker reaches the render, not just the model");
});

test("U7: versions are their own group, not nested under a build", () => {
  // They carry no owner: versions.js holds no character reference and
  // listVersions takes no scope. Nesting them under a build would imply a
  // relationship the data does not record, and would leave the auto snapshots —
  // most of them — with nowhere to appear.
  const model = storedItemsModel({
    builds: [{ name: "Tank" }],
    versions: [{ id: "v1", name: "Tank — named", kind: "named" }, { id: "v2", name: "s", kind: "auto" }],
  });
  const versions = model.find((g) => g.kind === "versions");
  assert.strictEqual(versions.items.length, 2, "both snapshots appear at top level");
  const builds = model.find((g) => g.kind === "builds");
  assert.strictEqual(builds.items.length, 1);
  assert.ok(!JSON.stringify(builds.items).includes("v1"), "and none is filed under the build");
});

test("U7: a build delete in the list routes through the cascade coordinator", () => {
  // Not CharacterStore.deleteCharacter — that is the primitive and skips the
  // farming cleanup, which is the orphan U6 exists to prevent.
  const region = srcFrom(WIZARD_SRC, "function renderStored", 2600, "stored list wiring");
  assert.ok(/deleteBuildAndDependents/.test(region), "the coordinator is what the row calls");
  assert.ok(/deletionImpact/.test(region), "and the impact is read for the confirmation");
  assert.ok(region.indexOf("deletionImpact") < region.indexOf("deleteBuildAndDependents"),
    "impact BEFORE the delete — read after and it always reports zero");
});

test("#502: the version row is the caller deleteVersion never had", () => {
  // The storage-full message has told players to delete a version since #500,
  // while deleteVersion sat in versions.js with no caller anywhere.
  const region = srcFrom(WIZARD_SRC, "function renderStored", 3600, "stored list wiring");
  assert.ok(/VersionStore\.deleteVersion\(/.test(region), "this is that caller");
});

test("#530: the delete warning depends on the KIND, because the answer does", () => {
  // This replaces the half of #502's test that asserted "backups do not carry
  // version history" — copy that was true when U8 left every snapshot out and is
  // now false for two kinds of three. Saying it to everyone would be the same
  // defect pointed the other way: true for autos, false for exactly the snapshots
  // a player cares about.
  const region = srcFrom(WIZARD_SRC, "function renderStored", 3600, "stored list wiring");
  assert.ok(/isAuthoredKind/.test(region),
    "the warning asks the store which kind this is, rather than assuming");
  assert.ok(/restore it from a backup/.test(region), "the authored branch says it comes back");
  assert.ok(/captured automatically and is not carried/.test(region),
    "and the auto branch still says it does not");
  assert.ok(!/backups do not carry version history/.test(WIZARD_SRC),
    "the blanket claim is gone — it is no longer true");
});

test("U4: applying a bundle REPLACES the ranking, in the bundle's order", () => {
  const bundle = { id: "b1", name: "T", affixes: ["Constitution", "Dodge"],
    floors: { Constitution: 40 }, caps: { Dodge: 60 } };
  const next = applySavedBundle(bundle, ["Melee Power", "Strength", "Doublestrike"]);
  assert.deepStrictEqual(next.priorities, ["Constitution", "Dodge"],
    "no stat from the previous ranking survives unless the bundle carries it");
  assert.deepStrictEqual(next.targetFloors, { Constitution: 40 });
  assert.deepStrictEqual(next.targetCaps, { Dodge: 60 });
});

test("U4: the old ranking's bounds do not survive the replace", () => {
  // Carrying them forward would leave bounds keyed to stats the new ranking does
  // not have — the orphan the store's write boundary refuses on the way in.
  const next = applySavedBundle({ affixes: ["Constitution"], floors: {}, caps: {} },
    ["Dodge", "Melee Power"]);
  assert.deepStrictEqual(next.targetFloors, {});
  assert.deepStrictEqual(next.targetCaps, {});
});

test("U4: applying preserves the player's Utility tier decision", () => {
  // A bundle carries no sentinel, and newPriorityList seeds one into every
  // ranking — so a wholesale replace would silently remove a tier-level setting
  // the player never asked to change.
  const S = require("../web/model.js").UTILITY_SENTINEL;
  const bundle = { affixes: ["Constitution", "Dodge"] };
  const kept = applySavedBundle(bundle, ["Melee Power", S]);
  assert.deepStrictEqual(kept.priorities, ["Constitution", "Dodge", S],
    "the tier survives, at the bottom — its seeded default");
  const absent = applySavedBundle(bundle, ["Melee Power"]);
  assert.deepStrictEqual(absent.priorities, ["Constitution", "Dodge"],
    "and a player who removed the tier does not get it back");
  const moved = applySavedBundle(bundle, [S, "Melee Power"]);
  assert.deepStrictEqual(moved.priorities, ["Constitution", "Dodge", S],
    "a dragged tier keeps its presence, not its index — rank 1 of a different list is a different decision");
});

// ---- #529 — a bundle saved under an older catalog: migrate what can be, disclose the rest ----
const bundleVocab = () => {
  const v = pickerVocabulary(realData);
  return v;
};

test("#529: a name the catalog no longer knows is reported STALE with its rank, and kept in place", () => {
  const v = bundleVocab();
  const j = bundleStaleNames({ affixes: ["Constitution", "Zzz Retyped Stat", "Dodge"] }, v);
  assert.deepStrictEqual(j.priorities, ["Constitution", "Zzz Retyped Stat", "Dodge"], "nothing dropped, nothing reordered");
  assert.deepStrictEqual(j.stale, [{ name: "Zzz Retyped Stat", rank: 2 }]);
  assert.deepStrictEqual(j.substitutions, []);
  const first = bundleStaleNames({ affixes: ["Zzz Retyped Stat", "Dodge"] }, v);
  assert.deepStrictEqual(first.stale, [{ name: "Zzz Retyped Stat", rank: 1 }], "#1 being dead is reported as #1");
});

test("#529: a name that MIGRATES is not stale — it becomes the stats it stands for, as a saved character's would", () => {
  const v = bundleVocab();
  // `Dexterity Skills` is an expanded-away umbrella (five skills); a bundle saved
  // with it restores the five, reported as a substitution, and is not stale.
  const j = bundleStaleNames({ affixes: ["Dexterity Skills", "Constitution"] }, v);
  assert.ok(!j.stale.length, JSON.stringify(j.stale));
  assert.deepStrictEqual(j.priorities.slice(0, 5), ["Balance", "Hide", "Move Silently", "Open Lock", "Tumble"]);
  assert.strictEqual(j.priorities[5], "Constitution");
  assert.strictEqual(j.substitutions.length, 1);
  assert.strictEqual(j.substitutions[0].from, "Dexterity Skills");
  // An alias spelling resolves, and is not stale either.
  const alias = bundleStaleNames({ affixes: ["MRR"] }, v);
  assert.deepStrictEqual(alias.priorities, ["Magical Sheltering"]);
  assert.deepStrictEqual(alias.stale, []);
});

test("#529: applySavedBundle migrates with a vocabulary and drops a bound keyed to a replaced name, disclosed", () => {
  const v = bundleVocab();
  const next = applySavedBundle({ affixes: ["Dexterity Skills", "Constitution", "Zzz Gone"],
    floors: { "Dexterity Skills": 10, Constitution: 40 }, caps: { "Zzz Gone": 5 } }, ["Melee Power"], v);
  assert.strictEqual(next.priorities[5], "Constitution");
  assert.strictEqual(next.priorities[6], "Zzz Gone", "the stale name is restored in place, at its rank");
  assert.deepStrictEqual(next.targetFloors, { Constitution: 40 }, "a floor keyed to the umbrella cannot be re-keyed by guess");
  assert.deepStrictEqual(next.targetCaps, { "Zzz Gone": 5 }, "a bound on a stale name rides with it — the name is still ranked");
  assert.deepStrictEqual(next.droppedBounds, [{ stat: "Dexterity Skills", kind: "min", value: 10 }]);
  assert.deepStrictEqual(next.stale, [{ name: "Zzz Gone", rank: 7 }]);
  // Without a vocabulary the pre-#529 behavior is byte-identical: names as saved.
  const plain = applySavedBundle({ affixes: ["Dexterity Skills", "Zzz Gone"], floors: { "Dexterity Skills": 10 }, caps: {} }, []);
  assert.deepStrictEqual(plain.priorities, ["Dexterity Skills", "Zzz Gone"]);
  assert.deepStrictEqual(plain.targetFloors, { "Dexterity Skills": 10 });
  assert.deepStrictEqual(plain.stale, []);
});

test("#529: the chip, the confirm, and the status line all say the same thing, before and after", () => {
  const v = bundleVocab();
  const html = savedBundlesHTML([{ id: "b1", name: "Old", affixes: ["Zzz Gone", "Constitution"] },
                                 { id: "b2", name: "Fine", affixes: ["Constitution"] }], v);
  assert.ok(/data-stale-count="1"/.test(html), "the chip badges the stale count");
  assert.ok(/has-stale/.test(html) && /#1 Zzz Gone/.test(html), "and names it with its rank in the title");
  assert.ok(!/data-saved-bundle="b2"[^>]*no longer/.test(html), "a healthy bundle carries no badge");
  const withoutVocab = savedBundlesHTML([{ id: "b1", name: "Old", affixes: ["Zzz Gone"] }]);
  assert.ok(!/has-stale/.test(withoutVocab), "no vocabulary, no judgement — the pre-#529 chip");
  const confirm = applyBundleConfirmText("Old", 3, [{ name: "Zzz Gone", rank: 1 }]);
  assert.ok(/discarded/.test(confirm) && /#1 \u201CZzz Gone\u201D/.test(confirm) && /no longer in this catalog/.test(confirm),
    "the confirm names the dead priority BEFORE the replace");
  assert.ok(/nothing was dropped or reordered/.test(staleBundleText([{ name: "Zzz Gone", rank: 1 }])));
  assert.strictEqual(staleBundleText([]), null);
  assert.ok(/2 ranked stats are/.test(staleBundleText([{ name: "A", rank: 1 }, { name: "B", rank: 4 }])));
});

test("U4: the replace confirmation says what is discarded", () => {
  const t = applyBundleConfirmText("Reaper Tank", 5);
  assert.ok(t.includes("Reaper Tank"), "names the bundle");
  assert.ok(/5 stats/.test(t) && /discarded/.test(t), "and what is lost, by count");
  assert.ok(/1 stat\b/.test(applyBundleConfirmText("X", 1)), "singular at one");
});

test("U4: presets still APPEND — the two verbs stay separate", () => {
  // The whole reason apply is a separate path rather than a mode flag: a preset
  // can never take the replace branch.
  const rv = buildPickerVocabulary(realData);
  const base = ["Constitution"];
  // A real bundle KEY, not a group name — "Tactics" is the container's heading,
  // and Stunning is one of its individual choices.
  const out = addBundle("Stunning", base, rv);
  assert.strictEqual(out[0], "Constitution", "the existing ranking survives a preset");
  assert.ok(out.length > 1, "and the preset's affixes are added to it");
  const region = srcBetween(WIZARD_SRC, "root.querySelectorAll(\"[data-saved-bundle]\")",
    "data-rename-bundle", "apply handler");
  assert.ok(!/addBundle\(/.test(region), "the apply handler never calls the append path");
});

test("#1317: Tactics appends Shatter independently of Sundering and preserves saved ranks", () => {
  const html = bundleContainerHTML("tactics", "Tactics", BUNDLE_GROUPS.tactics);
  assert.ok(html.includes('data-bundle="Shatter"'));
  const vocab = buildPickerVocabulary(realData);
  const expected = ["Constitution", "Sundering", "Shatter"];
  const ranked = addBundle("Shatter", ["Constitution", "Sundering"], vocab);
  assert.deepStrictEqual(ranked, expected);
  assert.deepStrictEqual(addBundle("Shatter", ranked, vocab), expected);
  const persist = require("../web/persist.js");
  const values = new Map();
  const storage = { getItem: key => values.get(key) || null, setItem: (key, value) => values.set(key, value) };
  persist.saveCharacter(persist.serializeCharacter("Tactics", { priorities: ranked }, null, "test"), storage);
  assert.deepStrictEqual(persist.loadCharacter("Tactics", storage).inputs.priorities, expected);
});

test("U5: rename and delete ride with a saved chip, and presets carry neither", () => {
  const mine = savedBundlesHTML([{ id: "b1", name: "Mine", affixes: ["Constitution"] }]);
  assert.ok(mine.includes('data-rename-bundle="b1"') && mine.includes('data-delete-bundle="b1"'));
  const preset = bundleContainerHTML("tactics", "Tactics", BUNDLE_GROUPS.tactics);
  assert.ok(!/data-rename-bundle|data-delete-bundle/.test(preset),
    "a preset chip renders no rename or delete");
});

test("U5: the rename and delete handlers accept only saved-bundle ids", () => {
  // An absent control is a UI state, not a guarantee. These handlers are bound
  // by the saved-only selectors, so a preset key has no path into them.
  // A fixed window, not a marker pair: "        }" is a SUBSTRING of every deeper
  // indentation, so indexOf finds it inside the first nested block and the slice
  // ends before the delete handler. This is the #450 hazard in miniature.
  const region = srcFrom(WIZARD_SRC, "// plan U5 — rename and delete", 3000, "U5 handlers");
  assert.ok(/\[data-rename-bundle\]/.test(region) && /\[data-delete-bundle\]/.test(region),
    "both handlers bind on saved-only selectors");
  assert.ok(!region.includes(".wz-bundle[data-bundle]"),
    "the preset selector appears nowhere in the rename or delete wiring");
  assert.ok(/listBundles\(\)\.find/.test(region),
    "and each resolves the id against the store before acting on it");
});

test("U5: a cancelled rename prompt is not an empty name", () => {
  // window.prompt returns null on cancel and "" when the field was cleared. Those
  // are different intents and collapsing them would rename a bundle to nothing.
  // #518 — anchored on the BUNDLE prompt specifically. `const next = window.prompt`
  // stopped being unique when the build rename added a second prompt earlier in
  // the file, and indexOf takes the first: the window then closed on a
  // renderSavedBundles call before it ever reached this handler.
  const region = srcBetween(WIZARD_SRC, 'window.prompt("Rename this bundle:"', "renderSavedBundles", "bundle rename handler");
  assert.ok(/next == null/.test(region), "cancel is checked before the value is trimmed");
  assert.ok(/A bundle needs a name/.test(region), "and an emptied field is refused with a reason");
});

test("U5: the delete confirmation names the bundle and what goes with it", () => {
  const t = deleteBundleConfirmText("Reaper Tank", 12);
  assert.ok(t.includes("Reaper Tank") && /12 ranked stats/.test(t));
  assert.ok(/builds are not affected/i.test(t),
    "a bundle is not owned by a character, and the sentence says so");
  const one = deleteBundleConfirmText("X", 1);
  assert.ok(/1 ranked stat\b/.test(one), "singular at one");
  assert.ok(/its bounds/.test(one) && !/their bounds/.test(one),
    "and the pronoun agrees — caught live as \"1 ranked stat and their bounds\"");
});

test("U3: a save captures the ranking's affixes, their ORDER, and their bounds", () => {
  const rec = bundleFromRanking("b1", "Reaper Tank",
    ["Constitution", "Dodge", "Melee Power"],
    { Constitution: 40 }, { Dodge: 60 });
  assert.deepStrictEqual(rec.affixes, ["Constitution", "Dodge", "Melee Power"],
    "order is the build — #1 is maximized first");
  assert.deepStrictEqual(rec.floors, { Constitution: 40 });
  assert.deepStrictEqual(rec.caps, { Dodge: 60 });
});

test("U3: a save captures NO declared credit and no character-level setting", () => {
  // The portability guarantee. A credit describes one character's enhancements,
  // so a bundle carrying one would assert it on the next character it is applied
  // to and the solver would act on a claim the player never made.
  const rec = bundleFromRanking("b1", "T", ["Constitution"], { Constitution: 40 }, {});
  assert.deepStrictEqual(Object.keys(rec).sort(),
    ["affixes", "caps", "floors", "id", "name", "savedAt"],
    "the record carries the goal and nothing about a character");
  // And the caller cannot smuggle one past the store's write boundary.
  const B = require("../web/saved-bundles.js");
  const smuggled = B.makeBundle({ id: "b1", name: "T", affixes: ["Constitution"],
    declaredCredits: { x: 1 }, craftingRung: "everything", race: "Dwarf" });
  for (const k of ["declaredCredits", "craftingRung", "race"]) {
    assert.ok(!(k in smuggled), `${k} must not survive a save`);
  }
});

test("U3: the Utility tier sentinel is not saved as an affix", () => {
  // It is not a vocab stat and deliberately never joins `known`; a bundle that
  // stored it would restore a row the picker cannot describe.
  const sentinel = require("../web/model.js").UTILITY_SENTINEL;
  const rec = bundleFromRanking("b1", "T", ["Constitution", sentinel, "Dodge"], {}, {});
  assert.deepStrictEqual(rec.affixes, ["Constitution", "Dodge"]);
});

test("U3: with no saved bundles, My bundles is an empty STATE, not an empty box", () => {
  const html = savedBundlesHTML([]);
  assert.ok(html.includes('data-group="mine"'), "the container renders");
  assert.ok(/data-count="mine">0</.test(html), "and says zero rather than looking broken");
  assert.ok(/wz-bundle-empty/.test(html), "with copy explaining what a saved bundle is for");
  assert.ok(html.includes('id="wz-bundle-save"'),
    "and the save action, which is the only way a bundle is ever created");
  assert.ok(!html.includes("data-saved-bundle"), "no chips");
});

test("U3: saved bundles render as chips, and the count matches", () => {
  const html = savedBundlesHTML([
    { id: "b1", name: "Reaper Tank", affixes: ["Constitution", "Dodge"] },
    { id: "b2", name: "EE Caster", affixes: ["Evocation Focus"] },
  ]);
  assert.ok(/data-count="mine">2</.test(html));
  assert.ok(html.includes('data-saved-bundle="b1"') && html.includes('data-saved-bundle="b2"'));
  assert.ok(html.includes("Reaper Tank") && html.includes("EE Caster"));
  assert.ok(html.includes('id="wz-bundle-save"'), "the save action stays available when populated");
  assert.ok(!/wz-bundle-empty/.test(html), "and the empty copy is gone");
});

test("U3: My bundles uses the SAME container chrome as the presets", () => {
  // One chrome, two bodies. A second box implementation is how the shelf would
  // come to look like two different features.
  const mine = savedBundlesHTML([]);
  const preset = bundleContainerHTML("tactics", "Tactics", BUNDLE_GROUPS.tactics);
  for (const cls of ["wz-bundle-box", "wz-bundle-head", "wz-bundle-tag", "wz-bundle-count", "wz-bundle-body"]) {
    assert.ok(mine.includes(cls) && preset.includes(cls), `both boxes carry ${cls}`);
  }
  assert.ok(!/<details|<summary|aria-expanded/.test(mine), "and My bundles collapses no more than the presets do");
});

test("U3: a saved-bundle name is escaped on the way into the markup", () => {
  const html = savedBundlesHTML([{ id: "b1", name: '<img src=x onerror=1>', affixes: [] }]);
  assert.ok(!html.includes("<img"), "a name is player input and reaches the DOM as text");
  assert.ok(html.includes("&lt;img"), "escaped, not stripped");
});

test("U3: a one-stat bundle reads \"1 stat\", not \"1 stats\"", () => {
  // Caught live rather than by a test — the first real save produced "1 stats".
  // Both the chip tooltip and the save confirmation carry the count, so both had
  // to be fixed and both are pinned here.
  const one = savedBundlesHTML([{ id: "b1", name: "Solo", affixes: ["Constitution"] }]);
  assert.ok(/1 stat"/.test(one) && !/1 stats/.test(one), "the chip tooltip is singular");
  const many = savedBundlesHTML([{ id: "b1", name: "Big", affixes: ["Constitution", "Dodge"] }]);
  assert.ok(/2 stats"/.test(many), "and plural when it should be");
  const region = srcBetween(WIZARD_SRC, "function wireSavedBundles", "wireSavedBundles();", "save wiring");
  assert.ok(/\? "stat" : "stats"/.test(region), "the save confirmation pluralizes too");
});

test("U3: no pending bundle state is held on `state` or in a closure", () => {
  // KTD3 asked for a reset on character load. This holds no pending state at all,
  // which is stronger: the name lives in the DOM input until the moment of save.
  // `state` outlives a character, and a closure variable escapes both that
  // convention AND the tests that grep the load path for `state.*` resets — the
  // gap a staged block-selection Set already fell through. This guard exists so a
  // later change cannot quietly reintroduce it.
  const region = srcBetween(WIZARD_SRC, "function wireSavedBundles", "wireSavedBundles();", "save wiring");
  assert.ok(!/state\.bundle/i.test(region), "no per-character bundle field is written");
  assert.ok(/nameEl\.value/.test(region), "the name is read from the DOM at save time");
  const declares = srcBetween(WIZARD_SRC, "const bundleBox = ", "function wireSavedBundles", "save closure");
  assert.ok(!/\blet\s+pending|\bvar\s+pending|new Set\(\)/.test(declares),
    "no closure-scoped accumulator outlives the character it was staged for");
});

// ---- the Gear pool step's folds ------------------------------------------------

test("Gear pool: every subsection is the same fold, and none is left flat", () => {
  // The step used to be flat `.wz-pinbox` blocks separated by a top border, with
  // one differently-styled <details> among them. Uniformity is the fix, so it is
  // the thing asserted: one shape, one caret, one status idiom.
  const step = srcBetween(WIZARD_SRC, "function stepPool()", "// U3 — pre-solve item pinning helpers", "stepPool");
  const folds = step.match(/poolFold\("([a-z]+)"/g) || [];
  const keys = folds.map((m) => m.slice('poolFold("'.length, -1));
  assert.deepStrictEqual(keys.sort(),
    ["acquisition", "block", "custom", "overrides", "packs", "pin", "setaug", "setex", "setpin"],
    "every Gear pool subsection goes through poolFold (#773 added the player's own items)");
  assert.ok(!/class="wz-pinbox/.test(step),
    "no subsection is still a flat wz-pinbox — that is the shape this replaced");
});

test("Gear pool: every fold states its own condition while closed", () => {
  // A fold that names itself and nothing else hides a setting the player made.
  // Each key must have a status branch, and none may fall through to "".
  const fn = srcBetween(WIZARD_SRC, "function poolStatus(key)", "function stepPool()", "poolStatus");
  for (const key of ["acquisition", "pin", "block", "packs", "setaug", "setpin", "setex", "overrides", "custom"]) {
    assert.ok(new RegExp(`case "${key}":`).test(fn), `${key} has no status branch`);
  }
});

test("Gear pool: fold state is remembered, because the step re-renders wholesale", () => {
  // Several handlers on this step re-render everything. Without this the fold the
  // player just opened would snap shut under them — worse than not folding.
  assert.ok(/state\.poolOpen/.test(WIZARD_SRC), "open state is kept on state, not in the DOM");
  const bind = srcBetween(WIZARD_SRC, 'details[data-poolfold]', "const psearch", "poolfold binding");
  assert.ok(/ontoggle/.test(bind), "the folds write their open state back");
  assert.ok(/dataset\.poolfold/.test(bind),
    "bound by data attribute, so a new section needs no new binding");
});

test("#509: the Set Augment summary label has ONE spelling, and it counts", () => {
  // The section became one of the Gear pool folds, and every fold on that step
  // states its own condition while closed — "nothing pinned", "nothing blocked".
  // So zero now reads as "none owned" rather than as a bare title: a fold that
  // says nothing about its state hides the setting it is folding.
  assert.strictEqual(setAugSummaryLabel(0), "Set Augments I own · none owned",
    "a closed fold has to say it is empty, not just name itself");
  assert.strictEqual(setAugSummaryLabel(1), "Set Augments I own · 1 selected");
  assert.strictEqual(setAugSummaryLabel(21), "Set Augments I own · 21 selected");
  // Junk in, the empty reading out — never "· NaN selected" in front of a player.
  for (const junk of [undefined, null, "", NaN, "seven"]) {
    assert.strictEqual(setAugSummaryLabel(junk), "Set Augments I own · none owned",
      `junk ${String(junk)}`);
  }
  // The markup must RENDER the helper rather than re-spelling it. Two spellings of
  // a label that carries a count is a wrong number waiting to happen, and the
  // inline-update path means the string genuinely appears in more than one place.
  // The section is one of the Gear pool folds now, so the title comes from
  // `poolFold` and the count from `setAugStatus` — but they must still be ONE
  // spelling shared with the inline handler, which is what this guards.
  const region = srcBetween(WIZARD_SRC, 'poolFold("setaug"', '"wz-setaug")', "setaug panel");
  assert.ok(/poolStatus\("setaug"\)/.test(region), "the fold renders the shared status helper");
  assert.ok(!/\d+ selected/.test(region), "no hand-spelled copy of the count survives in the markup");
  // And the two helpers are the same string: the handler patches the summary
  // inline, so a second spelling would replace the first on the player's first tick.
  assert.strictEqual(setAugSummaryLabel(3), `Set Augments I own · ${setAugStatus(3)}`);
  assert.strictEqual(setAugSummaryLabel(0), `Set Augments I own · ${setAugStatus(0)}`);
});

test("#509: the bulk pair exists, is inert-aware, and never clears retained ticks", () => {
  // Sliced to the bulk BLOCK, not to the panel: the checkbox list below it carries
  // the same inert gate, so a panel-wide slice would count three and the assertion
  // would pass for the wrong reason (or fail for one).
  const region = srcBetween(WIZARD_SRC, 'id="wz-setaug-bulk"', "</div>", "setaug bulk");
  assert.ok(/id="wz-setaug-all"/.test(region) && /id="wz-setaug-none"/.test(region),
    "select-all AND clear-all — one without the other means a mis-click costs 21 unticks");
  assert.ok(!/data-setaug=/.test(region), "the slice stops before the checkbox list");
  // Both are rendered disabled on the rung that excludes the family, exactly like
  // the checkboxes beside them.
  const disabled = region.match(/setAugInert \? " disabled" : ""/g) || [];
  assert.strictEqual(disabled.length, 2, "both bulk buttons carry the inert gate, not just one");

  // The handler must ALSO refuse when inert — a disabled attribute is a UI state,
  // not a guarantee, and #346 U2 keeps a player's ticks across the rung so they
  // return when they climb back. A Clear that fired anyway would destroy exactly
  // what that rule preserves.
  const handler = srcBetween(WIZARD_SRC, "const setAugBulk =", "const setAugAll =", "setaug bulk handler");
  assert.ok(/_rungExcludesNicheCrafting\(/.test(handler),
    "the bulk handler re-checks the rung before writing state");
  assert.ok(handler.indexOf("_rungExcludesNicheCrafting") < handler.indexOf("state.ownedSetAugments ="),
    "and it checks BEFORE the write, not after");
});

test("#509: one sync drives the boxes, the summary and the buttons", () => {
  // render() is not available here — #wz-setaug does not persist its open state,
  // so re-rendering would close the panel under the player mid-edit. That is why
  // everything is patched inline, and why it must be patched in ONE place.
  const sync = srcBetween(WIZARD_SRC, "const syncSetAug =", "setAugBoxes().forEach", "syncSetAug");
  assert.ok(/cb\.checked = owned\.has\(/.test(sync), "syncs the checkboxes");
  assert.ok(/setAugSummaryLabel\(owned\.size\)/.test(sync), "syncs the summary off the helper");
  assert.ok(/all\.disabled = inert \|\| owned\.size === total/.test(sync)
    && /none\.disabled = inert \|\| owned\.size === 0/.test(sync),
    "syncs both buttons, and inertness is re-read rather than inferred from the"
    + " button's own disabled state — inferring it let a single untick re-enable a"
    + " control the rung is supposed to hold shut");
});


// Slice a single step render function's returned <section>…</section> template.
function stepTemplate(name) {
  const start = WIZARD_SRC.indexOf(`function ${name}(`);
  assert.ok(start !== -1, `${name} exists`);
  const end = WIZARD_SRC.indexOf("</section>", start);
  assert.ok(end !== -1, `${name} returns a <section>`);
  return WIZARD_SRC.slice(start, end);
}
// The action row: from the (single) `class="wz-actions"` to the template end.
function actionRow(name) {
  const tpl = stepTemplate(name);
  const i = tpl.indexOf('class="wz-actions"');
  assert.ok(i !== -1, `${name} has a .wz-actions row`);
  return tpl.slice(i);
}

// steps → { advance: token that must sit bottom-right, back: token bottom-left (or null) }
const NAV = {
  stepIntro: { advance: "data-next", back: null },
  stepCharacter: { advance: "data-next", back: "data-back" },
  stepPool: { advance: "data-next", back: "data-back" },
  stepPriorities: { advance: "data-solve", back: "data-back" },
  // #431 U3 (KTD8) — save takes the results bar's terminal slot and Edit
  // character moves before the spacer. The token is the RENDERER'S CALL, not the
  // button id: the bar's source holds an interpolation, not the rendered markup.
  stepResults: { advance: "saveControl(", back: 'data-goto="priorities"' },
};

test("U4/#105: every step exposes its advance control bottom-right (after the spacer)", () => {
  for (const [name, nav] of Object.entries(NAV)) {
    const row = actionRow(name);
    const spacer = row.indexOf('class="wz-spacer"');
    const adv = row.indexOf(nav.advance);
    assert.ok(spacer !== -1, `${name} action row has a wz-spacer`);
    assert.ok(adv !== -1, `${name} action row has its advance control (${nav.advance})`);
    assert.ok(adv > spacer, `${name}: advance control sits AFTER the spacer (bottom-right)`);
  }
});

test("U4/#105: steps with a back control expose it bottom-left (before the spacer)", () => {
  for (const [name, nav] of Object.entries(NAV)) {
    if (!nav.back) continue;
    const row = actionRow(name);
    const spacer = row.indexOf('class="wz-spacer"');
    const back = row.indexOf(nav.back);
    assert.ok(back !== -1, `${name} action row has its back control (${nav.back})`);
    assert.ok(back < spacer, `${name}: back control sits BEFORE the spacer (bottom-left)`);
  }
});

test("U4/#105: step 1 (intro) aligns like the others — action row + spacer, no back", () => {
  const row = actionRow("stepIntro");
  assert.ok(row.includes('class="wz-spacer"'), "intro has a spacer so advance is bottom-right");
  assert.ok(!row.includes("data-back"), "intro has no back control (it is the first step)");
});

test("U4/#105: step 5 (results) nav is in the bottom action bar, not the header", () => {
  const tpl = stepTemplate("stepResults");
  // The results header must no longer host the nav buttons…
  // #450 — anchored end marker, and a positive assertion over the slice. The
  // negative below is satisfied by an empty string, so without both of these an
  // inverted slice reports the header clean while reading nothing at all.
  const headAt = tpl.indexOf("wz-results-head");
  assert.ok(headAt >= 0, "the results header is in the template");
  const head = tpl.slice(headAt, tpl.indexOf('class="wz-actions"', headAt));
  assert.ok(/wz-eyebrow/.test(head), "and the slice really spans it");
  assert.ok(!head.includes("data-goto"), "results header no longer carries the goto nav");
  // …they now live in the bottom .wz-actions row, both preserved.
  const row = actionRow("stepResults");
  assert.ok(row.includes('data-goto="priorities"'), "Adjust-priorities relocated to the bottom bar");
  assert.ok(row.includes('data-goto="character"'), "Edit-character relocated to the bottom bar");
});

// ---- plan 003 U1 — Two Weapon Fighting declaration (R1, R2, R9, R11) ----

test("U1/003: buildQuery emits the declaration; undeclared is false", () => {
  const on = buildQuery(Object.assign(baseState(), { twoWeaponFighting: true }));
  assert.strictEqual(on.twoWeaponFighting, true, "a declared build emits the flag");
  const off = buildQuery(baseState());
  assert.strictEqual(off.twoWeaponFighting, false, "an undeclared build emits false, never undefined");
  // A pre-U1 state object has no field at all and must still resolve to false.
  const legacy = baseState(); delete legacy.twoWeaponFighting;
  assert.strictEqual(buildQuery(legacy).twoWeaponFighting, false, "a state without the field defaults to undeclared");
});

test("U1/003 (R1): the declaration is a character-step control, not an off-hand one", () => {
  const tpl = stepTemplate("stepCharacter");
  assert.ok(tpl.includes('id="wz-twf"'), "the declaration control renders on the character step");
  assert.ok(/Two Weapon Fighting/.test(tpl), "the control names the feat it declares");
});

test("U1/003 (R11): the declaration control is announced and keyboard-operable", () => {
  const tpl = stepTemplate("stepCharacter");
  const i = tpl.indexOf('id="wz-twf"');
  assert.ok(i !== -1, "the control exists");
  // The shipped chip convention is a real <button> (focusable, Enter/Space native).
  // aria-pressed is what makes its on/off state audible to a screen reader.
  const control = tpl.slice(i, i + 600);
  assert.ok(/<button/.test(control), "a real button, so it is focusable and Enter/Space works");
  assert.ok(/aria-pressed=/.test(control), "aria-pressed announces the declared state");
});

test("U1/003 (R2): changing combat style resets gear picks but never the declaration", () => {
  // The style handler is the one site that clears adjacent gear state. The
  // declaration is character state (Product Contract Key Decision 2), so it must
  // not join that reset — a style switch cannot silently un-declare a feat.
  const h = WIZARD_SRC.slice(WIZARD_SRC.indexOf("#wz-style .wz-chip"));
  const body = h.slice(0, h.indexOf("});"));
  assert.ok(/state\.offHandWeapons\s*=\s*\[\]/.test(body), "the style reset still clears off-hand weapon picks");
  assert.ok(!/twoWeaponFighting/.test(body), "the style reset must not touch the declaration");
});

test("U1/003 (R9): the declaration is restored on load, defaulting to undeclared", () => {
  const load = WIZARD_SRC.slice(WIZARD_SRC.indexOf("state.offHandWeapons = Array.isArray(i.offHandWeapons)"));
  const near = load.slice(0, 1200);
  // U4 layered the migration on top; a save with neither the field nor the old
  // opt-in still resolves to undeclared through both terms.
  assert.ok(/state\.twoWeaponFighting\s*=\s*state\.twfMigrated \|\| !!i\.twoWeaponFighting/.test(near),
    "the load path restores the declaration, coercing a missing field to false");
  assert.strictEqual(twfMigrationNeeded({}), false, "…and a bare pre-U1 save does not migrate");
});

// ---- plan 003 U5 — a hand target in the pin flow (R6, R7, R8, R11) ----

const oneHandWeapon = { source_item: "Longsword", variant_id: "Longsword", slot: "Weapon",
  category: "weapon", type: "Long Swords", ml: 20, minimum_level: 20, verification: "verified",
  affixes: [{ name: "Constitution", type: "Enhancement", value: 8, unit: "flat" }],
  scaling: [], set_bonus: [], augment_slots: [] };
const twoHandWeapon = { ...oneHandWeapon, source_item: "Greatsword", variant_id: "Greatsword", type: "Great Swords" };
const pinShield = { source_item: "Tower Shield", variant_id: "Tower Shield", slot: "Off Hand",
  type: "Tower shields", ml: 20, minimum_level: 20, verification: "verified",
  affixes: [{ name: "Constitution", type: "Enhancement", value: 25, unit: "flat" }],
  scaling: [], set_bonus: [], augment_slots: [] };
const pinRing = { source_item: "Ring", variant_id: "Ring", slot: "Ring", ml: 20, minimum_level: 20,
  verification: "verified", affixes: [], scaling: [], set_bonus: [], augment_slots: [] };

test("U5/003 (R6): pinWornSlotOf routes a weapon to the hand it was pinned to", () => {
  // The shipped line sent EVERY weapon to "Main Hand" unconditionally, so an
  // off-hand weapon pin could not be expressed at all — half the reported bug.
  assert.strictEqual(pinWornSlotOf(oneHandWeapon), "Main Hand", "default is unchanged: Main hand");
  assert.strictEqual(pinWornSlotOf(oneHandWeapon, "Off Hand"), "Off Hand", "an explicit off-hand target is honored");
  assert.strictEqual(pinWornSlotOf(pinShield, "Off Hand"), "Off Hand", "a non-weapon still uses its own slot");
  assert.strictEqual(pinWornSlotOf(pinRing, "Off Hand"), "Ring", "a hand target never moves a non-weapon");
});

test("U5/003 (R6): only a ONE-HANDED weapon offers both hands", () => {
  assert.deepStrictEqual(pinHandsFor(oneHandWeapon), ["Main Hand", "Off Hand"], "one-handed: two actions");
  assert.deepStrictEqual(pinHandsFor(twoHandWeapon), ["Main Hand"], "two-handed: main hand only");
  assert.deepStrictEqual(pinHandsFor(pinShield), ["Off Hand"], "a shield keeps its single worn slot");
  assert.deepStrictEqual(pinHandsFor(pinRing), ["Ring"], "a non-weapon keeps its single worn slot");
  // An UNTYPED weapon host has unknown handedness — it could be crafted two-handed,
  // which cannot be dual-wielded — so it is not offered as an off-hand pin.
  assert.deepStrictEqual(pinHandsFor({ ...oneHandWeapon, type: null }), ["Main Hand"], "untyped host: main hand only");
});

test("U5/003 (R6): applyPin honors the hand target", () => {
  const sc = {};
  applyPin(sc, oneHandWeapon, () => 1, "Off Hand");
  assert.deepStrictEqual(sc, { "Off Hand": { type: "pin", variant_id: "Longsword" } },
    "the weapon lands in the OFF hand, not silently in the main hand");
  const sc2 = {};
  applyPin(sc2, oneHandWeapon, () => 1);
  assert.deepStrictEqual(sc2, { "Main Hand": { type: "pin", variant_id: "Longsword" } },
    "with no target, existing behavior is unchanged");
});

test("U5/003 (R7): reconcile DROPS an off-hand weapon pin made without the declaration", () => {
  const byId = (id) => ({ Longsword: oneHandWeapon, "Tower Shield": pinShield }[id] || null);
  const sc = { "Off Hand": { type: "pin", variant_id: "Longsword" } };
  const dropped = reconcilePinLegality(sc, byId, { mlCap: 34, style: "one-hand" }, () => 1);
  assert.deepStrictEqual(dropped, [{ slot: "Off Hand", id: "Longsword" }], "the illegal pin is reported");
  assert.deepStrictEqual(sc, {}, "and actually removed, so the solve is not constrained to an absent variant");
});

test("U5/003 (R7): the same pin SURVIVES once the feat is declared", () => {
  const byId = (id) => ({ Longsword: oneHandWeapon }[id] || null);
  const sc = { "Off Hand": { type: "pin", variant_id: "Longsword" } };
  const dropped = reconcilePinLegality(sc, byId, { mlCap: 34, style: "one-hand", twoWeaponFighting: true }, () => 1);
  assert.deepStrictEqual(dropped, [], "nothing dropped");
  assert.ok(sc["Off Hand"], "the pin is honored");
});

test("U5/003 (R8/KTD1): reconcile must NEVER sweep a pinned shield on a declared build", () => {
  // The escape hatch. If the exclusion had been expressed through variantConflict,
  // this pin would be dropped here and the feature would delete its own override.
  const byId = (id) => ({ "Tower Shield": pinShield }[id] || null);
  const sc = { "Off Hand": { type: "pin", variant_id: "Tower Shield" } };
  const dropped = reconcilePinLegality(sc, byId, { mlCap: 34, style: "one-hand", twoWeaponFighting: true }, () => 1);
  assert.deepStrictEqual(dropped, [], "the pinned shield is not swept");
  assert.ok(sc["Off Hand"], "the player's override stands");
});

test("U5/003 (R6/R11): the pin search offers a labelled hand action per weapon", () => {
  const src = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderPinResults("));
  const body = src.slice(0, src.indexOf("function renderPinList("));
  assert.ok(/data-pin-hand=/.test(body), "each action carries its hand target");
  assert.ok(/pinHandsFor\(/.test(body), "the action list comes from the shared handedness helper");
  assert.ok(/aria-label=/.test(body), "each action is labelled for screen readers");
});

test("U5/003 (R7/R8): the pin list flags both the illegal pin and the override", () => {
  const src = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderPinList("));
  const body = src.slice(0, src.indexOf("function stepPriorities("));
  assert.ok(/pinSlotConflict\(/.test(body), "the slot-aware reason is surfaced, not just variantConflict");
  assert.ok(/offHandItemsExcluded\(/.test(body),
    "the override flag reads U2's exported advisory predicate, not a view-layer copy");
});

// ---- plan 003 U3 — the declaration across combat-style states (R4) ----

test("U3/003 (R4): the control states its three style cases in the markup", () => {
  const tpl = stepTemplate("stepCharacter");
  const i = tpl.indexOf('id="wz-twf"');
  assert.ok(i !== -1, "the control exists");
  // "Inert" is settable-but-without-effect, NOT disabled: a player must be able to
  // declare from any style (AE3 declares, then switches), and disabling would also
  // read as "you can't have this feat".
  assert.ok(!/data-twf="1"[^>]*\bdisabled\b/.test(tpl), "the control is never disabled");
  // The IIFE that wraps the field computes twfActive from the taxonomy and branches
  // on it — that branch is the whole of R4's behavior.
  const block = tpl.slice(0, i);
  assert.ok(/twfActive\s*=\s*!!\(WT && WT\.twfWeaponAllowedForStyle\(state\.style\)\)/.test(block),
    "active-ness comes from the shipped taxonomy, not a new style list here (KTD2)");
  assert.ok(/state\.twoWeaponFighting && !twfActive/.test(block),
    "the reason renders exactly when the declaration is set but currently has no effect");
});

test("U3/003 (R4): a forbidding style renders a stated reason, an enabling one doesn't", () => {
  const tpl = stepTemplate("stepCharacter");
  // The reason names the style's constraint rather than just greying out.
  assert.ok(/wz-twf-inert/.test(tpl), "a reason element exists for the inert case");
  assert.ok(/no effect|doesn't apply|does not apply/i.test(tpl),
    "the reason says the declaration has no effect under this style");
});

test("U3/003 (R2/R4): only `one-hand` makes the declaration active", () => {
  // The single source is the shipped taxonomy — U3 adds no new style logic (KTD2).
  const WT = require("../web/weapon-taxonomy.js");
  const active = WT.STYLES.map((s) => s.id).filter((id) => WT.twfWeaponAllowedForStyle(id));
  assert.deepStrictEqual(active, ["one-hand"], "exactly one style permits a second weapon");
  for (const id of ["thf", "ranged", "crossbow", "sword-board", "unarmed"]) {
    assert.strictEqual(WT.twfWeaponAllowedForStyle(id), false, `${id} forbids a second weapon`);
  }
  assert.strictEqual(WT.twfWeaponAllowedForStyle(""), false, "no style chosen: not yet active");
});

test("U3/003 (R2): the toggle handler still only flips the flag — no style coupling", () => {
  const h = WIZARD_SRC.slice(WIZARD_SRC.indexOf("#wz-twf .wz-chip"));
  const body = h.slice(0, h.indexOf("});"));
  assert.ok(/state\.twoWeaponFighting = !state\.twoWeaponFighting/.test(body), "a plain toggle");
  assert.ok(!/state\.style/.test(body), "declaring never reads or writes the combat style");
});

// ---- plan 003 U4 — migrate saved characters that used the old opt-in (R9) ----

test("U4/003: a save that used the old opt-in migrates to declared", () => {
  // Those players HAD dual-wield on under the pre-U1 trigger (a non-empty
  // offHandWeapons list). Leaving them undeclared would silently return a shield on
  // their next solve — a regression they never asked for and can't see coming.
  assert.strictEqual(twfMigrationNeeded({ offHandWeapons: ["Short Swords"] }), true);
});

test("U4/003: a save with no off-hand weapon picks does NOT migrate", () => {
  assert.strictEqual(twfMigrationNeeded({ offHandWeapons: [] }), false, "empty list: dual-wield was off");
  assert.strictEqual(twfMigrationNeeded({}), false, "no field at all");
  assert.strictEqual(twfMigrationNeeded({ offHandWeapons: null }), false, "null is not a pick list");
  assert.strictEqual(twfMigrationNeeded(null), false, "a missing record is not a crash");
});

test("U4/003: the migration is idempotent — a post-U1 save is never re-migrated", () => {
  // pickInputs always writes a boolean, so ANY save made after U1 carries the field.
  // Its presence is exactly the "already migrated / made a choice" signal, which is
  // why persist.js coerces rather than passing undefined through.
  assert.strictEqual(twfMigrationNeeded({ twoWeaponFighting: false, offHandWeapons: ["Short Swords"] }), false,
    "an explicit false is the player's choice and is honored, not overwritten");
  assert.strictEqual(twfMigrationNeeded({ twoWeaponFighting: true, offHandWeapons: ["Short Swords"] }), false,
    "already declared: nothing to do");
});

test("U4/003 (R9): the load path applies the migration and flags it for disclosure", () => {
  const load = WIZARD_SRC.slice(WIZARD_SRC.indexOf("state.twfMigrated = twfMigrationNeeded(i)"));
  const near = load.slice(0, 700);
  assert.ok(/twfMigrationNeeded\(i\)/.test(near), "the load path consults the migration helper");
  assert.ok(/state\.twfMigrated/.test(near), "and records it so the notice can render");
});

test("U4/003: the migration notice is a distinct message, not the catalog-staleness one", () => {
  const tpl = stepTemplate("stepResults");
  assert.ok(/wz-twfmig/.test(tpl), "its own bar");
  assert.ok(/Two Weapon Fighting/.test(tpl), "naming what was turned on");
  assert.ok(/predates the current gear catalog/.test(tpl), "the catalog-staleness bar still exists separately");
});

// --- review #169: the load path applies the expanded-away priority migration ---
// Mirrors the U4/003 twfMigrated precedent above: loadCharacter lives inside a
// window-gated IIFE that Node cannot reach, so the wiring is asserted against the
// source text. Without this, the player-facing half of #169 -- the part that stops
// a saved `Parrying` priority from silently scoring zero -- had no coverage at all.

// The load path's migration block, sliced from the helper call to the close of
// the `if (_dnMig && _dnMig.migratePriorities)` arm that holds it. Bounded by the
// construct, never by a character count: #381 added the retired-label arm inside
// this block and pushed the last assertion past a fixed 1200-char slice, which
// reads as "the wizard stopped recording the disclosure" when the wizard does
// exactly what it did before. A construct bound grows with the block.
function migrationBlock() {
  const at = WIZARD_SRC.indexOf("migratePriorities(state.priorities");
  assert.ok(at > 0, "loadCharacter consults the migration helper");
  const end = WIZARD_SRC.indexOf("\n      }\n", at);
  assert.ok(end > at, "the migration block's closing brace resolves");
  return WIZARD_SRC.slice(at, end);
}

// The source text of addPriority, from its declaration to the next declaration
// at the same indent — same rule as migrationBlock above.
function addPriorityEnd(at) {
  const end = WIZARD_SRC.indexOf("\n    function ", at + 1);
  assert.ok(end > at, "the slice's end marker resolves");
  return end;
}

// One function body out of any web source, bounded by the construct: from the
// declaration to the next `function` at the same indent. Both markers are
// asserted, so a rename fails loudly instead of widening the slice to the rest
// of the file or collapsing it to nothing.
// The offset of `marker` AFTER `at`, asserted. A positional end marker is the
// one case a global marker-resolves sweep cannot cover: the marker may exist in
// the file yet not after this anchor, and indexOf's -1 would then widen the
// slice to the whole remaining file instead of collapsing it.
function endAfter(src, marker, at) {
  const end = src.indexOf(marker, at + 1);
  assert.ok(end > at,
    `the end marker ${JSON.stringify(marker)} must resolve after the anchor — `
    + "a -1 here silently widens the slice to the rest of the file");
  return end;
}

function fnBody(src, decl, indent) {
  const at = src.indexOf(decl);
  assert.ok(at >= 0, `the source declares ${decl}`);
  const end = src.indexOf(`\n${" ".repeat(indent)}function `, at + 1);
  assert.ok(end > at, `the slice's end marker after ${decl} resolves`);
  return src.slice(at, end);
}

test("#169: the load path migrates expanded-away priorities and flags the disclosure", () => {
  const near = migrationBlock();
  assert.ok(/state\.priorities = migrated\.priorities/.test(near), "it adopts the substitution");
  assert.ok(/state\.expandedAwayMigrated = /.test(near), "and records it so the notice can render");
});

test("#169: the migration drops bounds stranded on the old name, and discloses it", () => {
  const near = migrationBlock();
  assert.ok(/delete map\[sub\.from\]/.test(near), "a cap/floor keyed to the old name is removed");
  assert.ok(/droppedBounds/.test(near), "and passed to the disclosure rather than dropped silently");
});

test("#381: the load path sweeps RETIRED substitutions through the same cleanup", () => {
  // A retired label's stranded cap/floor/credit is the same orphan #169 closed for
  // expanded-away names: model.js still unions the old name into the target set and
  // the solver reports a floor it can never satisfy, with no UI row to delete it.
  const near = migrationBlock();
  assert.ok(/migrated\.retired/.test(near), "the retired arm is read");
  assert.ok(/migrated\.substitutions\.concat\(_retiredSubs\)/.test(near),
    "and it walks the SAME bound/credit sweep, not a parallel one that can drift");
  assert.ok(/\{ retired: _retiredSubs \}/.test(near),
    "and reaches the disclosure, which gives it its own sentence");
});

test("#169: bounds are restored BEFORE the migration runs, or it cannot clean them", () => {
  const caps = WIZARD_SRC.indexOf("state.targetCaps = (i.targetCaps");
  const mig = WIZARD_SRC.indexOf("migratePriorities(state.priorities");
  assert.ok(caps > 0 && mig > 0);
  assert.ok(caps < mig,
    "targetCaps/targetFloors must be restored before the migration, otherwise the " +
    "restore overwrites the cleanup and the orphaned bound comes back");
});

test("#169: the disclosure banner escapes its message", () => {
  const at = WIZARD_SRC.indexOf("function migrationBanner");
  assert.ok(at > 0, "the banner helper exists");
  const end = WIZARD_SRC.indexOf("\n    function ", at + 1);
  assert.ok(end > at, "the slice's end marker resolves");
  const fn = WIZARD_SRC.slice(at, end);
  assert.ok(/esc\(state\.expandedAwayMigrated\)/.test(fn),
    "the message carries user-typed stat names into innerHTML and must be escaped");
});


// ---- U2 (declared stat credits) — declaration input and query plumbing -------
{
  const M = require("../web/model.js");
  const K = (s, t) => creditKey(s, t);

  test("U2: creditKey pairs stat and bonus type — a stat alone cannot key R2", () => {
    assert.strictEqual(K("Combat Mastery", "Insight"), "Combat Mastery||Insight");
    assert.notStrictEqual(K("Combat Mastery", "Insight"), K("Combat Mastery", "Sacred"),
      "two bonus types on one stat must be distinct entries");
    assert.strictEqual(K(" Combat Mastery ", " Insight "), K("Combat Mastery", "Insight"));
  });

  test("U2: a declared credit reaches the query with its stat canonicalized", () => {
    // KTD4 — the solver matches a bucket's stat half by EXACT string with no
    // aliasing, so a non-canonical name does not error: it forms an orphan bucket
    // that silently contributes nothing.
    const vocab = { canonical: (v) => (v === "PRR" ? "Physical Resistance Rating" : v) };
    const out = cleanCreditMap({ "PRR||Insight": { stat: "PRR", bonus_type: "Insight", value: 7 } }, vocab);
    assert.deepStrictEqual(Object.keys(out), ["Physical Resistance Rating||Insight"]);
    assert.strictEqual(out["Physical Resistance Rating||Insight"].stat, "Physical Resistance Rating");
  });

  test("U2: empty, non-numeric, zero, and negative values are dropped", () => {
    for (const bad of ["", " ", "abc", 0, -1, null, undefined, NaN]) {
      const out = cleanCreditMap({ "CM||Insight": { stat: "CM", bonus_type: "Insight", value: bad } });
      assert.deepStrictEqual(out, {}, `value ${JSON.stringify(bad)} must not reach the query`);
    }
  });

  test("U2: the wizard cannot accept a credit the solver would drop", () => {
    // cleanCreditMap delegates to the SAME normalizeCredits the solver uses, so the
    // two cannot disagree about validity — the divergence class that shipped a
    // `stat||undefined` bucket and a string-valued coefficient in U1.
    for (const bad of ["insight", "Insightful", "", "Bool"]) {
      assert.deepStrictEqual(cleanCreditMap({ k: { stat: "CM", bonus_type: bad, value: 7 } }), {},
        `bonus type ${JSON.stringify(bad)} must be refused`);
    }
    assert.strictEqual(Object.keys(cleanCreditMap({ k: { stat: "CM", bonus_type: "Insight", value: "7" } })).length, 1,
      "a numeric string is coerced, not refused");
  });

  // #140 — this test's premise USED to be "no shipped item carries a Morale-typed
  // affix", which made Morale the live example of AE4's additive-only credit. That
  // premise went false by design on 2026-08-28, when `Greater Heroism` began writing
  // +4 Morale onto 16 carriers. Re-ratified rather than deleted, because BOTH halves
  // still need covering and the vocabulary rule under test never changed: the list is
  // CURATED, not derived from the dataset.
  //
  // The transition itself was predicted in
  // docs/plans/2026-08-08-004-feat-declared-stat-credits-plan.md — "if either is
  // added, the credits that target those buckets become displacing rather than
  // additive with no change to this feature" — and that is exactly what happened.
  test("U2: Morale is declarable, and is now the DISPLACING case", () => {
    assert.ok(M.CREDIT_BONUS_TYPES.includes("Morale"));
    const out = cleanCreditMap({ k: { stat: "Spell DC", bonus_type: "Morale", value: 1 } });
    assert.strictEqual(Object.keys(out).length, 1, "still declarable");
    const carried = realData.items.filter((i) => (i.affixes || []).some((a) => a.type === "Morale"));
    assert.strictEqual(carried.length, 17, "16 Greater Heroism carriers and the passive ML6 Heroism sapphire");
    assert.ok(carried.some(i => i.variant_id === "Sapphire of Heroism"));
  });

  test("U2/AE4: a bonus type NO gear carries is still declarable", () => {
    // AE4's additive-only case, which Morale used to carry. Held now by the credit
    // types the catalog still does not occupy; asserted dynamically so that the day
    // gear arrives for the last of them, this fails LOUDLY rather than silently
    // covering nothing — the shape a-dated-coverage-claim-cannot-notice-its-own-
    // staleness.md is about.
    const live = new Set(realData.items.flatMap((i) => (i.affixes || []).map((a) => a.type)));
    const unoccupied = M.CREDIT_BONUS_TYPES.filter((t) => !live.has(t));
    assert.ok(unoccupied.length,
      "every declarable bonus type now has gear, so AE4's additive-only case has no live example left");
    for (const t of unoccupied) {
      assert.strictEqual(Object.keys(cleanCreditMap({ k: { stat: "Spell DC", bonus_type: t, value: 1 } })).length, 1,
        `${t} carries no gear and must still be declarable`);
    }
  });

  test("U2: two bonus types on one stat both survive; the same type collapses", () => {
    const two = cleanCreditMap({
      a: { stat: "CM", bonus_type: "Insight", value: 7 },
      b: { stat: "CM", bonus_type: "Sacred", value: 4 },
    });
    assert.strictEqual(Object.keys(two).length, 2, "R2 — distinct bonus types are distinct credits");
    const dup = cleanCreditMap({
      a: { stat: "CM", bonus_type: "Insight", value: 4 },
      b: { stat: "CM", bonus_type: "Insight", value: 9 },
    });
    assert.strictEqual(Object.keys(dup).length, 1, "the same pair does not duplicate");
    assert.strictEqual(dup["CM||Insight"].value, 9, "and keeps the larger, matching max-of-type");
  });

  test("U2: Covers R3 — an undeclared build's query is unchanged from today", () => {
    const s = baseState();
    const q = buildQuery(s);
    assert.deepStrictEqual(q.declaredCredits, {}, "no credits declared => an empty map");
    const withEmpty = buildQuery({ ...s, declaredCredits: {} });
    assert.deepStrictEqual(withEmpty, q, "an empty map is indistinguishable from absent");
  });

  test("U2: buildQuery carries a declared credit through", () => {
    const q = buildQuery({ ...baseState(),
      declaredCredits: { "Constitution||Insight": { stat: "Constitution", bonus_type: "Insight", value: 6 } } });
    assert.deepStrictEqual(q.declaredCredits,
      { "Constitution||Insight": { stat: "Constitution", bonus_type: "Insight", value: 6 } });
  });

  // ---- DOM behaviour, asserted against the source (this suite has no jsdom) ----

  test("U2 (re-ratified by #744): an input or select can no longer start a drag, by construction", () => {
    // This test used to pin a tagName allowlist inside `li.ondragstart`: with the
    // whole <li> as the native drag source, dragging the bonus-type <select> or a
    // bound <input> started a row reorder, and the guard was the fix. #744 made
    // the GRIP the only drag source, so the defect is impossible rather than
    // guarded against — and the invariant this test protects is restated as the
    // construction that makes it so. Both halves are needed: no native source on
    // the row, and exactly one pointer source, which is the grip.
    assert.ok(!/li\.ondragstart/.test(WIZARD_SRC), "the native drag handler is gone");
    const row = srcBetween(WIZARD_SRC, "function rankedHTML()", "function reorderControlsHTML", "rankedHTML");
    assert.ok(!/draggable="true"/.test(row), "the row is no longer a native drag source");
    const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
    assert.ok(/querySelector\(":scope > \.wz-grip:not\(\.wz-grip-pinned\)"\)/.test(wire),
      "the grip is the drag source");
    // Not "one onpointerdown": the panel's inputs and buttons carry their own
    // `onpointerdown = (e) => e.stopPropagation()` guards. The invariant is that
    // exactly ONE handler creates a drag, and it is the grip's.
    assert.strictEqual((wire.match(/drag = \{ from:/g) || []).length, 1,
      "exactly one handler creates a drag — one source, so no allowlist");
    const down = srcBetween(wire, "grip.onpointerdown = (e) => {", "        };\n      });", "pointerdown");
    assert.ok(/drag = \{ from:/.test(down), "and it is the grip's pointerdown");
  });

  test("U2: deleting a priority row drops EVERY credit on that stat", () => {
    // AE5 via A1 — a keyed input that outlives its row is the orphaned-bound
    // defect already recorded in this repo, and a stat can carry several credits.
    // Re-ratified by #745: this used to slice a fixed 900 characters from the
    // branch's start, and the #745 link-pruning lines pushed the credit sweep
    // past that window. Anchored to the branch's last statement instead — the
    // invariant is about what the branch DOES, not how long it is.
    const branch = srcBetween(WIZARD_SRC, "dataset.del != null", "openPanelSweep(p);", "delete branch");
    assert.ok(/declaredCredits/.test(branch), "the delete branch sweeps credits");
    assert.ok(/for \(const \[k, c\] of Object\.entries\(state\.declaredCredits\)\)/.test(branch),
      "it iterates rather than deleting a single stat-keyed entry");
  });

  test("the picker cannot produce a duplicate (stat, type) pair, by construction", () => {
    // The old control ADDED a row at a time and had to hunt for an unused type to
    // avoid a duplicate. The picker renders one checkbox per type, so the pair is
    // unique by shape rather than by a guard that could be got wrong.
    const at = WIZARD_SRC.indexOf("function bonusTypesHTML");
    assert.ok(at > 0, "the picker renderer exists");
    const fn = WIZARD_SRC.slice(at, endAfter(WIZARD_SRC, "\n    }", at));
    assert.ok(/_creditBonusTypes\.map/.test(fn), "one row per curated type, from the shared list");
    assert.ok(!/data-cadd/.test(WIZARD_SRC), "the add-a-row affordance is gone");
  });

  test("the picker renders every curated bonus type, and escapes what reaches innerHTML", () => {
    const at = WIZARD_SRC.indexOf("function bonusTypesHTML");
    const fn = WIZARD_SRC.slice(at, endAfter(WIZARD_SRC, "\n    }", at));
    assert.ok(/_creditBonusTypes\.map/.test(fn), "rows come from the shared list, not a literal");
    assert.ok(/_creditBonusTypes\.length/.test(fn), "and the bulk control counts that same list");
    assert.ok(/esc\(/.test(fn), "stat and type names reach innerHTML and must be escaped");
  });

  test("the picker's controls are labelled for screen readers", () => {
    const at = WIZARD_SRC.indexOf("function bonusTypesHTML");
    const fn = WIZARD_SRC.slice(at, endAfter(WIZARD_SRC, "\n    }", at));
    for (const needle of ["data-btype", "wz-btype-val", "data-btall", "data-btnone"]) {
      assert.ok(fn.includes(needle), `${needle} is rendered`);
    }
    const labels = fn.match(/aria-label=/g) || [];
    assert.ok(labels.length >= 2,
      `the checkbox and its number box both need a label; found ${labels.length}`);
    // The number is the non-obvious half — blank means "skip entirely", a value
    // means "only above this" — so it carries an explanation, not just a label.
    assert.ok(/title="Leave blank to skip/.test(fn),
      "the number box says what blank means; without it the control is a puzzle");
  });

  test("the two answers are kept exclusive: a type cannot be skipped AND carry a number", () => {
    // The solver deletes an excluded bucket, so a credit floor on the same bucket
    // would be unsatisfiable. Enforced in the handler and refused again on the way
    // to the query.
    const at = WIZARD_SRC.indexOf('input[data-btype]');
    assert.ok(at > 0, "the checkbox handler exists");
    const h = WIZARD_SRC.slice(at, at + 900);
    assert.ok(/delete credits\[key\]/.test(h), "unticking clears the number too");
    const clean = srcBetween(WIZARD_SRC, "function cleanExclusionMap", "\n}", "cleanExclusionMap");
    assert.ok(/hasOwnProperty\.call\(credits, key\)/.test(clean),
      "and a hand-edited backup carrying both is refused on the way out");
  });
}

test("U2: the wizard's own call sites pass the real vocabulary", () => {
  // Regression: buildQuery originally read `state.canonical`, which nothing ever
  // sets — so the KTD4 canonicalization silently never ran in the app while the
  // unit test passed its own function and looked green. It now takes the whole
  // vocabulary, because the presence set gates credits too.
  assert.ok(!/state\.canonical/.test(WIZARD_SRC),
    "state.canonical does not exist; reading it is dead code");
  const calls = (WIZARD_SRC.match(/(?<!function )buildQuery\(state[^)]*\)/g) || []);
  assert.ok(calls.length >= 3, `expected the in-app call sites; found ${calls.length}`);
  for (const c of calls) {
    assert.ok(/\bvocab\b/.test(c),
      `every in-app buildQuery call must pass the vocabulary, got: ${c}`);
  }
});

test("U2: a presence (on/off) stat cannot carry a magnitude credit", () => {
  // Reproduced before the gate: targets ["Constitution","Blurry"], floor Blurry>=1,
  // one Goggles slot offering the Blurry item or a Constitution item. Declaring
  // Insight 3 on Blurry moved the solve from {Constitution:0, Blurry:1} with the
  // Blurry item equipped, to {Constitution:10, Blurry:3} WITHOUT it — the
  // meaningless magnitude satisfied the floor and the feature was dropped, while
  // the result still claimed Blurry at 3.
  const vocab = { canonical: (v) => v, presence: new Set(["Blurry"]) };
  const out = cleanCreditMap({
    "Blurry||Insight": { stat: "Blurry", bonus_type: "Insight", value: 3 },
    "Constitution||Insight": { stat: "Constitution", bonus_type: "Insight", value: 6 },
  }, vocab);
  assert.deepStrictEqual(Object.keys(out), ["Constitution||Insight"],
    "a presence stat's credit must never reach the query");
});

test("U2: the credit control is not offered on a presence row", () => {
  // plan 005 moved the gate: credits now render only inside the Advanced panel,
  // and R6 gives a presence row no panel at all. So the guarantee is one step
  // removed from the markup — assert both halves.
  assert.deepStrictEqual(advancedRowModel("Blurry", {
    declaredCredits: { [creditKey("Blurry", "Insight")]: { stat: "Blurry", bonus_type: "Insight", value: 3 } },
  }, presenceVocab).credits, [], "a presence row is offered no credit, panel or not");
  // #450 — anchored, and proven non-empty before the negative runs.
  const rowsAt = WIZARD_SRC.indexOf("function rankedHTML");
  assert.ok(rowsAt >= 0, "rankedHTML is in the source");
  const rows = WIZARD_SRC.slice(rowsAt, WIZARD_SRC.indexOf("function advancedHTML", rowsAt));
  assert.ok(/state\.priorities\.map/.test(rows), "and the slice really spans its body");
  assert.ok(!/bonusTypesHTML/.test(rows), "the row body never renders the picker directly");
  const panel = srcBetween(WIZARD_SRC, "function advancedHTML", "function bonusTypesHTML", "advancedHTML");
  assert.ok(/bonusTypesHTML\(stat/.test(panel), "the picker renders inside the panel, nowhere else");
});

test("U2: loading a character resets declared credits", () => {
  // state is long-lived. Without a reset, a credit declared on the previous
  // character stays live: the first render uses the stored query and looks right,
  // then Re-solve reads live state and solves the loaded character with a bonus
  // nobody declared for it.
  const at = WIZARD_SRC.indexOf("state.targetFloors = (i.targetFloors");
  assert.ok(at > 0, "the restore block exists");
  const block = WIZARD_SRC.slice(at, at + 900);
  assert.ok(/state\.declaredCredits\s*=/.test(block),
    "declaredCredits must be reset alongside its sibling maps in loadCharacter");
});

test("a ticked type always means at least 'skip', even with an unusable number", () => {
  // The old control had a row that could exist with no usable value, so it was
  // marked `is-incomplete` and counted for nothing. The picker has no such state
  // by design: the box is the answer, and the number only SOFTENS it. A half-typed
  // "0" must therefore fall back to the skip rather than leaving the box ticked
  // and contributing neither answer.
  const at = WIZARD_SRC.indexOf("input.wz-btype-val");
  assert.ok(at > 0, "the number handler exists");
  const h = WIZARD_SRC.slice(at, at + 1600);
  assert.ok(/creditIsUsable\(value\)/.test(h),
    "the shared predicate decides, so the badge and the status line cannot disagree with it");
  assert.ok(/skips\[key\] = \{ stat, bonus_type: type \}/.test(h),
    "an unusable number falls back to the skip");
});

// ---- U5 — declared credits persist with the character (R11) -----------------

test("credits are restored BEFORE the priority migration runs", () => {
  // Same ordering constraint as the bounds (#169): the migration cleans stat-keyed
  // state, so a restore that ran after it would overwrite the cleanup and bring
  // the orphan back. Forward guard — the restore landed in U2, not U5, so this
  // asserts the ordering stays correct rather than covering the U5 diff.
  const cred = WIZARD_SRC.indexOf("state.declaredCredits = (i.declaredCredits");
  const mig = WIZARD_SRC.indexOf("migratePriorities(state.priorities");
  assert.ok(cred > 0, "the credit restore exists in loadCharacter");
  assert.ok(mig > 0);
  assert.ok(cred < mig,
    "declaredCredits must be restored before the migration, or the restore undoes the sweep");
});

test("U5: a dropped credit is disclosed as a credit, not as a min/max", () => {
  // The sweep is only half the job. Reusing the bounds channel told a player who
  // had a credit but no cap/floor that "the min/max you had set was removed" — a
  // limit they never set — and never mentioned the bonus that actually vanished.
  const { migrationMessage } = require("../web/dataset.js");
  const subs = [{ from: "Speed", to: ["Striding", "Movement Speed"] }];

  const creditOnly = migrationMessage(subs, [], ["Speed"]);
  assert.ok(/already have/.test(creditOnly), "the credit is named as a credit");
  assert.ok(!/min\/max/.test(creditOnly),
    `a dropped credit must not be reported as a dropped bound: ${creditOnly}`);

  const boundOnly = migrationMessage(subs, ["Speed"], []);
  assert.ok(/min\/max/.test(boundOnly) && !/already have/.test(boundOnly),
    "and a dropped bound is still reported as a bound");

  const both = migrationMessage(subs, ["Speed"], ["Speed"]);
  assert.ok(/min\/max/.test(both) && /already have/.test(both), "both are disclosed when both drop");

  // The stat-keyed bounds loop cannot reach a `stat||bonusType` key, so the sweep
  // must match on the entry's own stat.
  const at = WIZARD_SRC.indexOf("for (const sub of migrated.substitutions");
  assert.ok(at > 0, "the sweep loop is found");
  const loop = WIZARD_SRC.slice(at, at + 1000);
  assert.ok(/c\.stat === sub\.from/.test(loop) && /droppedCredits\.push/.test(loop),
    "the sweep matches on the credit's stat and reports through its own channel");
});

test("U5: the credit map is in the persistence allowlist the wizard state feeds", () => {
  const { INPUT_KEYS } = require("../web/persist.js");
  assert.ok(INPUT_KEYS.includes("declaredCredits"));
  // The state initializer must define the field, or a never-declared character
  // saves `undefined` and the loader cannot tell it from a pre-feature save.
  assert.ok(/declaredCredits: \{\},/.test(WIZARD_SRC),
    "state initializes declaredCredits so the saved shape is always a map");
});

// ---- plan 005 U1 — the pure Advanced-row model -------------------------------
// These exist because rankedHTML/renderRankedList live inside the DOM closure and
// this suite has no jsdom: without the extraction, R5's badge and R6's presence
// rule could only ever be eyeballed in a browser.

test("U1: an on/off row keeps min/max but is offered no credit", () => {
  // R6 as planned removed the whole control from on/off rows. That was wrong: the
  // Bool bucket is part of the stat's solver expression, so `min 1 Ghostly` is a
  // working hard constraint. Only credits are refused there.
  const m = advancedRowModel("Blurry", {
    targetFloors: { Blurry: 1 },
    declaredCredits: { [creditKey("Blurry", "Insight")]: { stat: "Blurry", bonus_type: "Insight", value: 3 } },
  }, presenceVocab);
  assert.strictEqual(m.floor, 1, "the floor is live — min 1 is a hard 'must have this'");
  assert.deepStrictEqual(m.credits, [], "but no credit is offered");
  assert.strictEqual(m.canCredit, false, "and the affordance itself is suppressed");
  assert.strictEqual(advancedRowModel("Constitution", {}, presenceVocab).canCredit, true);
  // The button must be gated too, not just the rows: rendering it while the model
  // refuses the result gave a control that wrote invisible state on every click.
  const panel = srcBetween(WIZARD_SRC, "function advancedHTML", "function bonusTypesHTML", "advancedHTML");
  assert.ok(/adv\.canCredit \? /.test(panel), "the credit block renders only when the stat can carry one");
  // and the row still reads as on/off in the markup
  const rows = srcBetween(WIZARD_SRC, "function rankedHTML", "function advancedHTML", "rankedHTML");
  assert.ok(/isPresenceOnly\(p, vocab\) \? ` <span class="rank-tag"/.test(rows),
    "the on/off badge keys on the presence test, not on a field that is always true");
  assert.ok(!/hasAdvanced/.test(rows), "no dead always-true branch left in the row markup");
});

test("U1: badgeCount counts a floor, a cap, and each usable credit", () => {
  const stat = "Constitution";
  assert.strictEqual(advancedRowModel(stat, {}, presenceVocab).badgeCount, 0);
  assert.strictEqual(advancedRowModel(stat, { targetFloors: { [stat]: 20 } }, presenceVocab).badgeCount, 1);
  assert.strictEqual(
    advancedRowModel(stat, { targetFloors: { [stat]: 20 }, targetCaps: { [stat]: 40 } }, presenceVocab).badgeCount, 2);
  const withCredits = advancedRowModel(stat, {
    targetFloors: { [stat]: 20 }, targetCaps: { [stat]: 40 },
    declaredCredits: {
      [creditKey(stat, "Insight")]: { stat, bonus_type: "Insight", value: 7 },
      [creditKey(stat, "Quality")]: { stat, bonus_type: "Quality", value: 3 },
    },
  }, presenceVocab);
  assert.strictEqual(withCredits.badgeCount, 4);
});

test("U1: an unusable credit never inflates the badge", () => {
  // The badge is a claim that N settings are applied. A blank, zero, or
  // over-range credit is dropped by normalizeCredits on the way to the query, so
  // counting it would advertise a setting the solve refuses.
  const stat = "Combat Mastery";
  for (const bad of ["", 0, -3, 1.5, 99999]) {
    const m = advancedRowModel(stat, {
      declaredCredits: { [creditKey(stat, "Insight")]: { stat, bonus_type: "Insight", value: bad } },
    }, presenceVocab);
    assert.strictEqual(m.badgeCount, 0, `value ${JSON.stringify(bad)} must not count`);
    assert.strictEqual(m.credits.length, 1, "the row is still rendered, just not counted");
    assert.strictEqual(m.credits[0].usable, false);
  }
  const good = advancedRowModel(stat, {
    declaredCredits: { [creditKey(stat, "Insight")]: { stat, bonus_type: "Insight", value: 7 } },
  }, presenceVocab);
  assert.strictEqual(good.badgeCount, 1);
  assert.strictEqual(good.credits[0].usable, true);
});

test("U1: absent bound/credit maps do not throw", () => {
  const m = advancedRowModel("Dodge", {}, presenceVocab);
  assert.strictEqual(m.floor, null);
  assert.strictEqual(m.cap, null);
  assert.deepStrictEqual(m.credits, []);
  assert.doesNotThrow(() => advancedRowModel("Dodge", null, null));
  assert.doesNotThrow(() => advancedRowModel("Dodge", { targetCaps: "nope" }, null));
});

test("U1: a stat named __proto__ does not read Object.prototype as a bound", () => {
  // `{}["__proto__"]` is Object.prototype, which is neither null nor "", so a
  // plain truthiness read would report a floor nobody set.
  const m = advancedRowModel("__proto__", { targetFloors: {}, targetCaps: {} }, null);
  assert.strictEqual(m.floor, null);
  assert.strictEqual(m.cap, null);
  assert.strictEqual(m.badgeCount, 0);
});

test("U1: the wizard markup and the row model share one usable-credit predicate", () => {
  // Two copies of this rule would drift, and the drift is invisible: the badge
  // would count a credit the row is simultaneously dimming as incomplete.
  assert.ok(/function creditIsUsable\(/.test(WIZARD_SRC));
  assert.ok(!/const usable = \(v\) =>/.test(WIZARD_SRC),
    "the picker's local `usable` arrow is gone — it calls the shared predicate");
});

// ---- F2 — a bound on a presence stat cannot survive R6 ------------------------


test("F2: cleanBoundMap without a vocab keeps its prior behavior exactly", () => {
  assert.deepStrictEqual(cleanBoundMap({ Blurry: 3, Constitution: 20 }), { Blurry: 3, Constitution: 20 });
  assert.deepStrictEqual(cleanBoundMap({ a: "", b: null, c: -1, d: "x", e: 0 }), { e: 0 });
});


test("F2: every rankable stat keeps its Advanced control against the REAL vocab", () => {
  // The bug this catches: `vocab.presence` means "appears as Bool on at least one
  // item", not "has no magnitude". Four stats are in both sets — Deception, Smoke
  // Screen, Protection from Evil, Underwater Action — and gating on `presence`
  // alone hid their min/max AND silently dropped any floor already set on them.
  // The hand-built presenceVocab above could never surface this; only the real one can.
  const rv = buildPickerVocabulary(realData);
  // The magnitude set must come from the CURATED rankable list. A raw
  // `_rankableType` scan calls an untyped affix row rankable, and most on/off
  // weapon effects carry one alongside their Bool line — that pulled 57 extra
  // stats (Holy, Vampirism, Wounding, the Bane lines) out of the credit gate and
  // reopened the defect it exists to block. Intended overlap is exactly the
  // dual-nature four.
  // Re-ratified 2026-08-18 (#374/U6): `Magical Efficiency` became the fifth
  // dual-nature stat, and upstream is why. Its 100 magnitude carriers were
  // key-less (untyped) in the previous dump, which kept it out of the curated
  // rankable list; the refresh types them `Enhancement`, so it now carries a
  // real magnitude AND the 8 `Bool` lines it already had. Gating it on
  // `presence` alone would hide the min/max of a stat that has one — the exact
  // defect this test exists to block, now on a fifth name.
  // Re-ratified 2026-08-30 (#619): `Magical Efficiency` LEAVES the set, and the
  // reason is the mirror of why it joined. #374 admitted it as the fifth because
  // upstream typed its 100 magnitude carriers while it still carried 8 `Bool`
  // lines — dual nature by accident, not by design. Those 8 engrave
  // {{Power Store}}, whose magnitude lives in the template body rather than a
  // parameter, so a structural read emitted presence for an affix that has no
  // on/off form at all. Corrected to `Enhancement | 10` from the wiki, it is
  // magnitude-only and its presence membership is gone.
  //
  // So the set is back to the original four, and that is the check: a genuinely
  // dual-nature stat (Deception and the other three really do have both forms)
  // stays, while one that was only ever dual because of an unread template does
  // not. A fifth name reappearing here means another template lost its number.
  const leaked = [...rv.presence].filter((x) => rv.magnitude.has(x));
  assert.deepStrictEqual(leaked.sort(),
    ["Deception", "Protection from Evil", "Smoke Screen", "Underwater Action"],
    `only the dual-nature stats may escape the presence gate; got ${leaked.length}`);
  for (const stat of realData.metadata.rankable_affixes) {
    assert.strictEqual(isPresenceOnly(stat, rv), false, `${stat} has a magnitude bucket`);
  }
  for (const weapon of ["Holy", "Vampirism", "Wounding", "Paralyzing"]) {
    if (!rv.presence.has(weapon)) continue;
    assert.strictEqual(isPresenceOnly(weapon, rv), true,
      `${weapon} is an on/off effect and must stay behind the credit gate`);
  }
});

test("F2: a floor on a dual-nature stat survives to the query", () => {
  const rv = buildPickerVocabulary(realData);
  const dual = realData.metadata.rankable_affixes.find((s) => rv.presence.has(s));
  const state = Object.assign(baseState(), { priorities: [dual], targetFloors: { [dual]: 5 } });
  assert.deepStrictEqual(buildQuery(state, rv).targetFloors, { [dual]: 5 },
    `${dual} carries a real magnitude, so its floor must reach the solver`);
});

test("F2: cleanBoundMap does not canonicalize keys", () => {
  // buildModel derives solver targets from bound-map keys, so rewriting a stale
  // non-canonical key would both resurrect a dead bound and mint a target the
  // player never ranked. Credits canonicalize; bounds must not.
  const aliasVocab = { canonical: (v) => (v === "PRR" ? "Physical Sheltering" : v), presence: new Set(), magnitude: new Set() };
  assert.deepStrictEqual(cleanBoundMap({ PRR: 50 }, aliasVocab), { PRR: 50 });
});




test("KTD1: the markup READS the open set — the seam, not just the Set", () => {
  // The mutation that reverts KTD1 entirely is deleting the read from the
  // template: every panel then renders closed, so the panel snaps shut on the
  // very click it exists to survive. The Set-API tests below cannot see that.
  // #744 step 2 — the panel is a button plus a hidden div rather than a
  // <details>, so the read returns BOTH halves of the open state instead of one
  // ` open`. The seam is unchanged and so is what this pins: only the opened stat
  // reads open, and the markup must actually render what the function returns.
  // The two halves are asserted TOGETHER because a row that renders an expanded
  // control over a hidden panel is the new way to break this silently.
  openPanelClear();
  assert.deepStrictEqual(panelOpenAttr("Constitution"),
    { open: false, toggle: ' aria-expanded="false"', panel: " hidden" }, "closed by default");
  openPanelToggle("Constitution", true);
  assert.deepStrictEqual(panelOpenAttr("Constitution"),
    { open: true, toggle: ' aria-expanded="true"', panel: "" });
  assert.strictEqual(panelOpenAttr("Dodge").open, false, "only the opened stat");
  openPanelClear();
  assert.strictEqual(panelOpenAttr("Constitution").open, false);
  const panel = srcBetween(WIZARD_SRC, "function advancedHTML", "function bonusTypesHTML", "advancedHTML");
  assert.ok(/panelOpenAttr\(stat\)/.test(panel), "the markup consults the read seam");
  assert.ok(/\$\{st\.toggle\}/.test(panel) && /\$\{st\.panel\}/.test(panel),
    "and renders BOTH halves — an expanded control over a hidden panel is incoherent");
});

test("KTD1: opening a panel WRITES to the set", () => {
  // The other half of the seam: without the toggle binding nothing is ever
  // recorded, so every rebuild renders every panel closed.
  const wire = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList"));
  // Pins the PROPERTY — the toggle calls openPanelToggle with this panel's own
  // stat and open state — not the expression syntax around it. The previous form
  // required the handler to be a one-line arrow whose entire body was that call,
  // so #743 adding a second statement to the same handler turned it red while the
  // seam it protects was untouched. That is
  // docs/solutions/conventions/a-source-guard-must-pin-the-property-not-the-syntax-beside-it.md
  // exactly: match the call, and let the handler grow around it.
  //
  // #744 step 2 — <details> reported its own state through `ontoggle`; a button
  // does not, so the click handler flips the panel and computes `open` itself.
  // Still the property, not the syntax: match the call and let the handler grow.
  assert.ok(/\.wz-adv-toggle"\)\.forEach/.test(wire), "each panel binds its toggle control");
  assert.ok(/onclick\s*=/.test(wire), "which binds a click handler");
  assert.ok(/openPanelToggle\(t\.dataset\.adv,\s*open\)/.test(wire),
    "each panel's toggle records its own stat and open state");
  // The button must also STATE the transition it just made. <details> did this
  // for free; nothing else in the suite would notice an aria-expanded left stale,
  // and a screen-reader user would be told the panel is shut while it is open.
  assert.ok(/panel\.hidden = !open/.test(wire), "the click flips the panel");
  assert.ok(/setAttribute\("aria-expanded", String\(open\)\)/.test(wire),
    "and states it on the control");
});

test("R5: refreshBadge writes the shared summary, not just anything", () => {
  // Asserting the call sites is not enough — a refreshBadge whose body does
  // nothing leaves the badge one render stale, which is the original bug.
  const wire = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList"));
  const body = srcFrom(wire, "const refreshBadge", 400, "refreshBadge");
  assert.ok(/innerHTML\s*=\s*advSummaryHTML\(advancedRowModel\(/.test(body),
    "the patched summary comes from the same model the full render uses");
});

test("F2: a declared credit on a dual-nature stat survives to the query", () => {
  // The credit gate was loosened from bare `presence` to `isPresenceOnly` for
  // the same reason the bound gate was. Without this, reverting that one line
  // silently drops the player's credit on those four stats.
  const rv = buildPickerVocabulary(realData);
  const dual = realData.metadata.rankable_affixes.find((s) => rv.presence.has(s));
  const state = Object.assign(baseState(), {
    priorities: [dual],
    declaredCredits: { [creditKey(dual, "Insight")]: { stat: dual, bonus_type: "Insight", value: 4 } },
  });
  const out = buildQuery(state, rv).declaredCredits;
  assert.strictEqual(Object.keys(out).length, 1, `${dual} carries a magnitude, so its credit is valid`);
  // and an on/off-only stat's credit is still refused
  const onOff = [...rv.presence].find((s) => !rv.magnitude.has(s));
  const s2 = Object.assign(baseState(), {
    priorities: [onOff],
    declaredCredits: { [creditKey(onOff, "Insight")]: { stat: onOff, bonus_type: "Insight", value: 4 } },
  });
  assert.deepStrictEqual(buildQuery(s2, rv).declaredCredits, {});
});

test("KTD6 (re-ratified by #744): the panel and its toggle cannot start a drag, and the pinned grip cannot either", () => {
  // KTD6 pinned a `closest(".wz-adv-panel, .wz-adv-toggle")` refusal inside the
  // native drag handler: a click on the count badge (SPAN) or the panel prose (P)
  // started a row reorder, because the whole <li> was the drag source. With the
  // grip as the only source, a panel click is structurally not a drag — there is
  // no handler on the panel to refuse. What still needs pinning is the ONE
  // exclusion that survives the rewrite: the pinned Utility row's grip (#348),
  // which was never draggable and must not become so now that grips are sources.
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  assert.ok(/:not\(\.wz-grip-pinned\)/.test(wire), "the pinned Utility grip is excluded from drag sources");
  assert.ok(/if \(!grip\) return;/.test(wire), "and a row without a source grip binds nothing");
  // The panel and toggle keep their OWN pointer guard for the drag, which is
  // that no drag listener is bound anywhere near them: the only pointerdown in
  // the renderer is on the grip (asserted in the U2 test above), and the grip is
  // a sibling of the panel, never an ancestor of it.
  const row = srcBetween(WIZARD_SRC, "function rankedHTML()", "function reorderControlsHTML", "rankedHTML");
  assert.ok(row.indexOf('class="wz-grip"') < row.indexOf("advancedHTML(p, i, adv)"),
    "the grip precedes the panel as a sibling in the row");
});

test("D1: a bulk control restores focus after the rebuild", () => {
  // ol.innerHTML = rankedHTML() destroys the focused element, so without this a
  // player who presses "Skip all" gets the change they asked for and a caret
  // nowhere — focus falls to <body> and they tab from the top of the list.
  const wire = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList"));
  const all = srcBetween(wire, "b.dataset.btall != null", "b.dataset.btnone != null", "skip-all branch");
  assert.ok(/after = \(\) => focusSummary\(stat\)/.test(all), "skip-all returns focus to the row");
  const none = srcBetween(wire, "b.dataset.btnone != null", "rerender();", "clear branch");
  assert.ok(/after = \(\) => focusSummary\(stat\)/.test(none), "and so does clear");
  assert.ok(/rerender\(\);\s*\n\s*if \(after\) after\(\);/.test(wire), "and it runs AFTER the rebuild");
});

test("bundles: a hidden sub-row is actually hidden", () => {
  // Pre-existing: `.wz-bundle-row { display: flex }` is a class rule, so it beats
  // the UA stylesheet's `[hidden] { display: none }`. The tactics/schools/spell-power
  // rows shipped with `hidden` set and rendered anyway, so the reveal wired in
  // BUNDLE_REVEALS never hid anything. Found while verifying the Attributes row.
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  assert.ok(/\.wz-bundle-row\[hidden\]\s*\{[^}]*display:\s*none/.test(css),
    "an explicit [hidden] rule overrides the class display");
  // U1 moved the rows into data-driven containers, so the group markers are no
  // longer literals in the step template — they are produced by the renderer.
  // The invariant is unchanged and is now asserted against the RENDER, which is
  // stronger: it covers every group rather than only the one sub-row that used
  // to be spelled out here.
  const html = BUNDLE_CONTAINERS
    .map((g) => bundleContainerHTML(g.group, g.label, BUNDLE_GROUPS[g.group])).join("");
  assert.ok(html.includes('data-group="attributes"'), "the Attributes container renders");
  assert.ok(!/hidden/.test(html), "no container is rendered hidden");
});

test("R1/R2 (#744 step 2): the row is a grid, and the panel has its own row", () => {
  // Was: `.wz-adv { order: 1; flex-basis: 100% }`, which kept the panel on a line
  // of its own and kept it from pushing ↑ ↓ ✕ onto a THIRD line. Both
  // declarations are gone with the flex row, so the invariant they protected —
  // a magnitude row is ONE line closed, and the controls never get displaced —
  // is re-pinned here against the grid that replaced them. Without this the line
  // count would become unguarded, which is the mutation that silently undoes the
  // whole point of step 2.
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const row = srcBetween(css, ".wz-ranked > li {", ".wz-ranked > li >", ".wz-ranked li rule");
  assert.ok(/display:\s*grid/.test(row), "the row is a grid, not a wrapping flex line");
  assert.ok(/grid-template-columns:\s*auto auto 1fr auto auto/.test(row),
    "five columns: grip, rank, name, Advanced, controls");

  // Everything on the control line is pinned to row 1 EXPLICITLY. Auto-placement
  // would flow the panel into the first free cell instead of its own row, which
  // is exactly the two-line row this change exists to remove.
  for (const cls of ["wz-grip", "wz-rk", "wz-nm", "wz-adv-toggle", "wz-ctl"]) {
    const rule = srcBetween(css, `.wz-ranked > li > .${cls} {`, "}", `${cls} placement`);
    assert.ok(/grid-row:\s*1/.test(rule), `.${cls} is pinned to the control line`);
  }
  const panel = srcBetween(css, ".wz-ranked > li > .wz-adv-panel {", "}", "panel placement");
  assert.ok(/grid-column:\s*1 \/ -1/.test(panel), "the panel spans every column");
  assert.ok(/grid-row:\s*2/.test(panel), "on its own row beneath the controls");

  // The toggle is column 4 and the controls column 5 — the panel summary is
  // INLINE on the control line, which is the line this step reclaims.
  const tog = srcBetween(css, ".wz-ranked > li > .wz-adv-toggle {", "}", "toggle placement");
  const ctl = srcBetween(css, ".wz-ranked > li > .wz-ctl {", "}", "ctl placement");
  assert.ok(/grid-column:\s*4/.test(tog) && /grid-column:\s*5/.test(ctl),
    "Advanced sits inline, before the reorder controls");

  // The CHILD combinator is load-bearing, and a browser check is what caught it.
  // `.wz-ranked li` is a descendant selector that also matches `.wz-util-item` —
  // the Utility panel's own nested list — and it OUTRANKS that class's own
  // `display: flex`. It was harmless while both said flex; turning the priority
  // row into a five-column grid silently turned those nested rows into one too,
  // stranding their ✕ at the far right against an empty `1fr` track.
  assert.ok(!/^\.wz-ranked li\b/m.test(css),
    "the row grid is scoped to direct children, never to every nested <li>");
});

test("#744 step 2: the Advanced toggle is EXCLUDED from the generic button handler", () => {
  // The trap this change introduced, and the panel would still open without the
  // fix, so nothing else in the suite would catch it.
  //
  // renderRankedList binds `onclick` to every button in the list, and that
  // binding runs AFTER the toggle wiring. The Advanced control became a <button>
  // in step 2, so an unqualified selector would (1) REPLACE the toggle's own
  // handler — the dispatch chain matches none of its data attributes, so the
  // control goes inert — and (2) call markDirty() for merely opening a panel to
  // READ a disclosure, which mutates nothing.
  const wire = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList"));
  assert.ok(/querySelectorAll\("button:not\(\.wz-adv-toggle\)"\)/.test(wire),
    "the generic ranked-list handler skips the Advanced toggle");
  // And the order that makes it necessary is itself the hazard: assert the toggle
  // is bound FIRST, so a future reorder does not quietly restore the overwrite.
  assert.ok(wire.indexOf('.wz-adv-toggle").forEach') < wire.indexOf('querySelectorAll("button:not'),
    "the toggle is wired before the generic handler that would otherwise clobber it");
});

test("#744 step 2: the list is no longer capped at one 34rem column", () => {
  // The other half of the density blocker, and independent of the row layout.
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const rule = srcBetween(css, ".wz-ranked {", "}", ".wz-ranked rule");
  assert.ok(!/34rem/.test(rule), "the flat 34rem cap is gone");
  assert.ok(/max-width:\s*min\(100%,\s*60rem\)/.test(rule),
    "still bounded — an unbounded row strands the name at the far left of a wide monitor");
});

// ---- U2/KTD1 — the open-panel set --------------------------------------------

test("KTD1: the open set survives a list rebuild", () => {
  // renderRankedList does `ol.innerHTML = rankedHTML()` and four handlers call
  // rerender(); a <details open> would snap shut the moment the player clicks
  // "+ already have" inside the panel they just opened. The set is what carries
  // the state across that rebuild, so it must live outside the rebuilt markup.
  openPanelClear();
  openPanelToggle("Constitution", true);
  assert.ok(openPanels.has("Constitution"));
  assert.ok(!/openPanels\.clear\(\)/.test(
    WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList"),
      WIZARD_SRC.indexOf("function renderRanked("))),
    "renderRankedList must not clear the open set while rebuilding");
  openPanelClear();
});

test("KTD1: toggle, sweep, and clear behave as the row lifecycle needs", () => {
  openPanelClear();
  openPanelToggle("Dodge", true);
  openPanelToggle("Constitution", true);
  assert.strictEqual(openPanels.size, 2);
  openPanelToggle("Dodge", false);
  assert.ok(!openPanels.has("Dodge"));
  openPanelSweep("Constitution");
  assert.strictEqual(openPanels.size, 0);
  openPanelToggle("Dodge", true);
  openPanelClear();
  assert.strictEqual(openPanels.size, 0);
});

test("KTD1: the open set is keyed by stat, so reordering does not move a panel", () => {
  // Keyed by index, moving Constitution from row 3 to row 1 would leave the panel
  // open on whatever stat landed in row 3.
  openPanelClear();
  const priorities = ["Dodge", "Fortification", "Constitution"];
  openPanelToggle("Constitution", true);
  const moved = priorities.slice();
  moved.splice(0, 0, moved.splice(2, 1)[0]);
  assert.deepStrictEqual(moved, ["Constitution", "Dodge", "Fortification"]);
  assert.ok(openPanels.has("Constitution"), "the panel followed the stat, not the index");
  assert.strictEqual(openPanels.size, 1);
  openPanelClear();
});

test("KTD1: deleting a priority sweeps its open panel alongside its bounds", () => {
  const del = WIZARD_SRC.slice(WIZARD_SRC.indexOf("b.dataset.del != null"),
    WIZARD_SRC.indexOf("b.dataset.btall != null"));
  assert.ok(/openPanelSweep\(/.test(del),
    "the delete branch sweeps the open set, like it already does for bounds and credits");
});

test("KTD1: loading a character clears every open panel", () => {
  assert.ok(/openPanelClear\(\)/.test(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function loadCharacter"))),
    "loadCharacter clears the open set — a carried-over row belongs to the old build");
});

test("KTD1: the open set is ephemeral — never persisted, never queried", () => {
  assert.ok(!/openPanels/.test(fs.readFileSync(path.join(__dirname, "..", "web", "persist.js"), "utf-8")));
  openPanelClear();
  openPanelToggle("Constitution", true);
  const q = buildQuery(Object.assign(baseState(), { priorities: ["Constitution"] }), presenceVocab);
  assert.ok(!JSON.stringify(Object.keys(q)).includes("open"), "the open set never reaches the solver query");
  openPanelClear();
});

test("R5: the collapsed badge stays current when a bound is typed", () => {
  // Caught in the browser, not here: the bound and credit inputs skip rerender so
  // they don't destroy the field under the caret, which also skipped the badge —
  // it sat one render behind, so typing a floor and collapsing the row showed
  // nothing. The in-place refresh must read the same model the render does.
  assert.strictEqual(advancedBadgeText(0), "");
  assert.strictEqual(advancedBadgeText(1), "· 1 setting");
  assert.strictEqual(advancedBadgeText(2), "· 2 settings");
  const wire = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList"));
  assert.ok(/const refreshBadge = /.test(wire), "an in-place badge refresh exists");
  // Anchor on text unique to each handler body — "input.wz-bound" and
  // "input.wz-credit-val" also appear in the focus helpers above them.
  for (const [what, anchor] of [["the bound inputs", "const isMax = inp.dataset.max"],
    ["the picker's number field", "const key = inp.dataset.bval"]]) {
    const at = wire.indexOf(anchor);
    assert.ok(at > 0, `${what} handler found`);
    assert.ok(/refreshBadge\(/.test(wire.slice(at, at + 700)), `${what} refreshes the badge`);
  }
  // One definition of the summary contents, or the patched and rendered forms drift.
  assert.strictEqual(WIZARD_SRC.split("advancedBadgeText(").length - 1, 2,
    "advancedBadgeText is defined once and called once, from advSummaryHTML");
});

// ---- U3 — the panel's prose, relocated not duplicated -------------------------

test("U3: the stranded bottom explainer is gone from the step", () => {
  // stepPriorities lives inside the DOM closure and Node cannot call it, so slice
  // its source the way the rest of this suite does.
  const step = stepTemplate("stepPriorities");
  assert.ok(!/wz-bounds-help/.test(step), "the standalone explainer block is removed");
  assert.ok(!/wz-bounds-help/.test(WIZARD_SRC), "and nothing else still renders it");
});

test("U3: the explainer is DEFINED once, even though it renders per row", () => {
  // R3 is about relocation, not deduplication in the DOM: the panel is closed by
  // default and a player opens one row at a time, so the text belongs next to the
  // inputs. What must not happen is two copies of the prose drifting apart — so
  // the criterion is one definition in source, interpolated everywhere it appears.
  const occurrences = WIZARD_SRC.split("Min is a hard floor.").length - 1;
  assert.strictEqual(occurrences, 1, "the min explainer has exactly one definition");
  assert.strictEqual(WIZARD_SRC.split("Max is a cap.").length - 1, 1);
  assert.ok(/ADVANCED_PANEL_HELP\.min/.test(WIZARD_SRC), "the panel interpolates it rather than restating it");
});

test("U3: the panel leads with the no-min-no-max default (R4)", () => {
  const panel = srcBetween(WIZARD_SRC, "function advancedHTML", "function bonusTypesHTML", "advancedHTML");
  const leadAt = panel.indexOf("ADVANCED_PANEL_HELP.lead");
  assert.ok(leadAt > 0, "the default line is in the panel");
  assert.ok(leadAt < panel.indexOf("wz-bounds"), "and it comes before the inputs it describes");
  assert.ok(/Nothing set is the default/.test(ADVANCED_HELP_SRC()), "it states the default plainly");
});

test("the skip control names its sources on screen, not only in a tooltip (R7)", () => {
  // Relabelled from "Already have some of this?" to "Bonus types to skip", but the
  // reason a player would use it is unchanged and still has to be visible: the
  // sources are effects the tool cannot see. Singular now, because the sentence
  // reads as a list of examples rather than a plural inventory.
  const help = ADVANCED_HELP_SRC();
  assert.ok(/Bonus types to skip/.test(help), "the control is named for what it does");
  for (const source of ["trance", "enhancement", "epic destiny", "past life", "filigree", "ship buff"]) {
    assert.ok(help.includes(source), `the visible context names ${source}`);
  }
  // And the non-obvious half — what a BLANK number means — is explained where the
  // box is, since nothing else on screen could tell you.
  const tip = WIZARD_SRC.match(/title="Leave blank to skip[^"]*"/);
  assert.ok(tip, "the number box explains what leaving it blank does");
  assert.ok(/beats/.test(tip[0]), "and what filling it in does");
});

// ---- U4 — bundle reorder, Attributes, Warlock ---------------------------------

test("U4: Basic and Ranged are REORDERED — no affix silently dropped", () => {
  // A reorder edits a literal array by hand, which is exactly how an affix goes
  // missing. Assert the lead order AND that membership is untouched.
  assert.deepStrictEqual(PRESET_BUNDLES.Basic.slice(0, 6),
    ["Constitution", "Healing Amplification", "Physical Sheltering", "Magical Sheltering", "Dodge", "Fortification"]);
  assert.deepStrictEqual([...PRESET_BUNDLES.Basic].sort(), [
    "Blindness Immunity", "Blurry", "Constitution", "Dodge", "False Life", "Fortification",
    "Freedom of Movement", "Ghostly", "Healing Amplification", "Magical Sheltering",
    "Physical Sheltering", "Resistance"].sort());
  assert.deepStrictEqual(PRESET_BUNDLES.Ranged.slice(0, 4),
    ["Ranged Power", "Doubleshot", "Deadly", "Armor-Piercing"]);
  assert.deepStrictEqual([...PRESET_BUNDLES.Ranged].sort(),
    ["Accuracy", "Armor-Piercing", "Deadly", "Doubleshot", "Ranged Alacrity", "Ranged Power"].sort());
});

test("U4: Warlock resolves to both warlock-mechanic affixes, neither dropped", () => {
  // resolveBundle silently drops anything the dataset does not carry, so a typo or
  // a not-rankable stat shrinks the bundle with no error. Eldritch Blast Dice only
  // resolves at all because the augment-only stats reached CORE_STATS.
  const rv = buildPickerVocabulary(realData);
  assert.deepStrictEqual(resolveBundle("Warlock", rv), ["Power in Pact", "Eldritch Blast Dice"]);
});

test("U4: each ability score is its own single-affix bundle", () => {
  const rv = buildPickerVocabulary(realData);
  const six = ["Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"];
  assert.deepStrictEqual(BUNDLE_GROUPS.attributes, six, "the row lists all six");
  assert.strictEqual(PRESET_BUNDLES.Attributes, undefined, "the batch bundle is gone");
  for (const a of six) assert.deepStrictEqual(resolveBundle(a, rv), [a], a + " adds only itself");
});

test("U4: adding a bundle never duplicates a stat already ranked", () => {
  const rv = buildPickerVocabulary(realData);
  assert.deepStrictEqual(addBundle("Warlock", ["Eldritch Blast Dice"], rv),
    ["Eldritch Blast Dice", "Power in Pact"], "existing entry keeps its position");
  assert.deepStrictEqual(addBundle("Constitution", ["Constitution"], rv), ["Constitution"]);
});

test("U4: Warlock sits on the packages row; ability scores are above Tactics", () => {
  assert.ok(BUNDLE_GROUPS.packages.includes("Warlock"));
  // U1 made render order explicit in BUNDLE_CONTAINERS rather than implicit in
  // the order the rows were written out. Assert the ordering decision where it
  // now lives; the guarantee to the player is identical.
  const order = BUNDLE_CONTAINERS.map((g) => g.group);
  assert.strictEqual(order[0], "packages", "the primer leads");
  assert.ok(order.indexOf("attributes") < order.indexOf("tactics"),
    "ability scores render before Tactics");
});

function ADVANCED_HELP_SRC() {
  return srcBetween(WIZARD_SRC, "const ADVANCED_PANEL_HELP", "// U2/KTD1", "ADVANCED_PANEL_HELP");
}

// ---------------------------------------------------------------------------
// #235 — a stat with a magnitude but NO bonus type anywhere gets no declared
// credit. The control asks for a bonus type and this stat has none: `Untyped`
// keys a bucket the gear cannot join (they would sum into a double-count), and
// any other type names a bucket nothing supplies.

test("#235: an untyped-only stat is refused a declared credit", () => {
  const vocab = { presence: new Set(), magnitude: new Set(["Enhanced Ki", "Constitution"]),
                  untypedOnly: new Set(["Enhanced Ki"]) };
  assert.strictEqual(isUntypedOnly("Enhanced Ki", vocab), true);
  assert.strictEqual(canDeclareCredit("Enhanced Ki", vocab), false);
  assert.strictEqual(canDeclareCredit("Constitution", vocab), true, "a typed stat is unaffected");
});

test("#235: an untyped-only stat still accepts a floor and a cap", () => {
  // Only the credit is refused. A bound is a working constraint on any bucket.
  const vocab = { presence: new Set(), magnitude: new Set(["Enhanced Ki"]),
                  untypedOnly: new Set(["Enhanced Ki"]) };
  const state = { priorities: ["Enhanced Ki"], targetFloors: { "Enhanced Ki": 3 },
                  targetCaps: { "Enhanced Ki": 9 }, declaredCredits: {} };
  const row = advancedRowModel("Enhanced Ki", state, vocab);
  assert.strictEqual(row.canCredit, false, "no credit control");
  assert.strictEqual(row.floor, 3, "floor survives");
  assert.strictEqual(row.cap, 9, "cap survives");
});

test("#235: an existing credit on an untyped-only stat is dropped, not honored", () => {
  const vocab = { presence: new Set(), magnitude: new Set(["Enhanced Ki"]),
                  untypedOnly: new Set(["Enhanced Ki"]) };
  const state = { priorities: ["Enhanced Ki"], targetFloors: {}, targetCaps: {},
                  declaredCredits: { "Enhanced Ki||Untyped": { stat: "Enhanced Ki", bonus_type: "Untyped", value: 3 } } };
  assert.deepStrictEqual(advancedRowModel("Enhanced Ki", state, vocab).credits, [],
    "a credit saved before this gate must not reach the solver");
});

test("#235: the real vocabulary marks Enhanced Ki untyped-only and nothing else", () => {
  const rv = buildPickerVocabulary(realData);
  assert.ok(rv.untypedOnly.has("Enhanced Ki"));
  assert.strictEqual(rv.untypedOnly.size, 1);
  assert.strictEqual(canDeclareCredit("Enhanced Ki", rv), false);
  assert.strictEqual(canDeclareCredit("Constitution", rv), true);
});


// --- U11 (R15): selecting an aliased enchantment name substitutes its stats ----
// The picker now offers the enchantment names the item surfaces display ("Sacred
// Spell Focus Mastery"). Selecting one must insert the stats it becomes, as
// consecutive priorities in the expansion's declared order — never a single
// combined objective term, which is the weighted-sum mode the Non-goals list
// declines and which would silently trade the player's top stat away.
{
  const U11_VOCAB = buildPickerVocabulary(realData);
  const U11_SCHOOLS = ["Abjuration Focus", "Conjuration Focus", "Enchantment Focus",
    "Evocation Focus", "Illusion Focus", "Necromancy Focus", "Transmutation Focus"];

  test("U11: selecting a provenance label inserts its stats in declared order", () => {
    const out = resolvePriorityAdd("Sacred Spell Focus Mastery", U11_VOCAB, ["Constitution"]);
    assert.ok(out.ok, "the label is accepted, not refused");
    assert.deepStrictEqual(out.priorities, ["Constitution", ...U11_SCHOOLS]);
    assert.deepStrictEqual(out.substitutions,
      [{ from: "Sacred Spell Focus Mastery", to: U11_SCHOOLS }]);
  });

  test("U11: seven components occupy seven ranks — never one combined term", () => {
    const out = resolvePriorityAdd("Sacred Spell Focus Mastery", U11_VOCAB, ["Constitution"]);
    assert.strictEqual(out.priorities.length, 8,
      "ranking the alias second puts nothing else above rank 8 — the disclosed cost");
    assert.strictEqual(out.priorities[0], "Constitution", "the top priority is untouched");
    for (const p of out.priorities) {
      assert.ok(U11_VOCAB.known.has(p), `"${p}" is a real stat, not a fused objective term`);
    }
    assert.strictEqual(new Set(out.priorities).size, out.priorities.length, "no duplicates");
  });

  test("U11: a priority already ranked below is displaced, not dropped", () => {
    const out = resolvePriorityAdd("Parrying", U11_VOCAB, ["Constitution", "Dodge"]);
    assert.ok(out.ok);
    assert.deepStrictEqual(out.priorities, ["Constitution", "Dodge",
      "Armor Class", "Fortitude Save", "Reflex Save", "Will Save"]);
    for (const kept of ["Constitution", "Dodge"]) {
      assert.ok(out.priorities.includes(kept), `${kept} survived the substitution`);
    }
  });

  test("U11: adding an alias whose components are already ranked does not duplicate", () => {
    const out = resolvePriorityAdd("Parrying", U11_VOCAB, ["Armor Class"]);
    assert.deepStrictEqual(out.priorities,
      ["Armor Class", "Fortitude Save", "Reflex Save", "Will Save"]);
    assert.strictEqual(out.substitutions.length, 1, "and still discloses the substitution");
  });

  test("U11: the alias itself never lands as a priority", () => {
    for (const alias of ["Sacred Spell Focus Mastery", "Parrying", "Speed"]) {
      const out = resolvePriorityAdd(alias, U11_VOCAB, []);
      assert.ok(!out.priorities.includes(alias),
        `${alias} is an enchantment name — it must not become a target no item carries`);
    }
  });

  test("U11: an expanded-away name NO surface displays is still refused and redirected", () => {
    const out = resolvePriorityAdd("Well Rounded", U11_VOCAB, ["Constitution"]);
    assert.ok(!out.ok, "removal-and-redirect survives for a name nothing displays");
    assert.ok(/rank those instead/.test(out.message || ""), out.message);
    assert.deepStrictEqual(out.priorities, ["Constitution"], "priorities are untouched");
  });

  test("U11: an ordinary stat and an unknown name behave exactly as before", () => {
    const good = resolvePriorityAdd("Dodge", U11_VOCAB, ["Constitution"]);
    assert.ok(good.ok);
    assert.deepStrictEqual(good.priorities, ["Constitution", "Dodge"]);
    assert.deepStrictEqual(good.substitutions, [], "no disclosure when nothing was substituted");

    const bad = resolvePriorityAdd("Notastat McNotastat", U11_VOCAB, ["Constitution"]);
    assert.ok(!bad.ok);
    assert.ok(/isn't a known affix/.test(bad.message || ""), bad.message);

    const dupe = resolvePriorityAdd("Constitution", U11_VOCAB, ["Constitution"]);
    assert.ok(!dupe.ok, "a duplicate is still a no-op");
    assert.strictEqual(dupe.message, undefined, "and says nothing, as today");
  });

  test("U11: a blank or whitespace-only entry is a no-op", () => {
    for (const junk of ["", "   ", null, undefined]) {
      assert.ok(!resolvePriorityAdd(junk, U11_VOCAB, ["Constitution"]).ok, JSON.stringify(junk));
    }
  });

  // The DOM half lives inside the window-gated IIFE Node cannot reach, so the
  // wiring is asserted against the source text — the established precedent here
  // (see the #169 load-path tests above).
  test("U11: addPriority routes the add through the shared resolver", () => {
    const at = WIZARD_SRC.indexOf("function addPriority(");
    assert.ok(at > 0, "addPriority exists");
    const fn = WIZARD_SRC.slice(at, addPriorityEnd(at));
    assert.ok(/resolvePriorityAdd\(/.test(fn), "it delegates to the shared resolver");
    assert.ok(/state\.priorities = res\.priorities/.test(fn), "and adopts the substituted list");
  });

  test("U11: a bound attached to the alias is DROPPED and reported, not remapped", () => {
    const at = WIZARD_SRC.indexOf("function addPriority(");
    assert.ok(at > 0, "addPriority exists");
    const fn = WIZARD_SRC.slice(at, addPriorityEnd(at));
    assert.ok(/targetCaps, state\.targetFloors/.test(fn), "both bound maps are swept");
    assert.ok(/delete map\[sub\.from\]/.test(fn), "the bound keyed to the alias is removed");
    assert.ok(/droppedBounds/.test(fn), "and disclosed rather than dropped silently");
    assert.ok(!/targetFloors\[sub\.to/.test(fn) && !/targetCaps\[sub\.to/.test(fn),
      "and never copied onto a component — 'min 4 Parrying' is not 'min 4 Armor Class'");
  });

  test("U11: a declared credit keyed to the alias is cleared and reported", () => {
    const at = WIZARD_SRC.indexOf("function addPriority(");
    assert.ok(at > 0, "addPriority exists");
    const fn = WIZARD_SRC.slice(at, addPriorityEnd(at));
    assert.ok(/declaredCredits/.test(fn), "credits are swept too");
    assert.ok(/c\.stat === sub\.from/.test(fn),
      "credits key on stat PLUS bonus type, so they need their own matcher");
    assert.ok(/droppedCredits/.test(fn), "and are disclosed separately");
  });

  test("U11: the substitution is disclosed inline at the picker", () => {
    const at = WIZARD_SRC.indexOf("function addPriority(");
    assert.ok(at > 0, "addPriority exists");
    const fn = WIZARD_SRC.slice(at, addPriorityEnd(at));
    assert.ok(/migrationMessage\(/.test(fn), "it reuses the shared disclosure builder");
    assert.ok(/lead: "picker"/.test(fn), "with the picker wording, not the saved-character one");
    assert.ok(/status\.textContent/.test(fn), "written to the inline picker status line");
  });

  test("U11: the Adjust panel's picker has a status line to disclose into", () => {
    // addPriority is wired to BOTH pickers. The Adjust panel had no status element,
    // so a substitution made there would have been silent — the exact failure R15
    // exists to prevent.
    assert.ok(/id="wz-radd-status"/.test(WIZARD_SRC), "the Adjust panel has its own status line");
    const at = WIZARD_SRC.indexOf("function pickerStatusEl(");
    assert.ok(at > 0, "and a resolver that finds whichever picker is on screen");
    const pEnd = WIZARD_SRC.indexOf("\n    function ", at + 1);
    assert.ok(pEnd > at, "the slice's end marker resolves");
    const fn = WIZARD_SRC.slice(at, pEnd);
    assert.ok(/wz-status/.test(fn) && /wz-radd-status/.test(fn), fn);
  });
}



// ---- #744 step 3 — autoscroll while dragging a priority row ------------------

/** #744 step 3 — strip comments before a POSITIONAL source assertion.
 *
 *  Written because it caught me: the drop-handler test compared the index of
 *  `dragAutoScroll.stop()` against the index of `rerender()`, and passed the
 *  wrong verdict because the comment ABOVE the call explains the trap and names
 *  `rerender()` in its prose. The assertion was reading my own commentary as
 *  code. Any test that asserts "X comes before Y" in source has to see code only,
 *  or well-commented code is exactly what defeats it. */
function codeOnly(src) {
  return String(src).replace(/\/\*[\s\S]*?\*\//g, "").replace(/^[ \t]*\/\/.*$/gm, "");
}

test("#744 step 3: the scroll curve is signed, clamped, and zero in the middle", () => {
  // Re-measured before building: twelve priorities at 1200x900 still run 372px
  // off the bottom on main at 09142026.2, even after step 2 halved the row
  // height, because the bundles grid puts the list start at y=486.
  const v = dragScrollVelocity;
  assert.strictEqual(v(450, 900), 0, "the middle of the viewport does not scroll");
  assert.ok(v(10, 900) < 0, "near the top scrolls UP");
  assert.ok(v(890, 900) > 0, "near the bottom scrolls DOWN");
  assert.strictEqual(v(0, 900), -DRAG_SCROLL_MAX, "clamped at the top edge");
  assert.strictEqual(v(900, 900), DRAG_SCROLL_MAX, "clamped at the bottom edge");
  // Just outside the band is exactly zero — an off-by-one here means the page
  // creeps while the pointer sits in the middle of the list.
  assert.strictEqual(v(DRAG_SCROLL_EDGE, 900), 0, "the top band is exclusive at its inner edge");
  assert.strictEqual(v(900 - DRAG_SCROLL_EDGE, 900), 0, "and so is the bottom band");
  // Ramps with depth rather than being flat: a constant speed overshoots a short
  // correction and crawls on a long haul.
  assert.ok(Math.abs(v(5, 900)) > Math.abs(v(80, 900)), "deeper into the band is faster");
});

test("#744 step 3: the curve refuses degenerate input instead of scrolling wildly", () => {
  const v = dragScrollVelocity;
  for (const bad of [[NaN, 900], [10, NaN], [10, 0], [10, -5], [undefined, undefined]]) {
    assert.strictEqual(v(bad[0], bad[1]), 0, `must be inert for ${JSON.stringify(bad)}`);
  }
  // Infinity is the case the `Number.isFinite` guard UNIQUELY covers, and this
  // assertion exists because corrupting that guard proved nothing without it: for
  // NaN, 0 and negative viewports the `edge <= 0` check and NaN comparison
  // semantics already return 0, so the isFinite line was load-bearing for exactly
  // one input and the test was guarding none of it. Without the guard this
  // returns -17: `Math.floor(Infinity / 2)` is Infinity, `Math.min` picks the
  // 96px band, and the top band then swallows the whole viewport.
  assert.strictEqual(v(10, Infinity), 0, "a non-finite viewport is inert, not a full-speed scroll");
  // A viewport too short for two full bands would otherwise put every position
  // inside BOTH, so the midpoint must still read zero rather than fighting itself.
  const tiny = 100;
  assert.strictEqual(v(tiny / 2, tiny), 0, "the midpoint of a short viewport is still neutral");
  assert.ok(v(1, tiny) < 0 && v(tiny - 1, tiny) > 0, "and its edges still scroll the right way");
});

test("#744 step 3 (re-ratified): autoscroll arms only once the drag is armed, and every exit stops it", () => {
  // Was: armed after the native dragstart's guard, stopped in BOTH dragend and
  // drop because a successful drop's rerender() destroyed the <li> whose dragend
  // was the other stop. The pointer drag has ONE exit, `endDrag`, reached from
  // pointerup, pointercancel, lostpointercapture and Escape — so the invariant
  // becomes: start() lives behind the movement threshold, and endDrag() stops
  // the scroller before it can commit or rerender.
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  const mv = srcBetween(wire, "const onMove = (e) => {", "const onScroll", "onMove");
  assert.ok(mv.indexOf("drag.armed = true") < mv.indexOf("dragAutoScroll.start()"),
    "start() comes after the threshold arms the drag — a tap on the grip never arms the scroller");
  const end = srcBetween(wire, "const endDrag = (commit) => {", "const onMove", "endDrag");
  assert.ok(/dragAutoScroll\.stop\(\)/.test(end), "the one exit stops it");
  // #745 moved the commit onto the group primitive; the ordering it protects is unchanged.
  assert.ok(end.indexOf("dragAutoScroll.stop()") < end.indexOf("movePriorityGroup("),
    "before the commit");
  assert.ok(end.indexOf("dragAutoScroll.stop()") < end.indexOf("rerender()"),
    "and before the rerender that destroys the dragged row");
  // Every way a drag ends routes through that one exit.
  for (const m of [/const onUp = .*endDrag\(true\)/, /const onCancel = .*endDrag\(false\)/,
                   /onlostpointercapture = \(\) => endDrag\(false\)/, /"Escape".*endDrag\(false\)/]) {
    assert.ok(m.test(wire), `an exit routes through endDrag: ${m}`);
  }
});

test("#744 step 3 (re-ratified): the controller has no document listener, and the drag removes every one it adds", () => {
  // Was: one document `dragover` listener ever, added by start() and removed by
  // stop(), never preventDefaulting. The native drag is gone and so is that
  // listener: the controller is now fed by `update(clientY)` from pointermove.
  // The drag itself adds document listeners for its own life, and the invariant
  // that replaces the old one is that endDrag removes EVERY listener the
  // pointerdown added — an orphaned document pointerup handler would commit a
  // stale drag against a list that has since been rebuilt.
  const ctl = codeOnly(srcBetween(WIZARD_SRC, "const dragAutoScroll = (function ()", "function renderRankedList", "controller"));
  assert.ok(WIZARD_SRC.indexOf("const dragAutoScroll") < WIZARD_SRC.indexOf("function renderRankedList"),
    "the controller is created once, outside the per-render function");
  assert.ok(!/addEventListener/.test(ctl), "the controller listens to nothing — it is fed by update()");
  assert.ok(/update\(clientY\)/.test(ctl), "and update(clientY) is that feed");
  assert.ok(/cancelAnimationFrame\(raf\)/.test(ctl), "stop() cancels the pending frame");
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  // The end marker is the handler's own close, not the first `};` — the drag
  // object literal closes with one too, two lines in, and slicing there would
  // stop before the listeners this test exists to check.
  const down = srcBetween(wire, "grip.onpointerdown = (e) => {", "        };\n      });", "pointerdown");
  const end = srcBetween(wire, "const endDrag = (commit) => {", "const onMove", "endDrag");
  for (const ev of ["pointermove", "pointerup", "pointercancel", "keydown"]) {
    assert.ok(new RegExp(`document\\.addEventListener\\("${ev}"`).test(down), `pointerdown adds ${ev} on the document`);
    assert.ok(new RegExp(`document\\.removeEventListener\\("${ev}"`).test(end), `and endDrag removes ${ev}`);
  }
  assert.ok(/window\.removeEventListener\("scroll"/.test(end), "and the wheel-follow scroll listener");
  // On the DOCUMENT, not the grip, on purpose: setPointerCapture throws for a
  // pointer that is not active (every synthetic PointerEvent, and a real pointer
  // released between pointerdown and the call). Document listeners see the
  // events with or without capture; grip listeners only with it.
  assert.ok(/try \{ grip\.setPointerCapture\(e\.pointerId\); \} catch/.test(down),
    "setPointerCapture is wrapped — it must never throw into the priorities step");
  assert.ok(!/grip\.onpointermove|grip\.onpointerup/.test(wire),
    "move and up are never bound on the grip, where an uncaptured drag would lose them");
});

test("#744 step 3 (re-ratified): a velocity plus a frame loop, fed by pointermove", () => {
  // `pointermove`, like `dragover` before it, fires while the pointer MOVES.
  // Holding still inside the band stops the events, so scrolling from the
  // handler stalls exactly when it is most wanted. Only the loop keeps going.
  const ctl = codeOnly(srcBetween(WIZARD_SRC, "const dragAutoScroll = (function ()", "function renderRankedList", "controller"));
  assert.ok(/requestAnimationFrame\(tick\)/.test(ctl), "a frame loop does the scrolling");
  const upd = srcBetween(ctl, "update(clientY) {", "},", "update");
  assert.ok(!/scrollBy/.test(upd), "update() sets a velocity, it does not scroll");
  assert.ok(/vel = dragScrollVelocity\(clientY, window\.innerHeight\)/.test(upd),
    "from the shared curve");
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  assert.ok(/dragAutoScroll\.update\(e\.clientY\)/.test(wire), "and pointermove is what feeds it");
});

// ---- #744 — the pointer drag itself --------------------------------------------

test("#744: dropIndexFor converts a drop target to the index movePriority takes", () => {
  // movePriority takes the FINAL index of the moved row (post-removal), which is
  // what the buttons pass. A drop is a pre-removal target index plus an edge.
  // The four enumerated cases first, then the property that actually matters:
  // after the move, the carried row sits immediately on the chosen side of the
  // row that was under the pointer — for every from/to/edge in a real list.
  assert.strictEqual(dropIndexFor(0, 2, true), 2,  "A(0) after C(2): [B,C,A,D]");
  assert.strictEqual(dropIndexFor(0, 3, false), 2, "A(0) before D(3): [B,C,A,D]");
  assert.strictEqual(dropIndexFor(3, 1, false), 1, "D(3) before B(1): [A,D,B,C]");
  assert.strictEqual(dropIndexFor(3, 0, true), 1,  "D(3) after A(0): [A,D,B,C]");
  const list = ["A", "B", "C", "D", "E", "F"];
  for (let from = 0; from < list.length; from++) {
    for (let to = 0; to < list.length; to++) {
      if (to === from) continue;
      for (const after of [false, true]) {
        const out = require("../web/wizard.js").movePriority(list, from, dropIndexFor(from, to, after));
        const carried = list[from], target = list[to];
        const ci = out.indexOf(carried), ti = out.indexOf(target);
        assert.strictEqual(ci, after ? ti + 1 : ti - 1,
          `${carried}(${from}) ${after ? "after" : "before"} ${target}(${to}) -> ${out.join("")}`);
      }
    }
  }
});

test("#744: a drop against a rebuilt list is dropped, never committed", () => {
  // If the list was rebuilt beneath the drag, the source index no longer means
  // what it did. Cancelling reads as a missed drop; committing moves the WRONG
  // row. The check is that the source <li> is still in this list.
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  const end = srcBetween(wire, "const endDrag = (commit) => {", "const onMove", "endDrag");
  assert.ok(/commit && d\.armed && d\.target && ol\.contains\(d\.li\) && d\.target\.to !== d\.from/.test(end),
    "commit requires: armed, a target, the source row still in THIS list, and a real move");
  // #745 — the buttons and the drop both go through the GROUP primitive now, with
  // the drop's head-frame answer converted to the grabbed row's frame first.
  assert.ok(/movePriorityGroup\(state\.priorities, state\.priorityLinks, d\.from, head \+ \(d\.from - srcSpan\.start\)\)/.test(end),
    "and goes through the same primitive as the buttons");
});

test("#744: the wheel half — the indicator follows a scroll with a stationary pointer", () => {
  // The whole reason the native drag had to go. A wheel scroll changes what is
  // under the pointer without a pointermove, so the drop target must be
  // recomputed from the LAST pointer position on scroll.
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  assert.ok(/window\.addEventListener\("scroll", onScroll, \{ passive: true \}\)/.test(wire),
    "a passive scroll listener is added when the drag arms");
  assert.ok(/const onScroll = \(\) => \{ if \(drag && drag\.armed\) \{ drag\.target = targetAt\(drag\.lastX, drag\.lastY\)/.test(wire),
    "and it recomputes the target from the last known pointer position");
  assert.ok(/drag\.lastX = e\.clientX; drag\.lastY = e\.clientY;/.test(wire),
    "which pointermove keeps current");
});

test("#744: the markup and CSS make the grip the drag affordance and nothing else", () => {
  const row = srcBetween(WIZARD_SRC, "function rankedHTML()", "function reorderControlsHTML", "rankedHTML");
  assert.ok(/class="wz-grip" title="drag to reorder" aria-hidden="true"/.test(row),
    "the grip is a pointer affordance hidden from AT — the buttons are the keyboard path");
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const grip = srcBetween(css, "\n.wz-grip {", "}", ".wz-grip");
  // The load-bearing line for touch: on the grip only, a finger on the grip drags
  // and a finger anywhere else on the row still scrolls the page. On the row it
  // would kill page scrolling over the list.
  assert.ok(/touch-action:\s*none/.test(grip), "touch-action: none on the grip");
  assert.ok(!/\.wz-ranked > li \{[^}]*touch-action/.test(css), "and NOT on the row");
  const dragging = srcBetween(css, ".wz-ranked > li.dragging {", "}", ".dragging");
  // What lets elementFromPoint see the row BENEATH the carried one.
  assert.ok(/pointer-events:\s*none/.test(dragging), "the carried row is transparent to hit-testing");
  assert.ok(/\.wz-ranked > li\.wz-drop-before/.test(css) && /\.wz-ranked > li\.wz-drop-after/.test(css),
    "both drop indicators exist — a pointer drag draws no ghost, so this is the only destination cue");
});


// ---- #745 — priority groups as linked rows ------------------------------------
//
// A group is a maximal run of rows each linked to the row above it. The tests
// below pin the one constraint the feature is built around: a group is a
// REORDERING CONVENIENCE over an order that stays strictly ranked. Nothing here
// may let members tie, and every move keeps the flat list a flat list.

const GMP = require("../web/wizard.js").movePriority;
const GSENT = require("../web/model.js").UTILITY_SENTINEL;

test("#745: groupsOf — a link joins a row to the one above; index 0 and the sentinel never join", () => {
  const L = ["A", "B", "C", "D", "E", GSENT];
  assert.deepStrictEqual(groupsOf(L, []), [0, 1, 2, 3, 4].map((i) => ({ start: i, end: i })), "no links: every row its own run");
  assert.deepStrictEqual(groupsOf(L, ["C", "D"]), [{ start: 0, end: 0 }, { start: 1, end: 3 }, { start: 4, end: 4 }], "C and D linked: B,C,D is one run");
  assert.deepStrictEqual(groupsOf(L, ["A"]), groupsOf(L, []), "a link on the first row means nothing");
  assert.deepStrictEqual(groupsOf(L, [GSENT]), groupsOf(L, []), "the sentinel is never in a run");
  assert.ok(groupsOf(L, ["C", "D"]).every((s) => s.end < L.indexOf(GSENT)), "no span reaches the sentinel");
  assert.strictEqual(spanOf(L, ["C", "D"], 2).start, 1, "spanOf finds the run a member belongs to");
});

test("#745: a run of one IS movePriority — every pre-#745 behaviour is the degenerate case", () => {
  const L = ["A", "B", "C", "D", "E", GSENT];
  for (let from = 0; from < 5; from++) for (const to of [-Infinity, -1, 0, 1, 2, 3, 4, 5, 9, Infinity, NaN]) {
    assert.deepStrictEqual(movePriorityGroup(L, [], from, to), GMP(L, from, to), `from ${from} to ${to}`);
  }
});

test("#745: moving ANY member moves the whole run, order kept, clamped above the sentinel", () => {
  const L = ["A", "B", "C", "D", "E", GSENT], links = ["C", "D"];   // run: B,C,D at 1..3
  for (const member of [1, 2, 3]) {
    assert.deepStrictEqual(movePriorityGroup(L, links, member, member - 1), ["B", "C", "D", "A", "E", GSENT], `↑ on index ${member} moves the block up one`);
    assert.deepStrictEqual(movePriorityGroup(L, links, member, member + 1), ["A", "E", "B", "C", "D", GSENT], `↓ on index ${member} moves the block down one`);
    assert.deepStrictEqual(movePriorityGroup(L, links, member, 0), ["B", "C", "D", "A", "E", GSENT], `⤒ on index ${member}`);
    assert.deepStrictEqual(movePriorityGroup(L, links, member, Infinity), ["A", "E", "B", "C", "D", GSENT], `⤓ on index ${member} lands directly above the sentinel`);
  }
  // The contract that the first smoke test caught: `to` is where the CLICKED row
  // lands. In the head's frame, ↑ on the middle member was a no-op.
  assert.notDeepStrictEqual(movePriorityGroup(L, links, 2, 1), L, "↑ on the middle member is not a no-op");
  // Invariants that make this a reordering convenience and nothing more.
  for (const to of [0, 1, 2, 3, 4, Infinity]) {
    const out = movePriorityGroup(L, links, 2, to);
    assert.deepStrictEqual([...out].sort(), [...L].sort(), "membership never changes");
    assert.strictEqual(new Set(out).size, out.length, "every rank stays distinct — nothing ties");
    assert.strictEqual(out[out.length - 1], GSENT, "the sentinel stays last");
    const i = out.indexOf("B");
    assert.deepStrictEqual(out.slice(i, i + 3), ["B", "C", "D"], "the run's internal order is kept");
  }
  assert.deepStrictEqual(movePriorityGroup(L, links, 2, NaN), L, "NaN is a no-op, not a move to the top");
});

test("#745: dropIndexForRun generalises dropIndexFor, and a target inside the run is a no-op", () => {
  for (let from = 0; from < 6; from++) for (let to = 0; to < 6; to++) for (const after of [false, true]) {
    if (to === from) continue;
    assert.strictEqual(dropIndexForRun(from, 1, to, after), dropIndexFor(from, to, after), `len 1 == dropIndexFor (${from},${to},${after})`);
  }
  assert.strictEqual(dropIndexForRun(1, 3, 2, true), 1, "dropping a 3-run onto its own middle does nothing");
  // A 3-run at 1..3 dropped after E(4): E moves up to 1 once the run is removed,
  // so the head lands at 2. Before A(0): head lands at 0.
  assert.strictEqual(dropIndexForRun(1, 3, 4, true), 2);
  assert.strictEqual(dropIndexForRun(1, 3, 0, false), 0);
});

test("#745: a drop into the middle of a block snaps to its boundary", () => {
  const L = ["A", "B", "C", "D", "E", GSENT], links = ["C", "D"];
  assert.deepStrictEqual(snapDropToGroup(L, links, 2, false), { to: 1, after: false }, "before C -> before the head B");
  assert.deepStrictEqual(snapDropToGroup(L, links, 2, true), { to: 3, after: true }, "after C -> after the tail D");
  assert.deepStrictEqual(snapDropToGroup(L, links, 4, true), { to: 4, after: true }, "a singleton target is unchanged");
  // End to end: dragging E (a singleton) to between C and D lands it AFTER the block.
  const snapped = snapDropToGroup(L, links, 2, true);
  const out = movePriorityGroup(L, links, 4, dropIndexForRun(4, 1, snapped.to, snapped.after));
  assert.deepStrictEqual(out, ["A", "B", "C", "D", "E", GSENT].slice(0, 5).concat(GSENT), "E after D is where it already was");
  const out2 = movePriorityGroup(L, links, 4, dropIndexForRun(4, 1, snapDropToGroup(L, links, 2, false).to, false));
  assert.deepStrictEqual(out2, ["A", "E", "B", "C", "D", GSENT], "E 'before C' lands before the block's head, never inside it");
});

test("#745: deleting a member — the follower stays linked iff the deleted row was", () => {
  const L = ["A", "B", "C", "D", "E", GSENT], links = ["C", "D"];   // B heads C,D
  assert.deepStrictEqual(linksAfterDelete(L, links, 1).sort(), ["D"], "delete the head B: C becomes the new head, D stays linked to C");
  assert.deepStrictEqual(linksAfterDelete(L, links, 2).sort(), ["D"], "delete the middle C: D stays linked, now to B");
  assert.deepStrictEqual(linksAfterDelete(L, links, 3).sort(), ["C"], "delete the tail D: just gone");
  assert.deepStrictEqual(linksAfterDelete(L, links, 0).sort(), ["C", "D"], "delete unrelated A: untouched");
  // The rule it exists for: deleting a head must never leave the next member
  // "linked" to whatever sits above.
  const afterHeadGone = ["A", "C", "D", "E", GSENT];
  assert.deepStrictEqual(groupsOf(afterHeadGone, linksAfterDelete(L, links, 1)), [{ start: 0, end: 0 }, { start: 1, end: 2 }, { start: 3, end: 3 }],
    "C,D is still one run of two — not A,C,D as a run of three");
});

test("#745: a preset bundle keeps its identity after it lands; an already-ranked member is not pulled in", () => {
  const before = ["Constitution", "Dodge", GSENT];
  const after = ["Constitution", "Dodge", "Melee Power", "Doublestrike", "Accuracy", GSENT];   // what addBundle lands
  assert.deepStrictEqual(linksAfterBundle(before, after, []).sort(), ["Accuracy", "Doublestrike"],
    "every NEWLY landed name except the first is linked — Melee Power heads the block");
  assert.deepStrictEqual(linksAfterBundle(before, after, ["Dodge"]).sort(), ["Accuracy", "Dodge", "Doublestrike"], "existing links are kept");
  assert.deepStrictEqual(linksAfterBundle(before, before, []), [], "nothing landed, nothing linked");
  assert.ok(!linksAfterBundle(before, after, []).includes("Constitution"), "a member the player already had stays where they put it");
  assert.ok(!linksAfterBundle([], [GSENT, "X"], []).includes(GSENT), "the sentinel is never linked");
});

test("#745: pruneLinks keeps only links whose name is still ranked", () => {
  assert.deepStrictEqual(pruneLinks(["A", "B", GSENT], ["B", "Gone", GSENT, "B"]), ["B"], "dropped, dedup'd, sentinel excluded");
  assert.deepStrictEqual(pruneLinks(["A"], null), []);
});

test("#745: the wiring — every writer of links has exactly its one rule", () => {
  // From renderRankedList onward: every region this test reads (the delete and
  // link branches, the drop commit, the preset and saved applies, the load path)
  // sits after it, and the whole-file slice also counted snapDropToGroup's
  // DEFINITION as a "site" — which made the correct code fail this test.
  const wire = codeOnly(WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderRankedList")));
  // Delete prunes BEFORE the splice: the rule needs both neighbours off the pre-delete list.
  const del = srcBetween(wire, "else if (b.dataset.del != null) {", "openPanelSweep(p);", "delete branch");
  assert.ok(del.indexOf("linksAfterDelete(state.priorities, state.priorityLinks, +b.dataset.del)") < del.indexOf("state.priorities.splice(+b.dataset.del, 1)"),
    "links are pruned from the pre-delete list, before the splice");
  // A preset landing links; a saved-bundle replace clears.
  assert.ok(/const _before = \(state\.priorities \|\| \[\]\)\.slice\(\);\s*state\.priorities = addBundle\(/.test(wire), "the preset apply captures the list before landing");
  assert.ok(/state\.priorityLinks = linksAfterBundle\(_before, state\.priorities, state\.priorityLinks\)/.test(wire), "and links the landed run");
  const saved = srcBetween(wire, "const next = applySavedBundle(rec, state.priorities, vocab, state.declaredCredits);", "renderRanked();", "saved apply");
  assert.ok(/state\.priorityLinks = \[\];/.test(saved), "a whole-list replace clears links rather than pruning by name");
  // Load restores AFTER the migration and both heals.
  const load = srcBetween(wire, "state.priorities = healUtilityTier(", "state.slotConstraints = i.slotConstraints", "load path");
  assert.ok(load.indexOf("state.priorities = _uHeal.priorities;") < load.indexOf("state.priorityLinks = pruneLinks(state.priorities"),
    "links are pruned against the fully healed list");
  // The link toggle writes the side-car and returns focus to itself (D1).
  const link = srcBetween(wire, "else if (b.dataset.link != null) {", "else if (b.dataset.btall", "link branch");
  assert.ok(/state\.priorityLinks = \[\.\.\.set\];/.test(link), "the toggle writes the side-car");
  assert.ok(/after = \(\) => \{ const t = ol\.querySelector\(`button\[data-link="\$\{i\}"\]`\)/.test(link), "and restores focus to the same toggle");
  // Moves never edit links — the trap the plan names. No move branch touches priorityLinks.
  const moves = srcBetween(wire, "if (b.dataset.top != null)", "else if (b.dataset.link != null)", "move branches");
  assert.ok(!/priorityLinks = /.test(moves), "a move never writes links; adjacency is preserved by the primitive");
  // The snap lives in targetAt and NOWHERE else, so the indicator and the drop
  // share one answer — what the player sees is where it lands. The first browser
  // run had it only on the commit, and the indicator lit the middle of a block.
  const tgt = srcBetween(wire, "const targetAt = (x, y) => {", "const showIndicator", "targetAt");
  assert.ok(/snapDropToGroup\(state\.priorities, state\.priorityLinks, \+hit\.dataset\.i/.test(tgt), "targetAt snaps");
  assert.ok(/const li = rowsOf\(\)\[snapped\.to\] \|\| hit;/.test(tgt), "and lights the SNAPPED row, not the hovered one");
  assert.strictEqual((wire.match(/snapDropToGroup\(/g) || []).length, 1, "exactly one snap site in the renderer");
  const drop = srcBetween(wire, "const srcSpan = spanOf(state.priorities, state.priorityLinks, d.from)", "rerender();", "drop commit");
  assert.ok(/d\.target\.to, d\.target\.after\)/.test(drop), "the commit trusts the already-snapped target");
  assert.ok(/head \+ \(d\.from - srcSpan\.start\)/.test(drop), "the head-frame answer is converted to the grabbed row's frame");
  // No indicator inside the grabbed row's own block: that drop is a no-op.
  const ind = srcBetween(wire, "const showIndicator = (t) => {", "const endDrag", "showIndicator");
  assert.ok(/t\.to >= own\.start && t\.to <= own\.end\) return;/.test(ind), "a target within the source's own span shows nothing");
});

test("#745: the row carries the bracket classes, and the CSS draws them without breaking the grid", () => {
  const row = srcBetween(WIZARD_SRC, "function rankedHTML()", "function reorderControlsHTML", "rankedHTML");
  assert.ok(/class="wz-linked"/.test(row) && /class="wz-group-head"/.test(row), "members and heads are classed");
  assert.ok(/state\.priorities\[i \+ 1\] !== _utilitySentinel/.test(row), "a row above the sentinel is never a head");
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const rule = srcBetween(css, ".wz-ranked > li.wz-group-head, .wz-ranked > li.wz-linked {", "}", "bracket rule");
  // 3px border + 10px padding == the 1px + 12px every other row has, so the grip
  // column stays aligned down the list; and border-left, not box-shadow, because
  // the drop indicator owns box-shadow and a linked row must still show a drop.
  assert.ok(/border-left:\s*3px solid var\(--accent\)/.test(rule) && /padding-left:\s*10px/.test(rule), "the bracket gives back its width in padding");
  assert.ok(!/box-shadow/.test(rule), "and does not fight the drop indicator for box-shadow");
  assert.ok(/\.wz-ctl button\[aria-pressed="true"\]/.test(css), "the pressed toggle is styled");
});


// ---------------------------------------------------------------------------
// #110 U1 — blocklist state reaches the query.

test("U1/#110: buildQuery threads the blocklist as a fresh array", () => {
  const q = buildQuery({ ...baseState(), blocklist: ["Lunar Gem of Abjuration (Heroic)"] });
  assert.deepStrictEqual(q.blocklist, ["Lunar Gem of Abjuration (Heroic)"]);
  const src = { ...baseState(), blocklist: ["A"] };
  const q2 = buildQuery(src);
  q2.blocklist.push("B");
  assert.deepStrictEqual(src.blocklist, ["A"], "the query holds a copy, not the live state array");
});

test("U1/#110: buildQuery defaults an absent blocklist to empty (pre-feature state)", () => {
  const q = buildQuery(baseState());
  assert.deepStrictEqual(q.blocklist, [], "absent -> empty array, never undefined");
});


// ---------------------------------------------------------------------------
// #110 U3/U4/U5 — the blocklist mutation core (pure; the renderers are DOM-bound).

test("U3/#110: addBlocks adds one entry, dedupes, and removal leaves the rest", () => {
  const r1 = addBlocks([], ["Lunar Gem of Abjuration (Heroic)"], {});
  assert.deepStrictEqual(r1.list, ["Lunar Gem of Abjuration (Heroic)"]);
  const r2 = addBlocks(r1.list, ["Lunar Gem of Abjuration (Heroic)"], {});
  assert.deepStrictEqual(r2.list, r1.list, "blocking twice does not duplicate");
  assert.deepStrictEqual(r2.added, [], "the duplicate adds nothing");
  const afterRemove = removeBlock(["A", "B", "C"], "B");
  assert.deepStrictEqual(afterRemove, ["A", "C"]);
});

test("U4/#110: one action over a staged set adds one entry per selection", () => {
  const staged = ["Gem A", "Gem B", "Gem C", "Gem A"];   // a double-tick stays one entry
  const r = addBlocks([], staged, {});
  assert.deepStrictEqual(r.list, ["Gem A", "Gem B", "Gem C"]);
  assert.strictEqual(r.added.length, 3);
  // no pattern is stored — the list holds concrete ids only
  assert.ok(r.list.every((e) => typeof e === "string" && !e.includes("*")));
});

test("U4/#110: an already-blocked variant is not duplicated by block-selected", () => {
  const r = addBlocks(["Gem A"], ["Gem A", "Gem B"], {});
  assert.deepStrictEqual(r.list, ["Gem A", "Gem B"]);
  assert.deepStrictEqual(r.added, ["Gem B"]);
});

// #623 — the gear-pool folds' collapsed status lines. `poolStatus` computed the
// right answer and only `stepPool()` ever wrote it, so a targeted list render left
// the summary stating the state the panel was in BEFORE the player touched it.

test("#623: every panel poolStatus answers for has a live status refresh", () => {
  // A completeness claim across seven panels, so it is asserted rather than
  // trusted. `setaug` had this fix and the other six did not, for months — the
  // way that stops recurring is a check, not a careful edit.
  const body = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function poolStatus(key)"));
  const decl = body.slice(0, body.indexOf("\n    }"));
  const keys = [...decl.matchAll(/case "([a-z]+)":/g)].map((m) => m[1]);
  assert.ok(keys.length >= 7, `poolStatus should answer for at least 7 panels, found ${keys.length}`);
  const refreshed = new Set(
    [...WIZARD_SRC.matchAll(/refreshPoolStatus\("([a-z]+)"\)/g)].map((m) => m[1]));
  const missing = keys.filter((k) => !refreshed.has(k));
  assert.deepStrictEqual(missing, [],
    `panel(s) whose collapsed summary never repaints after a mutation: ${missing}. `
    + "The summary is the only thing visible while the fold is shut, which is its "
    + "default state, so a stale one is the whole disclosure.");
});

test("#623: the slot-constraint MAP is never passed where one constraint is expected", () => {
  // `pinnedVariantIds(c)` returns [] unless `c.type === "pin"`. The map is keyed
  // by slot and has no `type`, so passing it yields [] for every build — which is
  // how the pin fold reported "nothing pinned" over a populated pin list. A
  // contract violation that returns a plausible empty answer instead of throwing.
  const calls = [...WIZARD_SRC.matchAll(/_pinnedVariantIds\(([^)]*)\)/g)].map((m) => m[1].trim());
  assert.ok(calls.length >= 4, `expected several call sites, found ${calls.length}`);
  const wrong = calls.filter((a) => /^state\.slotConstraints$/.test(a));
  assert.deepStrictEqual(wrong, [],
    "pinnedVariantIds takes ONE slot's constraint — iterate the map's values instead");
});

test("#623: the status patch targets the styled span, never the summary text", () => {
  // Writing textContent on the <summary> flattens the fold's `.wz-sub` styling on
  // the first tick, so the status would change font the moment the player used
  // it. That is why the ONE panel which already had this patched the span.
  const i = WIZARD_SRC.indexOf("function refreshPoolStatus(");
  assert.ok(i > 0, "the shared helper exists");
  const fn = WIZARD_SRC.slice(i, WIZARD_SRC.indexOf("\n    }", i));
  assert.ok(/summary \.wz-sub/.test(fn), "it resolves the styled span");
  assert.ok(/data-poolfold/.test(fn), "keyed by the fold's own attribute, not a per-panel id");
  assert.ok(!/sum\.textContent/.test(fn), "and never writes the summary's own text");
});

test("#620: blocking a pinned variant lands the block and displaces the pin", () => {
  const sc = {}; applyPinId(sc, "Ring", "Contested Ring", () => 2);
  const r = addBlocks([], ["Contested Ring", "Free Gem"], sc);
  assert.deepStrictEqual(r.list, ["Contested Ring", "Free Gem"],
    "a block is a hard rule — the pinned id lands too, it is not refused");
  assert.deepStrictEqual(r.displaced, [{ id: "Contested Ring", slot: "Ring" }],
    "the displaced pin names its slot so the confirmation can state it");
  assert.deepStrictEqual(sc, { Ring: { type: "pin", variant_ids: ["Contested Ring"] } },
    "addBlocks stays pure — the caller applies the unpin through removePinFrom");
});

test("#620: a displaced Ring pin loses only the blocked variant, not its co-pin", () => {
  const sc = {};
  applyPinId(sc, "Ring", "Contested Ring", () => 2);
  applyPinId(sc, "Ring", "Innocent Ring", () => 2);
  const r = addBlocks([], ["Contested Ring"], sc);
  assert.deepStrictEqual(r.displaced, [{ id: "Contested Ring", slot: "Ring" }]);
  for (const x of r.displaced) removePinFrom(sc, x.slot, x.id, () => 2);
  assert.deepStrictEqual(sc, { Ring: { type: "pin", variant_ids: ["Innocent Ring"] } },
    "the second Ring pin survives — a block conflicts only on the id being blocked");
});

test("#620: displacing the only pin in a slot drops the constraint entirely", () => {
  const sc = {}; applyPinId(sc, "Trinket", "Legendary Heartshard", () => 1);
  const r = addBlocks([], ["Legendary Heartshard"], sc);
  for (const x of r.displaced) removePinFrom(sc, x.slot, x.id, () => 1);
  assert.deepStrictEqual(sc, {}, "no empty pin husk is left behind");
});

test("#620: the confirmation names every displaced pin and its slot", () => {
  const one = blockDisplacesPinText([{ id: "Legendary Heartshard", slot: "Trinket" }]);
  assert.ok(one.includes("Legendary Heartshard"), "the item is named");
  assert.ok(one.includes("Trinket"), "the slot is named");
  assert.ok(/\bis pinned\b/.test(one) && /removes that pin/.test(one), "singular wording");
  const two = blockDisplacesPinText([
    { id: "A", slot: "Ring" }, { id: "B", slot: "Cloak" },
  ]);
  assert.ok(two.includes("A") && two.includes("B") && two.includes("Ring") && two.includes("Cloak"));
  assert.ok(/\bare pinned\b/.test(two) && /removes those pins/.test(two), "plural wording");
  assert.strictEqual(blockDisplacesPinText([]), "", "nothing displaced, nothing to confirm");
  assert.strictEqual(blockDisplacesPinText(undefined), "", "an absent list never prompts");
});

test("#620: committing a block that displaces a pin redraws the pin surfaces", () => {
  // The handler mutates slotConstraints, so it owes the same redraw every other
  // pin mutation does. Without it the displaced pin stays on screen and the player
  // reads a constraint that no longer exists — the failure this fix exists to end.
  const i = WIZARD_SRC.indexOf('getElementById("wz-block-commit")');
  assert.ok(i > 0, "the commit handler resolves");
  const handler = WIZARD_SRC.slice(i, i + 1400);
  assert.ok(/removePinFrom\(state\.slotConstraints/.test(handler), "the unpin is applied");
  assert.ok(/renderPinList\(\)/.test(handler), "the pin list is redrawn");
  assert.ok(/renderPinResults\(\)/.test(handler), "the pin search rows are redrawn");
});

test("#620: the block search row for a pinned item is tickable, not disabled", () => {
  // The pure core learning block-beats-pin is useless if the only surface a
  // player reaches it from refuses the tick. This asserts the row template, which
  // is where the old rule was ALSO enforced — and where a browser check caught it
  // still standing after addBlocks had been fixed.
  const start = WIZARD_SRC.indexOf("function renderBlockResults(");
  const end = WIZARD_SRC.indexOf("\n    function ", start + 1);
  assert.ok(end > start, "the slice's end marker resolves");
  const slice = WIZARD_SRC.slice(start, end);
  assert.ok(!/already \|\| pinSlot \? " disabled" : ""/.test(slice),
    "a pinned row must not be disabled — only an already-blocked one is a no-op");
  assert.ok(/\$\{already \? " disabled" : ""\}/.test(slice),
    "an already-blocked row still disables: there is nothing left to add");
  assert.ok(/blocking removes the pin/.test(slice),
    "the row states the consequence rather than silently refusing");
});

test("#620: hand-typed block and imported block now resolve a pin the same way", () => {
  // blockLoadMessage has always told an importing player that a block wins.
  // addBlocks used to say the opposite. The two surfaces must not disagree.
  const sc = {}; applyPinId(sc, "Ring", "Both Ring", () => 2);
  const loadMsg = blockLoadMessage(["Both Ring"], sc, null);
  assert.ok(/block wins/.test(loadMsg), "the load path states block-wins");
  const r = addBlocks([], ["Both Ring"], sc);
  assert.ok(r.list.includes("Both Ring"), "the hand-typed path now agrees with it");
});

test("U5/#110: pinning a blocked variant is refused symmetrically", () => {
  assert.strictEqual(pinBlockedConflict(["Contested Ring"], "Contested Ring"), true);
  assert.strictEqual(pinBlockedConflict(["Other"], "Contested Ring"), false);
  assert.strictEqual(pinBlockedConflict(undefined, "X"), false, "absent blocklist never conflicts");
});

test("U5/#110: a loaded character holding both states is detected for the report", () => {
  const sc = {}; applyPinId(sc, "Ring", "Both Ring", () => 2);
  applyPinId(sc, "Necklace", "Clean Neck", () => 1);
  assert.deepStrictEqual(blockPinOverlap(["Both Ring", "Solo Gem"], sc), ["Both Ring"]);
  assert.deepStrictEqual(blockPinOverlap([], sc), []);
});

test("U5/#110: a Ring pin holding two variants conflicts only on the one being blocked", () => {
  const sc = {}; applyPinId(sc, "Ring", "Ring One", () => 2); applyPinId(sc, "Ring", "Ring Two", () => 2);
  const r = addBlocks([], ["Ring Two"], sc);
  // #620 — the conflict is now a displacement rather than a refusal, but it is
  // still scoped to the id actually being blocked, not to the whole Ring pin.
  assert.deepStrictEqual(r.displaced.map((x) => x.id), ["Ring Two"]);
  const ok = addBlocks([], ["Ring Three"], sc);
  assert.deepStrictEqual(ok.list, ["Ring Three"], "an unpinned third ring blocks fine");
  assert.deepStrictEqual(ok.displaced, [], "an unpinned id displaces nothing");
});


test("U6/#110: a block on a vanished variant is stale; an existing one is not", () => {
  const items = [{ variant_id: "Real Gem", source_item: "Real Gem" },
                 { variant_id: "High ML Ring", source_item: "High ML Ring", ml: 36 }];
  assert.deepStrictEqual(blockStale(["Ghost Gem", "Real Gem"], items), ["Ghost Gem"]);
  // ML-gating is NOT staleness: the id still resolves, so it stays silent.
  assert.deepStrictEqual(blockStale(["High ML Ring"], items), []);
  assert.deepStrictEqual(blockStale([], items), [], "no entries, no report");
});

test("U6/#110: reconciliation never mutates the saved list", () => {
  const saved = ["Ghost Gem", "Real Gem"];
  blockStale(saved, [{ variant_id: "Real Gem" }]);
  assert.deepStrictEqual(saved, ["Ghost Gem", "Real Gem"]);
});

test("U6/#110: an entry named like a JS built-in resolves safely", () => {
  assert.deepStrictEqual(blockStale(["constructor"], [{ variant_id: "A" }]), ["constructor"],
    "a Set lookup, not an object key walk — no prototype hit");
});

test("U5+U6/#110: blockLoadMessage names both facts, and is null when clean", () => {
  const sc = {}; applyPinId(sc, "Ring", "Both Ring", () => 2);
  const items = [{ variant_id: "Both Ring" }];
  const msg = blockLoadMessage(["Both Ring", "Ghost Gem"], sc, items);
  assert.ok(/Both Ring/.test(msg) && /pinned and blocked/.test(msg), "the overlap is named");
  assert.ok(/Ghost Gem/.test(msg) && /no longer/.test(msg), "the stale entry is named");
  assert.strictEqual(blockLoadMessage(["Both Ring"], {}, items), null,
    "no stale entries and no overlap -> no message at all, not an empty one");
});

// ---------------------------------------------------------------------------
// #110 review fixes — the load path's blocklist hygiene, pinned at the source
// level (the load path is DOM-bound; the WIZARD_SRC-slice precedent applies).

test("review/#110: the load path clears the staged block selection", () => {
  const start = WIZARD_SRC.indexOf("function loadCharacter(");
  const end = WIZARD_SRC.indexOf("\n    function ", start + 1);
  assert.ok(end > start, "the slice's end marker resolves");
  const slice = WIZARD_SRC.slice(start, end);
  assert.ok(/blockStage\.clear\(\);/.test(slice),
    "ticks staged on the previous character must not commit into this one");
  // #620 — `state.blockRefusedMsg` is gone with the refusal that fed it, so
  // there is no longer a transient message for the load path to reset.
  // Matched on `state.` so the guard tracks CODE, not prose — every use was a
  // `state.blockRefusedMsg` read or write, and a bare-name match fires on the
  // comment above the render site that explains why the field is gone.
  assert.ok(!/state\.blockRefusedMsg/.test(WIZARD_SRC),
    "the one-shot refusal state is fully removed, not merely unused");
  // The message was interpolated at TWO render sites, and dropping only the
  // declaration left the second one throwing a ReferenceError that no pure-function
  // test could see — it only fired once a blocklist was non-empty. Caught in the
  // browser; pinned here so the next removal of a render-local is complete.
  const rbl = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderBlockList("));
  const body = rbl.slice(0, rbl.indexOf("\n    function "))
    .split("\n").filter((l) => !/^\s*\/\//.test(l)).join("\n");   // code only, not prose
  assert.ok(!/\brefusal\b/.test(body),
    "renderBlockList references no leftover `refusal` local");
});

test("review/#110: the load path sanitizes blocklist elements to non-empty strings", () => {
  const start = WIZARD_SRC.indexOf("function loadCharacter(");
  const end = WIZARD_SRC.indexOf("\n    function ", start + 1);
  assert.ok(end > start, "the slice's end marker resolves");
  const slice = WIZARD_SRC.slice(start, end);
  assert.ok(/i\.blocklist\.filter\(\(x\) => typeof x === "string" && x\)/.test(slice),
    "a hand-edited backup's non-string entries would become unremovable ghost rows");
});

// ---------------------------------------------------------------------------
// U4 (plan 2026-08-12-003, #262) — no-drop-source disclosure at pick time.
// The pin and block search rows are where a player chooses an item; a
// wiki-confirmed sourceless item says so right there, as one more per-row note
// beside the existing "· pinned" / "· blocked" state notes.
// ---------------------------------------------------------------------------

test("U4/262: noDropNote renders the note for a flagged item, nothing otherwise", () => {
  assert.strictEqual(noDropNote({ no_drop_source: true }), " · no known live drop source");
  assert.strictEqual(noDropNote({}), "", "unflagged: no note (absence, not empty wording)");
  assert.strictEqual(noDropNote({ no_drop_source: false }), "");
  assert.strictEqual(noDropNote(null), "");
  assert.ok(!/unobtainable/i.test(noDropNote({ no_drop_source: true })), "R5: 'unobtainable' never appears");
});

test("U4/262: a real flagged item carries the note; an unflagged one doesn't", () => {
  const flagged = realData.items.filter((v) => v.no_drop_source === true);
  assert.ok(flagged.length >= 2, "the wiki-confirmed items survive dataset normalization");
  // 397c673 — the Spider Queen bracers were the exemplar and are no longer flagged:
  // Update 81.2 shipped `Raiding the Raiders` (2026-08-19), which sources them, so
  // the shard retired both after re-reading their wiki pages. The exemplar moves to
  // the #93 case and their absence is pinned, so a regression that re-flags a
  // sourced item still fails here.
  assert.ok(flagged.some((v) => /Seeker Tap of Spellsight/.test(v.variant_id)));
  assert.ok(!flagged.some((v) => /Bracers of the Spider Queen/.test(v.variant_id)));
  for (const v of flagged) assert.ok(noDropNote(v).includes("no known live drop source"));
  const plain = realData.items.find((v) => !v.no_drop_source);
  assert.strictEqual(noDropNote(plain), "");
});

test("U4/262: the PIN search row template appends the note (source wiring)", () => {
  // The render is DOM-bound; the WIZARD_SRC-slice precedent applies.
  const src = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderPinResults("));
  const body = src.slice(0, src.indexOf("function renderPinList("));
  assert.ok(/noDropNote\(v\)/.test(body), "the pin row's state-note string appends noDropNote(v)");
});

test("U4/262: the BLOCK search row template appends the note (source wiring)", () => {
  const src = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function renderBlockResults("));
  const body = src.slice(0, src.indexOf("function renderBlockList("));
  assert.ok(/noDropNote\(v\)/.test(body), "the block row's note string appends noDropNote(v)");
});

// ---- #91 U4 — Utility tier: seeding, healing, re-add, panel suppression -------
// The tier's presence/position lives in the persisted priority list, never
// closure state; these cover the pure lifecycle helpers plus the query-side
// defensive gates (R1, R2, R15, KTD8).
{
  const { newPriorityList, insertAboveTrailingSentinel, healUtilityTier, restoredRenderQuery, datalistStats } = require("../web/wizard.js");
  const { UTILITY_SENTINEL } = require("../web/model.js");
  const S = UTILITY_SENTINEL;
  const U4_VOCAB = buildPickerVocabulary(realData);

  test("#91 U4/R1: a new priority list is born with the sentinel at the bottom", () => {
    assert.deepStrictEqual(newPriorityList(), [S]);
    assert.strictEqual(S, "Utility effects", "display name is the solver's sentinel, verbatim");
  });

  test("#91 U4/R1: the wizard state init seeds priorities from newPriorityList (source wiring)", () => {
    assert.ok(/priorities:\s*newPriorityList\(\)/.test(WIZARD_SRC),
      "the fresh-state literal births the list through the seeding helper");
  });

  test("#91 U4/R1: adding a stat lands ABOVE a bottom-seated sentinel", () => {
    const out = resolvePriorityAdd("Dodge", U4_VOCAB, ["Constitution", S]);
    assert.ok(out.ok);
    assert.deepStrictEqual(out.priorities, ["Constitution", "Dodge", S],
      "the seeded default keeps every ranked stat above utility");
  });

  test("#91 U4/R2: a dragged-up sentinel is respected — adds append at the true bottom", () => {
    const out = resolvePriorityAdd("Dodge", U4_VOCAB, [S, "Constitution"]);
    assert.ok(out.ok);
    assert.deepStrictEqual(out.priorities, [S, "Constitution", "Dodge"]);
  });

  test("#91 U4/R1: an alias expansion also lands above a bottom-seated sentinel", () => {
    const out = resolvePriorityAdd("Parrying", U4_VOCAB, ["Constitution", S]);
    assert.ok(out.ok);
    assert.deepStrictEqual(out.priorities, ["Constitution",
      "Armor Class", "Fortitude Save", "Reflex Save", "Will Save", S]);
  });

  test("#91 U4/R1: addBundle keeps a bottom-seated sentinel at the bottom", () => {
    const out = addBundle("Basic", [S], U4_VOCAB);
    assert.ok(out.length > 1, "the bundle landed");
    assert.strictEqual(out[out.length - 1], S, "sentinel still last");
    assert.strictEqual(out.filter((p) => p === S).length, 1, "and not duplicated");
  });

  test("#91 U4: insertAboveTrailingSentinel is pure and position-aware", () => {
    const ranked = ["Constitution", S];
    const out = insertAboveTrailingSentinel(ranked, "Dodge");
    assert.deepStrictEqual(out, ["Constitution", "Dodge", S]);
    assert.deepStrictEqual(ranked, ["Constitution", S], "input untouched");
    assert.deepStrictEqual(insertAboveTrailingSentinel(["Constitution"], "Dodge"),
      ["Constitution", "Dodge"], "no sentinel: plain append");
  });

  test("#91 U4/R15: resolvePriorityAdd re-adds the sentinel, case-insensitively, at the bottom", () => {
    const out = resolvePriorityAdd("utility effects", U4_VOCAB, ["Constitution"]);
    assert.ok(out.ok, "accepted even though it is not a vocab stat");
    assert.deepStrictEqual(out.priorities, ["Constitution", S]);
    assert.deepStrictEqual(out.substitutions, []);
    assert.ok(!U4_VOCAB.known.has(S), "the sentinel deliberately never joins `known`");
  });

  test("#91 U4/R15: re-adding an already-present sentinel is a silent no-op, never a duplicate", () => {
    const out = resolvePriorityAdd(S, U4_VOCAB, ["Constitution", S]);
    assert.ok(!out.ok);
    assert.deepStrictEqual(out.priorities, ["Constitution", S], "unchanged");
    assert.strictEqual(out.message, undefined, "and says nothing, like a duplicate stat");
  });

  test("#91 U4/KTD8: an unmarked (pre-feature) restore heals — sentinel appended at bottom", () => {
    assert.deepStrictEqual(healUtilityTier(["Constitution", "Dodge"], false),
      ["Constitution", "Dodge", S]);
  });

  test("#91 U4/KTD8: an unmarked restore with EMPTY priorities heals to a valid list", () => {
    assert.deepStrictEqual(healUtilityTier([], false), [S]);
    assert.deepStrictEqual(healUtilityTier(null, false), [S], "a malformed save still heals");
  });

  test("#91 U4/KTD8: an unmarked restore that already carries the sentinel is not duplicated", () => {
    assert.deepStrictEqual(healUtilityTier(["Constitution", S], false), ["Constitution", S]);
  });

  test("#91 U4/KTD8: a MARKED restore is verbatim — removal persists, position persists", () => {
    assert.deepStrictEqual(healUtilityTier(["Constitution", "Dodge"], true),
      ["Constitution", "Dodge"], "the player removed the tier; it stays removed");
    assert.deepStrictEqual(healUtilityTier(["Constitution", S, "Dodge"], true),
      ["Constitution", S, "Dodge"], "a dragged position restores exactly");
  });

  test("#91 U4/KTD8: the load path heals through healUtilityTier + the marker (source wiring)", () => {
    assert.ok(/healUtilityTier\(state\.priorities,\s*!!i\.utility_tier_aware\)/.test(WIZARD_SRC),
      "the restore path routes the restored list through the healing rule");
  });

  test("#91 U4/R15: the sentinel row's Advanced panel is suppressed, whatever state holds", () => {
    const st = { priorities: [S], targetFloors: { [S]: 3 }, targetCaps: { [S]: 9 },
      declaredCredits: { [`${S}||Enhancement`]: { stat: S, bonus_type: "Enhancement", value: 2 } } };
    const adv = advancedRowModel(S, st, U4_VOCAB);
    assert.strictEqual(adv.suppressed, true);
    assert.strictEqual(adv.floor, null, "a stale bound never surfaces as a live control");
    assert.strictEqual(adv.cap, null);
    assert.strictEqual(adv.canCredit, false);
    assert.deepStrictEqual(adv.credits, []);
    assert.strictEqual(adv.badgeCount, 0);
  });

  test("#91 U4/R15: rankedHTML renders no Advanced panel for a suppressed row (source wiring)", () => {
    assert.ok(/adv\.suppressed \? "" : advancedHTML\(/.test(WIZARD_SRC),
      "the row template gates advancedHTML on the model's suppressed flag");
  });

  test("#91 U4/R15: a bound keyed to the sentinel is dropped from the query", () => {
    assert.deepStrictEqual(cleanBoundMap({ [S]: 4, Dodge: 2 }), { Dodge: 2 });
    const q = buildQuery({ ...baseState(), priorities: ["Constitution", S],
      targetFloors: { Constitution: 5, [S]: 2 }, targetCaps: { [S]: 9 } });
    assert.deepStrictEqual(q.targetFloors, { Constitution: 5 });
    assert.deepStrictEqual(q.targetCaps, {});
  });

  test("#91 U4/R15: a declared credit keyed to the sentinel is dropped from the query", () => {
    const out = cleanCreditMap({
      [`${S}||Enhancement`]: { stat: S, bonus_type: "Enhancement", value: 2 },
      "Constitution||Insight": { stat: "Constitution", bonus_type: "Insight", value: 2 },
    }, U4_VOCAB);
    assert.deepStrictEqual(Object.keys(out), ["Constitution||Insight"]);
  });

  test("#91 U4/R15: the datalist option list offers the sentinel's display name", () => {
    const opts = datalistStats(U4_VOCAB);
    assert.ok(opts.includes("Utility effects"), "autocomplete offers the re-add");
    assert.ok(!U4_VOCAB.suggestions.includes(S), "seeded at the datalist, not into the vocabulary");
    assert.strictEqual(datalistStats(U4_VOCAB).filter((o) => o === S).length, 1, "once");
  });

  test("#91 U4/R15: both datalists render from the seeded list (source wiring)", () => {
    assert.ok(/const allStats = datalistStats\(vocab\)/.test(WIZARD_SRC),
      "allStats — the source of wz-stats AND wz-stats2 — is the seeded list");
    assert.ok(/id="wz-stats">\$\{allStats\.map/.test(WIZARD_SRC), "wz-stats renders from allStats");
    assert.ok(/id="wz-stats2">\$\{allStats\.map/.test(WIZARD_SRC), "wz-stats2 renders from allStats");
  });

  // ---- review fix — sentinel-only gates ---------------------------------------
  test("#91 (review fix) the solve-button gate and the two re-solve gates route through canAdvance, not a bare length check (source wiring)", () => {
    assert.ok(!/state\.priorities\.length\)\s*solve\(/.test(WIZARD_SRC),
      "no re-solve affordance gates on the bare length any more");
    assert.ok(!/if\s*\(!state\.priorities\.length\)\s*return;\s*\n\s*solving = true/.test(WIZARD_SRC),
      "the solve() internal guard also routes through canAdvance");
    const matches = WIZARD_SRC.match(/canAdvance\("priorities", state\)/g) || [];
    assert.ok(matches.length >= 4,
      `expected canAdvance("priorities", state) at the Continue check, the solve-button check, and both re-solve buttons; found ${matches.length}`);
  });

  // ---- review fix — healed-restore disclosure reachability ------------------
  test("#91 (review fix) restoredRenderQuery: a healed pre-feature restore's render targets include the sentinel, and the report-absent utility card becomes reachable", () => {
    const results = require("../web/results.js");
    const storedQuery = { targets: ["Constitution", "Dodge"], slotConstraints: {} };
    const snapshotBeforeCall = JSON.parse(JSON.stringify(storedQuery));
    const renderQuery = restoredRenderQuery(storedQuery, false);   // unmarked (pre-feature)

    assert.deepStrictEqual(storedQuery, snapshotBeforeCall, "the stored record's query is never mutated");
    assert.notStrictEqual(renderQuery, storedQuery, "a NEW object is returned for rendering");
    assert.deepStrictEqual(renderQuery.targets, ["Constitution", "Dodge", S]);

    // A restored pre-feature snapshot has no utilityReport — confirm the healed
    // render targets actually reach utilityCard's report-absent branch (never
    // the zero-state, which would be a false claim about an unknown count).
    const snap = { chosen: [], effective: { Constitution: 20, Dodge: 5 } };   // no utilityReport
    const idx = renderQuery.targets.indexOf(S);
    const card = results.utilityCard(snap, idx);
    assert.ok(card.includes("predates utility tracking"), "the report-absent disclosure is reachable");
  });

  test("#91 (review fix) restoredRenderQuery: a query already carrying the sentinel is returned untouched", () => {
    const q = { targets: ["Constitution", S] };
    assert.strictEqual(restoredRenderQuery(q, false), q, "already present: same reference back, unmarked");
    assert.strictEqual(restoredRenderQuery(q, true), q, "already present: same reference back, marked");
  });

  test("#91 (review fix) restoredRenderQuery: a MARKED (post-feature) restore renders verbatim, even with no utility ranked", () => {
    const q = { targets: ["Constitution", "Dodge"] };   // the player legitimately ranked no utility
    assert.strictEqual(restoredRenderQuery(q, true), q, "marked restores are never healed for render either");
  });

  test("#91 (review fix) loadCharacter routes the restored render through restoredRenderQuery, while buildModel/state.lastRun keep the unmutated query (source wiring)", () => {
    const at = WIZARD_SRC.indexOf("function loadCharacter(");
    assert.ok(at > 0, "loadCharacter exists");
    // #429 review #5 — this used to slice to `function renderSavedPicker`, which
    // #428 renamed to railHTML. indexOf returned -1, slice(at, -1) covered the
    // rest of the file, and all four assertions below could match anywhere. The
    // end marker is now asserted rather than assumed.
    const end = WIZARD_SRC.indexOf("\n    function railHTML", at);
    assert.ok(end > at, "the slice's end marker resolves — an unresolved one silently widens it");
    const fn = WIZARD_SRC.slice(at, end);
    assert.ok(/restoredRenderQuery\(query, !!i\.utility_tier_aware\)/.test(fn),
      "the render-only query is derived through the shared pure helper");
    assert.ok(/buildModel\(candidateItems\(\), query,/.test(fn),
      "the model is still built from the unmutated query");
    assert.ok(/state\.lastRun = \{ model, result: snap, query,/.test(fn),
      "state.lastRun (read by a later Save) keeps the original, unhealed query");
    assert.ok(/query: renderQuery/.test(fn),
      "renderResults is handed the render-only copy, not `query` itself");
  });
}

// #346 — the ladder's UI options must match the model's vocabulary exactly.
// wizard.js hand-writes the rung list with its player-facing labels (copy belongs
// in the UI, not the model), so the two CAN drift — this is the assertion that
// stops a rung being added, removed, or reordered in one place only.
test("#346: the rendered ladder options match CRAFTING_RUNGS in order and value", () => {
  const M = require("../web/model.js");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const block = src.slice(src.indexOf("const RUNGS = ["));
  const rendered = [...block.slice(0, block.indexOf("];")).matchAll(/\["([a-z-]+)",/g)].map((m) => m[1]);
  assert.deepStrictEqual(rendered, M.CRAFTING_RUNGS,
    "every rung the model knows is offered, in rank order, with no extras");
});

// #346 — the three readers of the ladder now share ONE precedence implementation.
// They did not always: the model seam drifted and solved a legacy-only query with
// the craftable pools fully live. This table pins that they agree.
test("#346: every reader of the ladder agrees on the same precedence", () => {
  const M = require("../web/model.js");
  const P = require("../web/projection.js");
  const cases = [
    [{}, "everything"],
    [{ excludeCraftingSystems: false }, "everything"],
    [{ excludeCraftingSystems: true }, "no-niche-crafting"],
    [{ craftingRung: "printed-only" }, "printed-only"],
    [{ craftingRung: "printed-only", excludeCraftingSystems: true }, "printed-only"],
    [{ craftingRung: "everything", excludeCraftingSystems: true }, "everything"],
    [{ craftingRung: "nonsense", excludeCraftingSystems: true }, "everything"],
  ];
  for (const [input, expected] of cases) {
    assert.strictEqual(M.craftingRung(input), expected, `model seam: ${JSON.stringify(input)}`);
    assert.strictEqual(rungFromInputs(input), expected, `wizard load path: ${JSON.stringify(input)}`);
    // The projection reads the same rule through craftingExcludedLine's rung branch.
    const line = P.craftingExcludedLine({ query: input, snapshot: { augmentsPlaced: [] } }) || "";
    // #735 — the phrase list grew when the rung was relabelled. This assertion
    // infers "is this rung restrictive?" from the notice PROSE, so a reworded
    // notice reads as unrestrictive until the pattern follows it. That coupling
    // is the price of checking that every reader agrees; keep the alternation in
    // step with `craftingExcludedLine` whenever its wording changes.
    const impliedRestrictive = /excluded from this solve|nothing beyond what is printed|did not choose any crafting options/.test(line);
    assert.strictEqual(impliedRestrictive, expected !== "everything",
      `projection notice: ${JSON.stringify(input)} implies ${expected}`);
  }
});

// #346 (U2) — the Set Augments picker is set-bonus crafting, cleared by every
// rung from no-niche-crafting down. Leaving it live there would let a player tick
// boxes the solve cannot honour: the contradictory-but-permitted state the
// ladder's own rule exists to prevent. Same treatment as the augment ML ceiling.
test("#346: the Set Augments picker is disabled on rungs that clear set-bonus crafting", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const block = srcFrom(src, 'poolFold("setaug"', 1800, "wz-setaug block");
  assert.match(block, /setAugInert \? " disabled" : ""/,
    "the checkboxes carry a disabled branch keyed on the rung");
  // The wording gained "on the Character step" when the panel moved to Gear pool: the
  // control that makes it inert now lives somewhere else, and an inert panel whose
  // explanation does not say where the cause is leaves the player hunting for it.
  assert.match(block, /Not applicable — the crafting rung you chose on the Character step excludes set-bonus crafting/,
    "and the reason is stated, never left silently inert");
  assert.match(block, /Character step/,
    "and it names the step that owns the control, since it is no longer this one");
  assert.match(block, /Your selections are kept/,
    "and the player is told their ticks survive the trip");
  // Keyed on the niche-crafting rung, not the augment rungs — that is where the
  // model actually clears augmentSetDefs.
  assert.match(src, /const setAugInert = _rungExcludesNicheCrafting\(/,
    "gated on the rung that actually clears the family");
});

// #332 — SOURCE-TEXT WIRING GUARD. This is the guard whose absence let the whole
// disclosure ship dead: web/query.js is not loaded by web/index.html, so wiring the
// sets there reached a file the app never runs. Every unit test passed because each
// one drove buildModel directly. This asserts the LIVE call sites pass the object
// shape, which no unit test can observe.
test("#332/#380: both live buildModel call sites thread {counting, notCounted}", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const calls = [...src.matchAll(/buildModel\(/g)].map((m) => m.index);
  assert.strictEqual(calls.length, 2, "wizard.js has exactly the two known buildModel call sites");
  for (const at of calls) {
    const region = src.slice(at, src.indexOf(");", at) + 2);
    assert.ok(/counting:\s*vocab\.utilityCounting/.test(region),
      `a buildModel call at index ${at} must pass the counting set as { counting: ... }`);
    assert.ok(/notCounted:\s*vocab\.utilityNotCounted/.test(region),
      `a buildModel call at index ${at} must pass the not-counted names as { notCounted: ... }`);
    assert.ok(!/\badmitted:/.test(region),
      `a buildModel call at index ${at} must not carry the pre-#380 \`admitted\` key`);
    assert.ok(!/augment_set_defs,\s*vocab\.utilityCounting\s*\|\|\s*null/.test(region),
      "the pre-#332 bare-Set form must not survive at a live call site");
  }
});

test("#332: initBrowse receives the picker vocabulary", () => {
  // The call that makes every Browse marker appear. Without a vocabulary, initBrowse
  // renders chips with no markers at all — a silent, total feature loss that no unit
  // test can see, which is the same shape as the buildModel wiring defect above.
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  // The guard's claim is about the VOCABULARY ARGUMENT, not about the arity: #88
  // U10 added a third `hooks` argument, and a guard that pins the closing paren
  // would fail on every future argument while proving nothing more about the one
  // it exists to protect. `[,)]` keeps the position assertion and drops the arity.
  assert.ok(/ItemBrowser\.initBrowse\(\s*dataset\s*,\s*pickerVocabulary\(dataset\)\s*[,)]/.test(src),
    "initBrowse must be passed pickerVocabulary(dataset) as its second argument, not dataset alone");
  assert.ok(!/ItemBrowser\.initBrowse\(\s*dataset\s*\)/.test(src),
    "the pre-#332 single-argument form must not survive");
});

// #88 U10 (R32) — the same shape of guard for the same shape of risk. Browse is
// one of the two creation surfaces R32 names, and it renders its control ONLY
// when a host supplies the hook. Dropping the hook at the call site removes the
// surface silently: no error, no failing unit test, just a feature that quietly
// is not there — which is precisely why #332 needed a guard of its own.
test("#88 U10: Browse is handed the override hook that renders its creation control", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  assert.ok(/initBrowse\([\s\S]{0,200}?onOverride\s*:/.test(src),
    "the initBrowse call must pass an onOverride hook");
  const browse = fs.readFileSync(path.join(__dirname, "..", "web", "browse.js"), "utf-8");
  assert.ok(/hooks\s*&&\s*hooks\.onOverride/.test(browse),
    "…and browse.js must gate its control on that hook rather than assuming it");
});

test("#332: web/query.js is NOT a live solve path — index.html must not load it", () => {
  // Pins the fact that made #3 possible, so a future reader is not misled again.
  const fs = require("fs"); const path = require("path");
  const html = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf-8");
  assert.ok(!/src="query\.js/.test(html),
    "if query.js becomes loaded, it is a live solve path and must thread both sets too");
});

// ---------------------------------------------------------------------------
// U3 (plan 2026-08-17-001, #345) — the outbid disclosure renders wherever
// results render. No unit test can observe what the app's OWN calls pass, so
// the call sites are asserted as source text, with a count so a fourth cannot
// appear unguarded. #332 shipped a feature that passed its tests and rendered
// on one surface of four; this is the guard that would have caught it.
// ---------------------------------------------------------------------------

test("#345: every live renderResults call site is accounted for", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const calls = [...src.matchAll(/renderResults\(/g)].map((m) => m.index);
  assert.strictEqual(calls.length, 3,
    `wizard.js has exactly the three known renderResults call sites; found ${calls.length}`);
  for (const at of calls) {
    const region = src.slice(at, src.indexOf(");", at) + 2);
    assert.ok(/\bmodel\b/.test(region) && /\bquery\b/.test(region) && /\bresult\b|\bsnap\b/.test(region),
      "each site must pass model, query and a result — the disclosure needs all three");
  }
  // Exactly one site renders a restored character with no solver attached. That
  // is KTD4's defined degraded state (disclose, do not price), not an oversight.
  const withoutHighs = [...src.matchAll(/renderResults\([^)]*highs:\s*null/g)];
  assert.strictEqual(withoutHighs.length, 1,
    "exactly one restored-snapshot site passes highs: null; pricing is withheld there by design");
});

test("#345: the pricing gate is a capability probe, not an assumption", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "results.js"), "utf-8");
  const fn = fnBody(src, "function canPriceOutbid()", 2);
  assert.ok(/typeof attributeOutbid === "function"/.test(fn), "probes the solver function");
  assert.ok(/!!highs/.test(fn), "and the solver instance — a restored render has none");
  assert.ok(/optimum && optimum\.program/.test(fn), "and the program the probe needs");
});

test("#345 U4: every live render site can accept a trade, not just the fresh one", () => {
  // Requiring needs no solver — it writes a floor and re-solves through the
  // wizard's own path — so the restored-character site offers it even though it
  // cannot price. If a site drops onRequire, its accept button silently vanishes.
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const calls = [...src.matchAll(/renderResults\(/g)].map((m) => m.index);
  assert.strictEqual(calls.length, 3, "the three known sites");
  for (const at of calls) {
    const region = src.slice(at, src.indexOf(");", at) + 2);
    assert.ok(/onRequire:\s*requireOutbidStat/.test(region),
      "each site must pass the accept handler");
  }
});

test("#345 U4: the accept handler writes the same field the Advanced input writes", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const fn = fnBody(src, "function requireOutbidStat(stat)", 4);
  assert.ok(/state\.targetFloors/.test(fn),
    "writes targetFloors — the field cleanBoundMap sanitizes and persist.js stores");
  assert.ok(/solve\(false\)/.test(fn), "and re-solves so the player sees the result");
  // persist.js must actually carry it, or the requirement dies on reload.
  const persist = fs.readFileSync(path.join(__dirname, "..", "web", "persist.js"), "utf-8");
  assert.ok(/"targetFloors"/.test(persist),
    "targetFloors must be a persisted field or an accepted trade is lost on reload");
});

// ---------------------------------------------------------------------------
// U5 (plan 2026-08-17-001, #345) — a required effect says so on its row.
// ---------------------------------------------------------------------------

test("#345 U5: a floored row reports required; an unfloored one does not", () => {
  const st = { priorities: ["Ghostly", "Deadly"], targetFloors: { Ghostly: 1 }, targetCaps: {} };
  assert.strictEqual(advancedRowModel("Ghostly", st, {}).required, true);
  assert.strictEqual(advancedRowModel("Deadly", st, {}).required, false);
});

test("#345 U5: required is derived from the floor, never stored separately", () => {
  // One representation. A second stored flag could disagree with the bound the
  // solve actually received, and the row would assert a constraint that is not real.
  const st = { priorities: ["Ghostly"], targetFloors: { Ghostly: 1 }, targetCaps: {} };
  assert.strictEqual(advancedRowModel("Ghostly", st, {}).required, true);
  delete st.targetFloors.Ghostly;
  assert.strictEqual(advancedRowModel("Ghostly", st, {}).required, false,
    "clearing the floor clears the marker with no second write");
});

test("#345 U5: a zero floor is not a requirement", () => {
  const st = { priorities: ["Ghostly"], targetFloors: { Ghostly: 0 }, targetCaps: {} };
  assert.strictEqual(advancedRowModel("Ghostly", st, {}).required, false,
    "min 0 constrains nothing and must not read as required");
});

test("#345 U5: the Utility container never reports required", () => {
  const S = require("../web/model.js").UTILITY_SENTINEL;
  const st = { priorities: [S], targetFloors: { [S]: 1 }, targetCaps: {} };
  const m = advancedRowModel(S, st, {});
  assert.strictEqual(m.suppressed, true, "the sentinel row renders no Advanced panel");
  assert.ok(!m.required, "and never claims a requirement — it is not a ranked stat");
});

test("#345 U5: the marker and the clear control are both on the row", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  assert.ok(/adv\.required \? ` <span class="wz-adv-req">/.test(src),
    "the summary carries Required as text, visible without opening Advanced");
  assert.ok(/wz-clear-req/.test(src), "and the row offers a way to clear it");
  assert.ok(/delete state\.targetFloors\[p\]/.test(src),
    "clearing deletes the floor itself, not a parallel flag");
});

// ---------------------------------------------------------------------------
// #348 (U6) — the pinned Utility container row and its curation panel.
// ---------------------------------------------------------------------------

test("#348 U6/KTD3: null follows the default roster, an array is the player's own", () => {
  const vocab = { presence: new Set(["Ghostly", "True Seeing", "Blurry"]), magnitude: new Set(),
    utilityOrder: ["Ghostly", "True Seeing"] };
  assert.deepStrictEqual(containerList({ utilityContainer: null }, vocab), ["Ghostly", "True Seeing"],
    "untouched follows the current default — a later roster revision reaches the player");
  assert.deepStrictEqual(containerList({ utilityContainer: ["Blurry"] }, vocab), ["Blurry"],
    "curated is frozen against roster changes — their list is theirs");
  assert.deepStrictEqual(containerList({ utilityContainer: [] }, vocab), [],
    "an EMPTY array is a real state, not a synonym for untouched");
});

test("#348 U6/R5: an add beyond the cap is refused with a stated reason", () => {
  const full = Array.from({ length: UTILITY_CONTAINER_CAP }, (_, i) => `Effect ${i}`);
  const res = containerEdit(full, "add", "One More");
  assert.strictEqual(res.ok, false, "refused");
  assert.deepStrictEqual(res.list, full, "and the list is untouched");
  assert.ok(res.message && /at most 28 effects/.test(res.message), "the cap is named");
  assert.ok(/strict order/.test(res.message), "and WHY it exists, not just that it does");
  // The cap is the encoding gate's number, not a UI choice. #349 raised it from
  // 20 to 28 after the gate measured exact agreement through 32 — 20 had only
  // ever been "the largest size anyone had measured".
  assert.strictEqual(UTILITY_CONTAINER_CAP, 28);
});

test("#348 U6/R4: reorder and remove work by position; a duplicate add is a no-op", () => {
  assert.deepStrictEqual(containerEdit(["a", "b", "c"], "up", 2).list, ["a", "c", "b"]);
  assert.deepStrictEqual(containerEdit(["a", "b", "c"], "down", 0).list, ["b", "a", "c"]);
  assert.deepStrictEqual(containerEdit(["a", "b", "c"], "remove", 1).list, ["a", "c"]);
  assert.strictEqual(containerEdit(["a"], "up", 0).ok, false, "no-op at the top");
  assert.strictEqual(containerEdit(["a"], "down", 0).ok, false, "no-op at the bottom");
  assert.strictEqual(containerEdit(["a"], "add", "a").ok, false, "a duplicate never doubles a position");
});

test("#348 U6/KTD9: search spans every presence effect; empty search suggests the defaults", () => {
  const vocab = {
    presence: new Set(["Ghostly", "True Seeing", "Blurry", "Deathblock", "Seeker"]),
    magnitude: new Set(["Seeker"]),                    // has a magnitude -> not a presence toggle
    utilityOrder: ["Ghostly", "True Seeing"],
  };
  assert.deepStrictEqual(containerAddable(vocab, [], "", 12), ["Ghostly", "True Seeing"],
    "no query -> the declared defaults, in declared order");
  assert.deepStrictEqual(containerAddable(vocab, ["Ghostly"], "", 12), ["True Seeing"],
    "what the container already holds is never offered again");
  const hits = containerAddable(vocab, [], "bl", 12);
  assert.ok(hits.includes("Blurry") && hits.includes("Deathblock"),
    "a query reaches the whole presence population, not just the defaults");
  assert.ok(!containerAddable(vocab, [], "seek", 12).includes("Seeker"),
    "a name with a magnitude is rankable on its own and is not a container effect");
});

test("#348 U6/R3/KTD10: the collapsed summary distinguishes empty from removed", () => {
  assert.ok(/Empty/.test(containerSummary([])), "an empty container says so");
  assert.ok(/remove this row entirely/.test(containerSummary([])),
    "and points at the different action that means 'no utility at all'");
  assert.strictEqual(containerSummary(["A", "B"]), "A, B", "short lists show in full");
  assert.strictEqual(containerSummary(["A", "B", "C", "D"]), "A, B, C +1 more",
    "long lists still show what leads, so the panel is not the only way to see it");
});

// ---------------------------------------------------------------------------
// #348 (U7) — the second-generation heal. Three generations of saved character
// must be distinguishable, and each must heal exactly once.
// ---------------------------------------------------------------------------

const SENT_U7 = "Utility effects";

test("#348 U7/R13/AE6: a mid-list tier is pinned to the bottom and the player is told", () => {
  const saved = ["Strength", "Constitution", SENT_U7, "Dodge"];
  const h = healUtilityContainer(saved, false);       // tier-aware, pre-container
  assert.deepStrictEqual(h.priorities, ["Strength", "Constitution", "Dodge", SENT_U7],
    "the row moves to the bottom, and the ranked stats keep their order");
  assert.strictEqual(h.moved, true);
  assert.ok(h.message, "a notice fires");
  assert.ok(/moved there from where you had it/.test(h.message), "it names the move");
  assert.ok(/default set of nice-to-have effects/.test(h.message), "and the seeding");
  assert.ok(/unchanged until you re-solve/.test(h.message),
    "and that the saved loadout has not changed — without this the notice reads as 'your build changed'");
});

test("#348 U7/R12/AE6: a post-container save restores verbatim and never re-heals", () => {
  const saved = ["Strength", SENT_U7, "Dodge"];       // deliberately mid-list
  const h = healUtilityContainer(saved, true);        // container-aware
  assert.deepStrictEqual(h.priorities, saved, "a marked record is never rearranged");
  assert.strictEqual(h.message, null, "and never re-notified");
});

test("#348 U7: a tier already at the bottom is seeded and told, without claiming it moved", () => {
  const h = healUtilityContainer(["Strength", SENT_U7], false);
  assert.strictEqual(h.moved, false);
  assert.ok(h.message && !/moved there/.test(h.message),
    "the notice must not assert a move that did not happen");
  assert.ok(/pinned container/.test(h.message), "but still explains what the row became");
});

test("#348 U7: a player who removed the row keeps it removed, with nothing to say", () => {
  const h = healUtilityContainer(["Strength", "Dodge"], false);
  assert.deepStrictEqual(h.priorities, ["Strength", "Dodge"], "removal is a decision, not damage");
  assert.strictEqual(h.message, null, "and there is nothing to tell them about");
});


test("#348 U6/R5: the empty-suggestion copy answers the dead end the player is in", () => {
  // Found by opening the panel in a browser, not by reading the code: the original
  // copy ("Every default effect is already in your container") was true, useless,
  // and left both the cap and the other ~800 addable effects unexplained.
  // #349 — the default roster (25) is now BELOW the cap (28), so an untouched
  // panel no longer opens full. This test drives the at-cap state explicitly
  // rather than relying on the two numbers coinciding, which is why it still
  // covers the branch after the widening.
  const full = Array.from({ length: UTILITY_CONTAINER_CAP }, (_, i) => `E${i}`);
  const atCap = containerAddHint(full, "", false);
  assert.ok(/full \(28\/28\)/.test(atCap), "names the cap");
  assert.ok(/Remove an effect/.test(atCap), "and the action that resolves it");
  assert.ok(/order is what decides/.test(atCap), "and points at the thing that still helps them");

  const room = containerAddHint(["E0"], "", false);
  assert.ok(/Search to add any other/.test(room), "with room, invite the search that reaches the rest");
  assert.ok(!/full/.test(room), "and do not imply a cap that is not binding");

  assert.ok(/No on\/off effect matches/.test(containerAddHint(["E0"], "zzzz", false)),
    "a failed search says so plainly");
  assert.strictEqual(containerAddHint(["E0"], "", true), null,
    "when there ARE suggestions, no hint at all");
});


// --- #404: the companion hint reaches the picker ----------------------------
//
// dataset.test.js owns the hint's own rules. This owns the WIRING: the resolver
// must carry it out on a successful plain add, or the sentence exists and no
// player ever sees it.

// #876 — the #404 companion hint is retired: `Spell Critical Damage` now expands
// into the ten Intensities (U81.4), so ranking one is credited the Solar Gem
// directly and there is no second stat to point at. The add path's hint plumbing
// stays (COMPANION_STATS is empty, not removed); these assert what replaced it.
test("#876: adding an Intensity succeeds and carries no companion hint", () => {
  const vocab = buildPickerVocabulary(realData);
  const out = resolvePriorityAdd("Void Intensity", vocab, ["Constitution"]);
  assert.strictEqual(out.ok, true);
  assert.deepStrictEqual(out.priorities, ["Constitution", "Void Intensity"], "the add still happens");
  assert.ok(!("companionHint" in out), "no companion left to suggest");
});
test("#876: typing the retired name is redirected to the ten Intensities", () => {
  // The name now expands away, so the add path refuses it and names the stats
  // that carry it — the same treatment as Potency or Spell Focus Mastery.
  const vocab = buildPickerVocabulary(realData);
  const out = resolvePriorityAdd("Spell Critical Damage", vocab, ["Void Intensity"]);
  assert.strictEqual(out.ok, false);
  assert.deepStrictEqual(out.priorities, ["Void Intensity"], "the list is unchanged");
  assert.ok(/shorthand for Fire Intensity/.test(out.message) && /Sonic Intensity/.test(out.message),
    "and the message names the Intensities");
});
test("#404: an ordinary add carries no hint field at all", () => {
  const vocab = buildPickerVocabulary(realData);
  const out = resolvePriorityAdd("Constitution", vocab, []);
  assert.strictEqual(out.ok, true);
  assert.ok(!("companionHint" in out), "absent, not an empty string — callers test truthiness");
});

test("#746: a successful add carries the family hint, with counts from the vocab", () => {
  // The reported dead end: ranking `Ethereal` pins the player to the ML 8
  // Wraithborn Emerald, because its ML 30 upgrade carries `Ghostly` instead — a
  // different name, so the name they ranked excludes the better item.
  const vocab = buildPickerVocabulary(realData);
  const out = resolvePriorityAdd("Ethereal", vocab, ["Constitution"]);
  assert.strictEqual(out.ok, true);
  assert.deepStrictEqual(out.priorities, ["Constitution", "Ethereal"], "the add still happens");
  assert.ok(out.familyHint, "the hint rides out with it");
  assert.ok(/Ghostly/.test(out.familyHint), "and names the sibling they could not see");
  assert.ok(/Ghostly \(\d+ items\)/.test(out.familyHint),
    "with a real count from the vocabulary, not a hardcoded one");
});

test("#746: the family hint is computed against the POST-add list", () => {
  // Same rule as the companion hint above: adding a second member must not then
  // recite the family back. Computing against the pre-add list would.
  //
  // The positive control is load-bearing, not decoration. Without it this test is
  // a bare "no hint here", which passes on a tree that produces no hints at all —
  // it would have covered none of this change. Pairing the two makes the assertion
  // about the SILENCE being conditional.
  const vocab = buildPickerVocabulary(realData);
  const fresh = resolvePriorityAdd("Ghostly", vocab, ["Constitution"]);
  assert.ok(fresh.familyHint, "control: the same add DOES hint when no sibling is ranked");

  const out = resolvePriorityAdd("Ghostly", vocab, ["Ethereal"]);
  assert.strictEqual(out.ok, true);
  assert.ok(!out.familyHint, "no hint once a sibling is already ranked");
});

test("#746: an ordinary add carries no family hint field at all", () => {
  const vocab = buildPickerVocabulary(realData);
  const out = resolvePriorityAdd("Constitution", vocab, []);
  assert.ok(!("familyHint" in out), "absent, not an empty string — callers test truthiness");
});

test("#746: the two advisory channels are independent fields", () => {
  // They answer different questions and the render site joins them. Collapsing
  // either into the other would hide whichever fired second. #876 retired the only
  // companion, so the Intensity case now carries NEITHER field.
  const vocab = buildPickerVocabulary(realData);
  const fam = resolvePriorityAdd("Ethereal", vocab, []);
  const comp = resolvePriorityAdd("Void Intensity", vocab, []);
  assert.ok(fam.familyHint && !fam.companionHint, "a family member carries only the family hint");
  assert.ok(!comp.companionHint && !comp.familyHint, "an Intensity carries neither hint");
});

// --- #359: owned-augment mode ----------------------------------------------
//
// The augment half of inventory mode. Base items were always restricted to the
// export; augments came from the full catalog. Restricting them STRICTLY to the
// export would cut 1063 augments to ~123 and delete gear nobody farms, so the
// pool is `owned UNION acquirable` — acquirable being the wiki's
// Common/Uncommon/Rare rarity classes, stamped at build time.

const ownedState = (over) => Object.assign(baseState(), {
  pool: "owned", ownedNames: new Set(["My Ring", "Essence of The Masque"]),
}, over || {});

// A stand-in catalog: one owned item, one unowned item, and three augments —
// one owned, one acquirable, one neither.
const OA_ITEMS = [
  { variant_id: "My Ring", source_item: "My Ring", category: "item", slot: "Ring" },
  { variant_id: "Not Mine", source_item: "Not Mine", category: "item", slot: "Ring" },
  { variant_id: "Essence of The Masque", source_item: "Essence of The Masque", category: "augment" },
  { variant_id: "Diamond of Constitution +12", source_item: "Diamond of Constitution +12",
    category: "augment", acquirable: true },
  { variant_id: "Crystallized Unicorn Tear", source_item: "Crystallized Unicorn Tear", category: "augment" },
];

/** Mirrors wizard.js candidateItems() — the filter under test is pure set logic,
 *  and the wizard's own copy closes over `state`/`dataset` inside the IIFE. */
function candidates(state, items) {
  if (state.pool === "owned" && state.ownedNames) {
    return items.filter((v) => (v.category === "augment"
      ? (!state.ownedAugments || v.acquirable === true
         || state.ownedNames.has(v.source_item || v.variant_id))
      : state.ownedNames.has(v.source_item || v.variant_id)));
  }
  return items;
}

test("#359: with the toggle OFF, owned mode is unchanged — every augment stays", () => {
  const out = candidates(ownedState({ ownedAugments: false }), OA_ITEMS).map((v) => v.variant_id);
  assert.deepStrictEqual(out.sort(), [
    "Crystallized Unicorn Tear", "Diamond of Constitution +12",
    "Essence of The Masque", "My Ring",
  ].sort(), "base items restricted, augment pool untouched");
});

test("#359: with the toggle ON, augments narrow to owned UNION acquirable", () => {
  const out = candidates(ownedState({ ownedAugments: true }), OA_ITEMS).map((v) => v.variant_id);
  assert.ok(out.includes("Essence of The Masque"), "a NAMED augment the player owns is kept");
  assert.ok(out.includes("Diamond of Constitution +12"), "an acquirable augment is kept even unowned");
  assert.ok(!out.includes("Crystallized Unicorn Tear"),
    "a named augment the player does NOT own is dropped — the whole point");
  assert.ok(!out.includes("Not Mine"), "base items stay restricted");
});

test("#359: the toggle does nothing outside owned mode", () => {
  const all = candidates(Object.assign(baseState(), { pool: "all", ownedAugments: true }), OA_ITEMS);
  assert.strictEqual(all.length, OA_ITEMS.length, "full-catalog mode is never filtered");
});

test("#359: acquirable is strict-true, never a truthy accident", () => {
  // A stale build could leave the field absent; `acquirable: "yes"` or `1` must
  // not slip an unowned named augment through.
  const odd = [{ variant_id: "Odd", source_item: "Odd", category: "augment", acquirable: "yes" }];
  const out = candidates(ownedState({ ownedAugments: true }), odd);
  assert.deepStrictEqual(out, [], "only a real boolean true admits an unowned augment");
});


// ---- #88 U5 — restoring overrides at the load boundary (R20/R21/R23) --------
// The load path ALWAYS assigns, because `state` outlives a character: an override
// left over from the previous one would otherwise silently retype this build's
// gear. The sanitization is the blocklist precedent — a hand-edited backup can
// carry entries no reader can use, and they would re-persist on every save.
const { restoreOverrides, OVERRIDE_LIMIT } = require("../web/wizard.js");

test("#88 U5 (R21/AE10): a pre-feature save restores an empty override list", () => {
  assert.deepStrictEqual(restoreOverrides({ ml: 34 }), [], "absent reads as none");
  assert.deepStrictEqual(restoreOverrides({ overrides: null }), []);
  assert.deepStrictEqual(restoreOverrides({}), []);
  assert.deepStrictEqual(restoreOverrides(null), [], "a record with no inputs at all");
});

test("#88 U5 (R20/R22): a saved override restores with its recorded type intact", () => {
  const o = { variant_id: "Aberrant Robe", name: "Armor Class", from: "Armor",
              value: "5", to: "Enhancement", note: "seen in game" };
  const got = restoreOverrides({ overrides: [o] });
  assert.deepStrictEqual(got, [o]);
  assert.notStrictEqual(got[0], o, "restored entries are copies — the record is not aliased into state");
});

test("#88 U5: malformed entries are dropped at the load boundary, not re-persisted", () => {
  const good = { variant_id: "Aberrant Robe", name: "Armor Class", from: "Armor",
                 value: "5", to: "Enhancement" };
  const got = restoreOverrides({ overrides: [
    good,
    null, "a string", 7,
    { name: "Armor Class", from: "Armor", to: "Enhancement", value: "5" },   // no target
    { variant_id: "X", from: "Armor", to: "Enhancement", value: "5" },       // no affix name
    { variant_id: "X", name: "Armor Class", to: "Enhancement", value: "5" }, // no recorded type
    { variant_id: "X", name: "Armor Class", from: "Armor", value: "5" },     // no replacement
  ] });
  assert.deepStrictEqual(got, [good], "only the well-formed entry survives");
});

test("#88 U6 (R8): a pool-keyed override is well-formed without a variant_id", () => {
  const crafted = { pool_key: "seal||heroic||Constitution||Enhancement||6",
                    name: "Constitution", from: "Enhancement", value: "6", to: "Quality" };
  assert.deepStrictEqual(restoreOverrides({ overrides: [crafted] }), [crafted],
    "crafted options live outside item variants and are addressed by pool key");
});


// ---- #88 U7 (R25/R27/R28) — the load-time lifecycle disclosure --------------
// A refresh can move, adopt, or retire the type an override was written against.
// Whichever happened, the player is told on the load that detects it — a saved
// character quietly changing what it solves is the defect this prevents.
const { overrideLoadMessage } = require("../web/wizard.js");
const _ov = (name, extra) => Object.assign(
  { variant_id: "Aberrant Robe", name, from: "Armor", value: "5", to: "Enhancement" }, extra || {});

test("#88 U7 (AE7): an all-active list discloses nothing", () => {
  assert.strictEqual(overrideLoadMessage([
    { override: _ov("Armor Class"), state: "active", reason: null, now: null },
  ]), null, "no prompt when nothing changed");
  assert.strictEqual(overrideLoadMessage([]), null);
  assert.strictEqual(overrideLoadMessage(null), null);
});

test("#88 U7 (AE4/R27): drift names the affix and the type it moved to", () => {
  const msg = overrideLoadMessage([
    { override: _ov("Armor Class"), state: "suspended", reason: "drift", now: "Profane" },
  ]);
  assert.ok(/Armor Class/.test(msg), "the affix is named");
  assert.ok(/Armor/.test(msg) && /Profane/.test(msg), "both the recorded and the current type");
  assert.ok(/suspended/i.test(msg), "and its state");
});

test("#88 U7 (AE5/R25): satisfaction is disclosed and says the override is kept", () => {
  const msg = overrideLoadMessage([
    { override: _ov("Armor Class"), state: "satisfied", reason: null, now: null },
  ]);
  assert.ok(/Enhancement/.test(msg), "the type upstream adopted");
  assert.ok(/kept|retained/i.test(msg), "R26 — it is retained, not deleted");
});

test("#88 U7 (R28): a retired target is disclosed with its reason", () => {
  const msg = overrideLoadMessage([
    { override: _ov("Armor Class"), state: "suspended", reason: "retired-target", now: null },
  ]);
  assert.ok(/no longer/i.test(msg) && /Armor Class/.test(msg));
});

test("#88 U7: a crafted override is named by its pool key, not a missing item name", () => {
  const msg = overrideLoadMessage([
    { override: { pool_key: "seal||Gloom||equipment/accessories||Charisma||Insight||7",
                  name: "Charisma", from: "Insight", to: "Quality", value: "7" },
      state: "suspended", reason: "drift", now: "Sacred" },
  ]);
  assert.ok(/Charisma/.test(msg));
  assert.ok(!/undefined/.test(msg), "a pool-keyed override has no variant_id to print");
});

test("#88 U7: one line per changed override, and only the changed ones", () => {
  const msg = overrideLoadMessage([
    { override: _ov("Armor Class"), state: "active", reason: null, now: null },
    { override: _ov("Fortitude Save"), state: "suspended", reason: "drift", now: "Profane" },
    { override: _ov("Dodge"), state: "satisfied", reason: null, now: null },
  ]);
  assert.ok(!/Armor Class/.test(msg), "an active override is not news");
  assert.ok(/Fortitude Save/.test(msg) && /Dodge/.test(msg));
});


// ---- #88 U8 (R30) — the stale banner's reason -------------------------------
const { staleNote } = require("../web/wizard.js");
const _applied = (to) => [{ variant_id: "X", name: "Armor Class", from: "Armor", to, count: 1 }];

test("#88 U8 (R30): a build solved under the overrides in force now is not stale", () => {
  const run = { query: { overrides: _applied("Enhancement") } };
  assert.strictEqual(staleNote({ lastRun: run, overrideApplied: _applied("Enhancement") }), null);
});

test("#88 U8 (AE22/R30): creating or deleting an override marks the shown result stale", () => {
  const run = { query: { overrides: [] } };
  const created = staleNote({ lastRun: run, overrideApplied: _applied("Enhancement") });
  assert.ok(/different set of bonus-type corrections/.test(created));
  const deleted = staleNote({ lastRun: { query: { overrides: _applied("Enhancement") } }, overrideApplied: [] });
  assert.ok(/different set of bonus-type corrections/.test(deleted));
});

test("#88 U8 (AE9): a restored result whose override has since suspended is stale, not re-solved", () => {
  // The suspended override never reaches today's APPLIED list, so the sets differ.
  const run = { query: { overrides: _applied("Enhancement") } };
  const note = staleNote({ lastRun: run, overrideApplied: [], loadedStale: false });
  assert.ok(note, "the player is told");
  assert.ok(/corrections/.test(note), "…and told which of the two causes it is");
});

test("#88 U8: the catalog-age cause still reports itself when overrides are unchanged", () => {
  const run = { query: { overrides: [] } };
  assert.ok(/predates the current gear catalog/.test(
    staleNote({ lastRun: run, overrideApplied: [], loadedStale: true })));
});

test("#88 U8: with no solved build on screen there is nothing to call stale", () => {
  assert.strictEqual(staleNote({ lastRun: null, overrideApplied: _applied("Enhancement") }), null);
  assert.strictEqual(staleNote({}), null);
  assert.strictEqual(staleNote(null), null);
});


// ---- review #9 — an imported override list is bounded at the load boundary ---
// A backup file is user-supplied and shareable, and backup.js's size cap admits
// tens of thousands of override rows. Both load-path consumers do work per row,
// so an unbounded list is a synchronous main-thread block on every load of that
// character — and it re-persists, so it happens again next time.
test("#88 review #9: the restored override list is capped", () => {
  const one = (i) => ({ variant_id: `Item ${i}`, name: "Armor Class", from: "Armor",
                        value: "5", to: "Enhancement" });
  const huge = Array.from({ length: 5000 }, (_, i) => one(i));
  const got = restoreOverrides({ overrides: huge });
  assert.ok(got.length < huge.length, "the list is bounded");
  assert.strictEqual(got.length, OVERRIDE_LIMIT, "…at the declared cap");
  assert.deepStrictEqual(got[0], one(0), "and it keeps the FIRST entries, not an arbitrary slice");
});

test("#88 review #9: an ordinary list is untouched by the cap", () => {
  const list = [{ variant_id: "X", name: "Armor Class", from: "Armor", value: "5", to: "Enhancement" }];
  assert.deepStrictEqual(restoreOverrides({ overrides: list }), list);
});


// ---- #88 U10/U11 — the list transformations behind the surfaces -------------
// Kept pure and exported, like every other wizard helper, so the semantics are
// tested directly rather than through the render path. The DOM wrappers do two
// things only: assign the result to state, and re-apply the overlay.
const { addOverrideTo, removeOverrideAt, reconfirmOverrideAt } = require("../web/wizard.js");
const _k = (name, from) => ({ variant_id: "Aberrant Robe", name, from, value: "5" });

test("#88 U10: adding an override appends it with its replacement and note", () => {
  const r = addOverrideTo([], _k("Armor Class", "Armor"), "Enhancement", "seen in game");
  assert.ok(r.ok);
  assert.deepStrictEqual(r.list, [{ variant_id: "Aberrant Robe", name: "Armor Class",
    from: "Armor", value: "5", to: "Enhancement", note: "seen in game" }]);
});

test("#88 U10: a second override on the same affix REPLACES the first, never duplicates", () => {
  const first = addOverrideTo([], _k("Armor Class", "Armor"), "Enhancement", "").list;
  const second = addOverrideTo(first, _k("Armor Class", "Armor"), "Sacred", "changed my mind");
  assert.strictEqual(second.list.length, 1, "one affix, one correction");
  assert.strictEqual(second.list[0].to, "Sacred");
  assert.strictEqual(second.list[0].note, "changed my mind");
});

test("#88 U10: a malformed or reserved replacement is refused rather than stored", () => {
  assert.ok(!addOverrideTo([], _k("Armor Class", "Armor"), "Bool", "").ok, "reserved token");
  assert.ok(!addOverrideTo([], _k("Armor Class", "Armor"), "", "").ok, "empty replacement");
  assert.ok(!addOverrideTo([], { variant_id: "X" }, "Sacred", "").ok, "incomplete identity");
});

test("#88 U10 (review #9): the ceiling is enforced at the creation surface too", () => {
  const full = Array.from({ length: OVERRIDE_LIMIT }, (_, i) => ({
    variant_id: `Item ${i}`, name: "Armor Class", from: "Armor", value: "5", to: "Enhancement" }));
  const r = addOverrideTo(full, _k("Armor Class", "Armor"), "Sacred", "");
  assert.ok(!r.ok, "refused rather than silently dropped later");
  assert.strictEqual(r.error, "limit");
  assert.strictEqual(r.list.length, OVERRIDE_LIMIT, "and the list is unchanged");
});

test("#88 U11: deleting returns a new list without that entry", () => {
  const list = [{ variant_id: "A", name: "n", from: "f", value: "1", to: "t" },
                { variant_id: "B", name: "n", from: "f", value: "1", to: "t" }];
  const got = removeOverrideAt(list, 0);
  assert.deepStrictEqual(got.map((o) => o.variant_id), ["B"]);
  assert.strictEqual(list.length, 2, "the input list is not mutated");
  assert.deepStrictEqual(removeOverrideAt(list, 9), list, "an out-of-range index is a no-op");
});

test("#88 U11 (KTD9/R35): re-confirm re-anchors the recorded type and keeps identity", () => {
  const list = [{ variant_id: "Aberrant Robe", name: "Armor Class", from: "Armor",
                  value: "5", to: "Enhancement", note: "why I said so" }];
  const r = reconfirmOverrideAt(list, 0, "Profane");
  assert.ok(r.ok);
  assert.strictEqual(r.list[0].from, "Profane", "anchored to what upstream now says");
  assert.strictEqual(r.list[0].to, "Enhancement", "the player's claim is unchanged");
  assert.strictEqual(r.list[0].note, "why I said so", "and the note survives — this is not a replacement");
});

test("#88 U11: re-confirm needs a type to anchor to", () => {
  const list = [{ variant_id: "A", name: "n", from: "f", value: "1", to: "t" }];
  assert.ok(!reconfirmOverrideAt(list, 0, null).ok, "a retired target has nothing to confirm against");
  assert.ok(!reconfirmOverrideAt(list, 9, "Profane").ok, "out of range");
  assert.ok(!reconfirmOverrideAt(list, 0, "t").ok,
    "anchoring the recorded type onto the player's own replacement would make it satisfied-by-construction");
});


// #88 U10 (AE19/R31/R32) — BOTH creation surfaces exist and reach the same
// builder. The plan names two on purpose: the results card is where a wrong
// total is noticed, and Browse is the only one that reaches an item the current
// loadout does not contain. A surface that quietly stopped rendering its control
// would leave the other still working, so neither can vouch for the other.
test("#88 U10 (AE19): both creation surfaces are wired, to one shared builder", () => {
  const fs = require("fs"); const path = require("path");
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", "web", f), "utf-8");
  const results = read("results.js"), browse = read("browse.js"), wiz = read("wizard.js");

  assert.ok(/data-act="override"/.test(results), "the results card offers the control (R31)");
  assert.ok(/act\.dataset\.act === "override"/.test(wiz), "…and the wizard acts on it");
  assert.ok(/data-correct=/.test(browse), "Browse offers the control (R32)");
  // #426 — the handler gained a third parameter. An item row is resolvable from
  // its id against the catalog; a synthesized crafted row is not, so Browse hands
  // back the row itself and the provenance stamped on it is what reaches the pool.
  assert.ok(/onOverride:\s*\(variantId, host, row\)/.test(wiz), "…and the wizard supplies its handler");
  assert.ok(/poolPickerEntriesFor\(/.test(wiz), "…which routes a crafted row to the pool picker");

  // One builder, one predicate. Neither surface may compute its own entry list:
  // two surfaces disagreeing about what is overridable is indistinguishable, from
  // the player's side, from the catalog being inconsistent.
  assert.ok(/O\.pickerEntries\(/.test(wiz), "the picker renders from Overrides.pickerEntries");
  for (const [name, src] of [["results.js", results], ["browse.js", browse]]) {
    assert.ok(!/pickerEntries|eligibleAffixes|isEligible/.test(src),
      `${name} must not keep its own copy of the eligibility predicate`);
  }
});

// #88 U10 (R33/AE17) — the picker names the three causes of a wrong recorded
// type, and says to check the wiki first. This is the only place the player
// learns the difference between a defect worth reporting for everyone and a
// disagreement only they can hold, and it is the difference the whole correction
// report depends on being understood.
test("#88 U10 (R33): the creation surface names the three causes and the wiki check", () => {
  const fs = require("fs"); const path = require("path");
  const wiz = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const lead = (wiz.match(/pd-override-lead[\s\S]{0,600}?<\/p>/) || [""])[0];
  assert.ok(lead, "the picker renders a lead paragraph");
  assert.ok(/catalog copied it wrong/i.test(lead), "cause 1: our catalog is wrong");
  assert.ok(/wiki itself is\s*\n?\s*wrong/i.test(lead), "cause 2: the wiki is wrong");
  assert.ok(/game changed/i.test(lead), "cause 3: the game moved and neither caught up");
  assert.ok(/Check the wiki page first/i.test(lead),
    "…and the step that tells the three apart");
});


// ---- review fixes: the override creation surfaces ---------------------------

// findOverrideFor is the lookup createOverride uses to hand the freshly-made
// override to the report. It was written inline as
//   o.variant_id === key.variant_id || o.pool_key === key.pool_key
// which collapses on two ITEM overrides: neither carries a pool_key, so
// `undefined === undefined` satisfies the second clause and any override
// sharing the affix name and recorded type matches — from a different item.
const { findOverrideFor } = require("../web/wizard.js");

test("review: findOverrideFor does not match a different item on undefined pool_key", () => {
  const a = { variant_id: "Aberrant Robe", name: "Armor Class", from: "Armor", value: "5", to: "Enhancement" };
  const b = { variant_id: "Cloak of Night", name: "Armor Class", from: "Armor", value: "5", to: "Sacred" };
  const list = [a, b];
  assert.strictEqual(findOverrideFor(list, b), b, "the second item's override, not the first");
  assert.strictEqual(findOverrideFor(list, a), a);
});

test("review: findOverrideFor matches a pool-keyed override on its key", () => {
  const p = { pool_key: "seal||Gloom||equipment/accessories||Charisma||Insight||7",
              name: "Charisma", from: "Insight", value: "7", to: "Quality" };
  const q = { pool_key: "seal||Gloom||equipment/accessories||Charisma||Quality||3",
              name: "Charisma", from: "Quality", value: "3", to: "Insight" };
  assert.strictEqual(findOverrideFor([p, q], q), q);
});

test("review: findOverrideFor returns null when nothing matches", () => {
  assert.strictEqual(findOverrideFor([], { variant_id: "X", name: "n", from: "f", value: "1" }), null);
  assert.strictEqual(findOverrideFor(null, { variant_id: "X", name: "n", from: "f", value: "1" }), null);
});

// The picker resolves a variant id against dataset.items. Browse's table also
// carries 472 CRAFTED rows whose synthetic ids resolve to nothing there, and the
// control was rendered on every row — so pressing it on a crafted row said
// "nothing here can be corrected", which is false: those rows carry eligible
// affixes, addressed by pool key rather than variant id.
test("review: Browse offers the correction control only on rows the picker can serve", () => {
  const fs = require("fs"); const path = require("path");
  const browse = fs.readFileSync(path.join(__dirname, "..", "web", "browse.js"), "utf-8");
  assert.ok(/hooks\.canOverride/.test(browse),
    "browse.js gates the control on a host-supplied predicate");
  assert.ok(!/data-correct="\$\{esc\(v\.variant_id\)\}"[^`]*`;\s*$/m.test(browse)
    || /canOverride\(v\)/.test(browse),
    "…and the predicate is consulted per row, not assumed");
  const wiz = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  assert.ok(/canOverride:\s*\(v\)/.test(wiz), "the wizard supplies that predicate");
});

// ---------------------------------------------------------------------------
// #428 U1/U2 (R25-R31) — repository references off the UI, and the footer's
// build stamp promoted to a labelled first position.
//
// These are SOURCE-TEXT guards for the same reason as the wiring guards above:
// the step bodies are template literals inside the browser-only block, so no
// unit test can observe what they render. A count removed from one template and
// left in another is exactly the drift a per-template sweep catches.
// ---------------------------------------------------------------------------

// The source text of one wizard step template, sliced from its declaration to
// the next top-level `function` at the same indent. Used by the count sweep so
// the assertion names the offending step rather than "somewhere in wizard.js".
function stepSource(name) {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf(`function ${name}() {`);
  assert.ok(at >= 0, `wizard.js declares ${name}`);
  const end = src.indexOf("\n    function ", at + 1);
  return src.slice(at, end < 0 ? src.length : end);
}

test("#428 (AE8): no wizard step template quotes a dataset-derived count", () => {
  for (const step of ["stepIntro", "stepCharacter", "stepPool", "stepPriorities", "stepResults"]) {
    const body = stepSource(step);
    assert.ok(!/dataset\.items\b[\s\S]{0,20}\.length/.test(body),
      `${step} must not interpolate the catalog size`);
    assert.ok(!/\bitem_count\b/.test(body),
      `${step} must not interpolate the dataset's item_count`);
    assert.ok(!/\.toLocaleString\(\)\s*\}\s*indexed/.test(body),
      `${step} must not render an "N indexed" count`);
  }
});

test("#428 (AE8): the intro's opening copy carries no digit-grouped count", () => {
  const intro = stepSource("stepIntro");
  // The lead paragraph is what a player reads first (R26). A count reaches it
  // only through an interpolation or a hardcoded numeral; both are refused.
  assert.ok(!/\d{1,3},\d{3}/.test(intro), "no literal thousands-separated number in the intro");
  assert.ok(!/\$\{n\b/.test(intro), "the removed count variable must not survive");
});

test("#428 (AE8): the footer carries no item count, and app.js writes none", () => {
  const fs = require("fs"); const path = require("path");
  const html = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf-8");
  assert.ok(!/id="dataset-info"/.test(html), "the footer's count host is gone");
  const app = fs.readFileSync(path.join(__dirname, "..", "web", "app.js"), "utf-8");
  assert.ok(!/dataset-info/.test(app), "…and nothing writes to it");
  assert.ok(!/item_count\s*\?\?/.test(app), "…including the item_count fallback that fed it");
});

test("#428 (AE9): per-result coverage disclosure survives — it describes the solve", () => {
  // R27's carve-out. coverageNote is dataset-SCOPED but result-facing: it states
  // what the solve searched, which is the one place a number is about the answer
  // rather than about the repository.
  const R = require("../web/results.js");
  const note = R.coverageNote({ metadata: { color_coverage: { augments_placeable: 42 } } });
  assert.ok(note && /Optimized:/.test(note), "the disclosure still renders");
  assert.ok(/42 placeable/.test(note), "…with its per-solve counts intact");
});

test("#428 (AE10): the footer puts a labelled build stamp before attribution", () => {
  const fs = require("fs"); const path = require("path");
  const html = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf-8");
  const foot = srcBetween(html, "<footer", "</footer>", "footer");
  assert.ok(foot, "index.html has a footer");
  const build = foot.indexOf('id="build-info"');
  const attrib = foot.indexOf("ddowiki.com");
  assert.ok(build >= 0 && attrib >= 0, "both the build stamp and attribution are in the footer");
  assert.ok(build < attrib, "the build stamp comes first (R29 — a fixed, findable position)");
  assert.ok(/class="build-label"/.test(foot), "the stamp carries a visible 'Build' label (R28)");
  assert.ok(/>Build</.test(foot), "…and the label reads 'Build'");
});

test("#428 (R30): footer attribution keeps both credits and both links", () => {
  const fs = require("fs"); const path = require("path");
  const html = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf-8");
  const foot = srcBetween(html, "<footer", "</footer>", "footer");
  assert.ok(/https:\/\/ddowiki\.com/.test(foot), "the DDO Wiki link survives");
  assert.ok(/illusionistpm\/ddo-gear-planner/.test(foot), "the Gear Planner link survives");
  assert.ok(/illusionistpm/.test(foot), "…and its author is still credited");
});

test("#428 (R28): the build value renders monospaced so successive stamps align", () => {
  const fs = require("fs"); const path = require("path");
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const at = css.indexOf(".build-info");
  assert.ok(at >= 0, "styles.css styles .build-info");
  const rule = css.slice(at, endAfter(css, "}", at));
  assert.ok(/font-family:[^;]*mono/i.test(rule), ".build-info renders in a monospaced face");
});

test("#428 (R31): the footer reads as distinct elements, not one run-on line", () => {
  const fs = require("fs"); const path = require("path");
  const html = fs.readFileSync(path.join(__dirname, "..", "web", "index.html"), "utf-8");
  // #450 — anchored, and proven to span the real footer before the negative runs.
  const footAt = html.indexOf("<footer");
  assert.ok(footAt >= 0, "index.html has a footer");
  const foot = html.slice(footAt, html.indexOf("</footer>", footAt));
  assert.ok(/class="footer-build"/.test(foot), "and the slice really spans it");
  assert.ok(!/<span>\s*·/.test(foot), "no leading separator dot joining spans into a sentence");
  const app = fs.readFileSync(path.join(__dirname, "..", "web", "app.js"), "utf-8");
  assert.ok(!/textContent\s*=\s*`\s*·\s*Build/.test(app),
    "app.js must not prefix the stamp with a run-on separator");
});

// ---------------------------------------------------------------------------
// #428 U3 (R13/R14/R17/R20/R21) — the save rail. Save, Load, Delete and the
// build's name are reachable from EVERY step, so the rail cannot live inside a
// step template (KTD4). Its model is pure so the rail's contents are testable
// without a DOM; the placement itself is a source-text guard.
// ---------------------------------------------------------------------------

test("#428 U3: railModel reports an empty state when nothing is saved or loaded", () => {
  const m = railModel({ characterName: "", loadedName: "" }, []);
  assert.strictEqual(m.loaded, false);
  assert.strictEqual(m.loadedName, "");
  assert.deepStrictEqual(m.saved, []);
  assert.strictEqual(m.empty, true);
});

test("#428 U3 (AE7): with two builds saved, loading the second shows the second name", () => {
  const saved = [{ name: "Sook — Reaper" }, { name: "Pagos — Fighter" }];
  const m = railModel({ characterName: "Pagos — Fighter", loadedName: "Pagos — Fighter" }, saved);
  assert.strictEqual(m.loaded, true);
  assert.strictEqual(m.loadedName, "Pagos — Fighter", "R20 — the loaded name is visible while editing it");
  assert.deepStrictEqual(m.saved, ["Sook — Reaper", "Pagos — Fighter"]);
});

test("#428 U3 (R21): deleting the loaded build returns the rail to its empty state", () => {
  const before = railModel({ characterName: "Sook", loadedName: "Sook" }, [{ name: "Sook" }]);
  assert.strictEqual(before.loaded, true);
  // The store is the authority: `loaded` is DERIVED from the record still being
  // there, so a delete cannot leave a phantom name in the rail through some
  // second flag a delete path forgot to clear.
  const after = railModel({ characterName: "Sook", loadedName: "Sook" }, []);
  assert.strictEqual(after.loaded, false);
  assert.strictEqual(after.loadedName, "");
  assert.strictEqual(after.empty, true);
});

test("#428 U3: railModel tolerates a junk store without inventing entries", () => {
  const m = railModel({}, [null, { name: "" }, { name: "Real" }, "nope"]);
  assert.deepStrictEqual(m.saved, ["Real"]);
});

test("#428 U3 (R17): the flow carries exactly one build-name input", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  assert.ok(!/wz-charname/.test(src), "the gear-pool step's Character name field is gone");
  assert.ok(!/wz-savename/.test(src), "the results step's second name input is gone");
  const hits = (src.match(/id="wz-buildname"/g) || []).length;
  assert.strictEqual(hits, 1, "exactly one name input renders anywhere in the flow");
});

test("#428 U3 (R14/KTD4): the rail renders from render(), not from any step body", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const render = src.slice(src.indexOf("function render() {"));
  assert.ok(/railHTML\(\)/.test(render.slice(0, render.indexOf("\n    }"))),
    "render() emits the rail beside the step body");
  for (const step of ["stepIntro", "stepCharacter", "stepPool", "stepPriorities", "stepResults"]) {
    assert.ok(!/railHTML\(/.test(stepSource(step)), `${step} must not render its own rail`);
  }
});

test("#428 U3 (R24) / #431 U3 (R9): the rail offers load and delete only", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function railHTML(");
  assert.ok(at >= 0, "wizard.js declares railHTML");
  const body = src.slice(at, endAfter(src, "\n    function ", at));
  // #431 U3 (R9) supersedes R24's save clause: saving moved to the action bars,
  // so the rail is no longer an action surface at all.
  assert.ok(!/wz-railsave/.test(body), "the rail no longer saves — that moved to the bars");
  assert.ok(/data-railload/.test(body), "it loads");
  assert.ok(/data-raildel/.test(body), "…and deletes");
  assert.ok(!/wz-export|wz-import|Export all|Import a backup/.test(body),
    "…and offers no backup export or import (R24)");
});

// ---------------------------------------------------------------------------
// #428 U4 (R15/R16/R18) — a saved build reopens where the player stopped.
// `step` joins INPUT_KEYS (KTD1) rather than becoming a new top-level record
// field, so the backup round-trip inherits it with no second allowlist edit.
// ---------------------------------------------------------------------------

test("#428 U4: savedStep reads only a step this flow actually has", () => {
  assert.strictEqual(savedStep({ step: "character" }), "character");
  assert.strictEqual(savedStep({ step: "results" }), "results");
  assert.strictEqual(savedStep({}), null, "a pre-feature record records no step");
  assert.strictEqual(savedStep({ step: "nowhere" }), null, "an unknown step is not a step");
  assert.strictEqual(savedStep({ step: 3 }), null, "…nor is an index");
  assert.strictEqual(savedStep(null), null);
});

test("#428 U4 (AE4): a build saved mid-flow reopens at the step it was saved on", () => {
  assert.strictEqual(stepOnLoad({ step: "character" }, null), "character");
  assert.strictEqual(stepOnLoad({ step: "pool" }, null), "pool");
  assert.strictEqual(stepOnLoad({ step: "priorities" }, null), "priorities");
});

test("#428 U4: a pre-feature record with no step lands where stepAfterLoad sends it", () => {
  // Unchanged behavior, asserted so the fallback cannot rot: this is what every
  // record written before the feature carries.
  assert.strictEqual(stepOnLoad({}, { status: "optimal" }), "results");
  assert.strictEqual(stepOnLoad({}, null), "priorities");
  assert.strictEqual(stepOnLoad({}, { status: "infeasible" }), "priorities");
});

test("#428 U4: a record claiming 'results' without an optimal snapshot is not believed", () => {
  // Every other step renders from inputs alone. Results renders from a solved
  // snapshot, so honouring a saved "results" without one would restore a blank
  // results view — exactly the failure stepAfterLoad exists to prevent.
  assert.strictEqual(stepOnLoad({ step: "results" }, null), "priorities");
  assert.strictEqual(stepOnLoad({ step: "results" }, { status: "optimal" }), "results");
});

test("#428 U4 (KTD1): step rides the save allowlist, so the backup inherits it", () => {
  const { INPUT_KEYS } = require("../web/persist.js");
  assert.ok(INPUT_KEYS.includes("step"),
    "step is a saved INPUT, not a new top-level record field");
});

test("#428 U4 (R15): pickInputs captures the in-progress step with no solve", () => {
  const P = require("../web/persist.js");
  const inputs = P.pickInputs({ step: "character", ml: 30, race: "Elf" }, "Sook");
  assert.strictEqual(inputs.step, "character");
  assert.strictEqual(inputs.characterName, "Sook");
});

test("#428 U4 (R15): serializeCharacter writes a record with no snapshot and no query", () => {
  const P = require("../web/persist.js");
  const r = P.serializeCharacter("Mid-flow", { step: "pool", ml: 30, race: "Elf" }, null, "b1");
  assert.strictEqual(r.inputs.step, "pool");
  assert.strictEqual(r.query, null, "nothing was solved, so there is no query");
  assert.deepStrictEqual(r.snapshot, {}, "…and no snapshot");
  // …and it still routes back to where it was saved.
  assert.strictEqual(stepOnLoad(r.inputs, r.snapshot), "pool");
});

test("#428 U4 (R18/AE5): nothing persists unless the player saves", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  // The store is written from exactly three places: the explicit save the rail
  // triggers, the backup import, and (#190) the shared-build import. No autosave,
  // no unload hook, no timer.
  //
  // 3 not 2 since #190. The count is the point of this test, so it is re-ratified
  // deliberately rather than bumped: the third write is the portable envelope
  // landing a single shared build, and it is player-initiated in the same way the
  // other two are — they picked a file. What this guard exists to catch is a write
  // the player did NOT ask for, and the two assertions below are the ones that
  // catch it. If this number moves again, check that the new write is reachable
  // only from something the player pressed.
  const writes = (src.match(/CharacterStore\.save(Character|Many)\(/g) || []);
  assert.strictEqual(writes.length, 3,
    `expected the save-button, backup-import and shared-build-import writes; found ${writes.length}`);
  assert.ok(!/beforeunload|visibilitychange/.test(src),
    "no unload hook quietly persists an unsaved build");
  assert.ok(!/setInterval\(/.test(src), "no autosave timer");
});

test("#428 U4 (R15): saving no longer requires a solved build", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function saveCurrentCharacter(");
  const body = src.slice(at, endAfter(src, "\n    }", at));
  assert.ok(!/no-build/.test(body),
    "the pre-#428 'solve first' refusal is gone — an in-progress build is savable");
  assert.ok(/no-name/.test(body), "…but an unnamed one still is not (R13)");
});

// ---------------------------------------------------------------------------
// #428 U5 (R19) — the unsaved-changes guard. KD5 makes saving explicit, which
// leaves unsaved work losable, so leaving a step while dirty says so rather than
// discarding silently. The message is built from state (KTD3) and tested here;
// the dialog it renders is not the thing under test.
// ---------------------------------------------------------------------------

test("#428 U5 (KTD3): the flag is cleared by save and by load, and by nothing else", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const clears = (src.match(/inputsDirty = false/g) || []).length;
  assert.ok(clears >= 2, "at least the save path and the load path clear it");
  const save = src.slice(src.indexOf("function saveCurrentCharacter("));
  assert.ok(/inputsDirty = false/.test(save.slice(0, save.indexOf("\n    }"))),
    "a successful save clears the flag");
  const load = src.slice(src.indexOf("function loadCharacter("));
  assert.ok(/inputsDirty = false/.test(load.slice(0, load.indexOf("\n    function "))),
    "loading a build clears it — a freshly loaded build is not unsaved work");
});

test("#428 U5 (KTD3): every write that marks constraints dirty also marks inputs dirty", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const sites = [...src.matchAll(/state\.constraintsDirty = true;/g)].map((m) => m.index);
  assert.ok(sites.length >= 4, `expected the known constraintsDirty writes; found ${sites.length}`);
  for (const at of sites) {
    assert.ok(/markDirty\(\)/.test(src.slice(at, at + 200)),
      `the constraintsDirty write at index ${at} must also raise inputsDirty (KTD3)`);
  }
});

test("#428 U5: the guard gates player navigation, not the app's own step changes", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  // Solving and loading move the player deliberately; a guard there would fire on
  // the one action that is ABOUT to produce the thing worth saving.
  assert.ok(/function navigate\(/.test(src), "player navigation goes through navigate()");
  for (const nav of ['data-next', 'data-back', 'data-goto']) {
    const at = src.indexOf(`querySelectorAll("[${nav}]")`);
    assert.ok(at >= 0, `${nav} is wired`);
    assert.ok(/navigate\(/.test(src.slice(at, at + 260)),
      `${nav} navigation is guarded`);
  }
});

// ---------------------------------------------------------------------------
// #428 U6 (R1-R12) — the character step reads as grouped and required-marked,
// and an unanswered required field stops Continue and says which.
//
// KD6 adds armor to the required set, which is a GATE change rather than a
// labelling one: a player who advances today without setting armor will be
// stopped. The Forged exemption below is why that gate is satisfiable at all.
// ---------------------------------------------------------------------------

test("#428 U6 (R2a): the required set is race, ML cap, armor and (#689) style", () => {
  assert.deepStrictEqual(missingRequired({ characterName: "Sook", race: "", ml: 0, armor: "" }).sort(),
    ["armor", "ml", "race", "style"]);
  assert.deepStrictEqual(missingRequired({ characterName: "Sook", race: "Human", ml: 30, armor: "light",
    style: "one-hand" }), []);
});

test("#428 U6 (AE1): race blank is reported as missing", () => {
  assert.deepStrictEqual(missingRequired({ characterName: "Sook", race: "", ml: 30, armor: "light",
    style: "one-hand" }), ["race"]);
});

test("#428 U6 (AE2a): armor blank blocks even with race and ML cap set", () => {
  const st = { characterName: "Sook", race: "Human", ml: 30, armor: "", style: "one-hand" };
  assert.deepStrictEqual(missingRequired(st), ["armor"]);
  assert.ok(!canAdvance("character", st), "the gate armor newly joins is ENFORCED, not merely displayed");
});

test("#428 U6 (AE2): the required set advances regardless of optional fields", () => {
  assert.ok(canAdvance("character", { characterName: "Sook", race: "Human", ml: 30, armor: "cloth",
    style: "sword-board" }));
  // #689 — `style: ""` moved from this list of optional fields to the gate itself,
  // which is the whole point of the change; the remaining optional ones still do
  // not block.
  assert.ok(canAdvance("character", { characterName: "Sook", race: "Human", ml: 30, armor: "cloth",
    style: "sword-board", alignment: "", oath: "", weaponTypes: [] }));
});

test("#428 U6 (KD6): a Forged race is exempt from the armor requirement", () => {
  // Warforged and Bladeforged wear a docent; the armor control is disabled and
  // the race handler CLEARS state.armor. Requiring it of them would be a gate no
  // player could satisfy — the step would simply never advance.
  for (const race of ["Warforged", "Bladeforged"]) {
    assert.deepStrictEqual(missingRequired({ characterName: "Sook", race, ml: 30, armor: "",
      style: "one-hand" }), [], `${race} needs no armor pick`);
    assert.ok(canAdvance("character", { characterName: "Sook", race, ml: 30, armor: "",
      style: "one-hand" }));
  }
});

// ---------------------------------------------------------------------------
// #431 U1 (KTD12) — the build name joins the same gate. Isolated coverage, on
// purpose: every assertion in this file's gate cluster fails on some OTHER
// blank field, so a name check that never ran would still pass them all for
// the wrong reason. These pin the `name` key on its own.
// ---------------------------------------------------------------------------

test("#431 U1 (AE2): all required fields set advances", () => {
  assert.ok(canAdvance("character", { characterName: "Sook", race: "Human", ml: 30, armor: "cloth",
    style: "one-hand" }));
});

test("#431 U1 (AE1): a blank name blocks, on the name key alone", () => {
  const st = { characterName: "", race: "Human", ml: 30, armor: "cloth", style: "one-hand" };
  assert.deepStrictEqual(missingRequired(st), ["name"]);
  assert.ok(!canAdvance("character", st), "the name gate is ENFORCED, not merely displayed");
});

test("#431 U1: a name that is only whitespace counts as absent", () => {
  assert.deepStrictEqual(
    missingRequired({ characterName: "   ", race: "Human", ml: 30, armor: "cloth",
      style: "one-hand" }), ["name"]);
});

test("#431 U1 (KTD1): the name leads the missing list, so it leads the message and the scroll", () => {
  assert.deepStrictEqual(
    missingRequired({ characterName: "", race: "", ml: 30, armor: "cloth",
      style: "one-hand" }), ["name", "race"]);
});

test("#431 U1 (AE1): the message names the build name, and names it alongside a second field", () => {
  const one = missingRequiredMessage({ characterName: "", race: "Human", ml: 30, armor: "cloth",
    style: "one-hand" });
  assert.ok(/[Bb]uild name/.test(one), one);
  const both = missingRequiredMessage({ characterName: "", race: "", ml: 30, armor: "cloth",
    style: "one-hand" });
  assert.ok(/[Bb]uild name/.test(both), both);
  assert.ok(/[Rr]ace/.test(both), both);
});

test("#431 U1: the Forged armor exemption still holds once a name is present", () => {
  for (const race of ["Warforged", "Bladeforged"]) {
    assert.deepStrictEqual(
      missingRequired({ characterName: "Sook", race, ml: 30, armor: "", style: "one-hand" }), [], race);
    assert.ok(canAdvance("character", { characterName: "Sook", race, ml: 30, armor: "",
      style: "one-hand" }));
  }
});

test("#428 U6 (AE3): a loaded build carrying all three marks nothing as needing an answer", () => {
  const loaded = { characterName: "Sook", race: "Elf", ml: 34, armor: "medium", style: "one-hand" };
  assert.deepStrictEqual(missingRequired(loaded), []);
  assert.strictEqual(missingRequiredMessage(loaded), null);
});

test("#428 U6 (AE3a): a build saved before KD6 carries no armor and is marked", () => {
  const preKd6 = { characterName: "Sook", race: "Elf", ml: 34, armor: "", style: "one-hand" };
  assert.deepStrictEqual(missingRequired(preKd6), ["armor"]);
  assert.ok(/[Aa]rmor/.test(missingRequiredMessage(preKd6)));
});

test("#428 U6 (R10): one message names EVERY unanswered field, not only the first", () => {
  const msg = missingRequiredMessage({ race: "", ml: 0, armor: "" });
  assert.ok(/Race/.test(msg), "names race");
  assert.ok(/level/i.test(msg), "names the ML cap");
  assert.ok(/[Aa]rmor/.test(msg), "names armor");
  const one = missingRequiredMessage({ race: "", ml: 30, armor: "light" });
  assert.ok(/Race/.test(one) && !/[Aa]rmor/.test(one), "and names only what is actually missing");
});

test("#428 U6: missingRequired treats a non-positive or non-numeric ML cap as unanswered", () => {
  for (const ml of ["", null, undefined, 0, "0", "abc", -3]) {
    assert.ok(missingRequired({ race: "Human", ml, armor: "light" }).includes("ml"),
      `ML ${JSON.stringify(ml)} is not an answer`);
  }
  assert.ok(!missingRequired({ race: "Human", ml: "30", armor: "light" }).includes("ml"),
    "a numeric string is an answer — the input is a string at runtime");
});

test("#428 U6 (R6a): a collapsed weapon group states whether it holds set values", () => {
  // #689 — with a style now REQUIRED and living in this group, an empty group is no
  // longer merely "nothing set": it is what Continue is waiting for, and a collapsed
  // group must say so.
  const empty = weaponGroupSummary({ weaponTypes: [], offHand: [], offHandWeapons: [] }, "");
  assert.ok(/combat style needed/i.test(empty),
    "a collapsed group must not hide the field that is blocking the step");
  const styledButEmpty = weaponGroupSummary(
    { style: "unarmed", weaponTypes: [], offHand: [], offHandWeapons: [] }, "Unarmed");
  assert.ok(!/needed/i.test(styledButEmpty), "answered means answered");
  const set = weaponGroupSummary({ twoWeaponFighting: true, style: "one-hand",
    weaponTypes: ["Dagger", "Rapier"], offHand: ["empty"], offHandWeapons: [] }, "One-hand / Dual-wield");
  assert.ok(!/nothing set/i.test(set));
  assert.ok(/Two Weapon Fighting/.test(set), "the declaration is named");
  assert.ok(/One-hand/.test(set), "the style is named by its label, not its id");
  assert.ok(/2 weapon types/.test(set), "the picks are counted");
  assert.ok(/1 off-hand/.test(set));
});

test("#428 U6 (R11): the invalid treatment adds no repeating animation", () => {
  const fs = require("fs"); const path = require("path");
  const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
  const at = css.indexOf(".wz-invalid");
  assert.ok(at >= 0, "styles.css defines the invalid treatment");
  const rule = css.slice(at, endAfter(css, "}", at));
  assert.ok(!/animation/.test(rule), "no animation (WCAG 2.3.1 — KD4)");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const fn = src.slice(src.indexOf("function showMissingRequired("));
  assert.ok(!/wz-nudge/.test(fn.slice(0, fn.indexOf("\n    }"))),
    "the character step does not fall back to the nudge (KTD2)");
});

test("#428 U6 (KTD2): the pool and priorities steps still nudge the Continue button", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function blockFeedback(");
  assert.ok(at >= 0, "the generic handler became step-aware rather than being rewritten");
  const body = src.slice(at, endAfter(src, "\n    }", at));
  assert.ok(/flashBlock\(\)/.test(body), "other steps keep the nudge");
  assert.ok(/"character"/.test(body), "…and only the character step gets the field treatment");
});

test("#428 U6 (R1/R2/R4): the character step renders three labelled groups in order", () => {
  const body = stepSource("stepCharacter");
  const req = body.indexOf('data-group="required"');
  const restr = body.indexOf('data-group="restrictions"');
  const weap = body.indexOf('data-group="weapons"');
  assert.ok(req >= 0 && restr >= 0 && weap >= 0, "all three groups exist");
  assert.ok(req < restr && restr < weap, "required first, then restrictions, then weapon setup (R4)");
  assert.ok(/<details[^>]*data-group="weapons"/.test(body), "weapon setup is the collapsible one (R6)");
  assert.ok(!/<details[^>]*data-group="required"/.test(body), "required fields are visible without interaction (R6)");
  assert.ok(!/<details[^>]*data-group="restrictions"/.test(body), "…and so are restrictions (R6)");
});

test("#431 U4 (KTD4): saveCurrentCharacter's store-integrity refusal is untouched", () => {
  const f = fnBody(WIZARD_SRC, "function saveCurrentCharacter(", 4);
  assert.ok(/no-name/.test(f),
    "the refusal stays: CharacterStore keys records by name, so an empty one would "
    + "mint a \"\"-keyed record");
});

test("#431 U3 (AE3/KTD5/KTD6): one renderer puts save on four bars, and not on intro", () => {
  for (const step of ["stepCharacter", "stepPool", "stepPriorities", "stepResults"]) {
    assert.ok(/saveControl\(/.test(actionRow(step)), `${step} carries the save control`);
  }
  assert.ok(!/saveControl\(/.test(actionRow("stepIntro")),
    "intro runs before the character step, so there is no name and nothing to save");
  const calls = (WIZARD_SRC.match(/\$\{saveControl\(/g) || []).length;
  assert.strictEqual(calls, 4, "exactly four call sites — a sixth step cannot ship without one");
});

test("#431 U3 (AE6/KTD7): save is ghost beside a forward action, and conditional on results", () => {
  for (const step of ["stepCharacter", "stepPool", "stepPriorities"]) {
    assert.ok(/saveControl\("ghost"\)/.test(actionRow(step)),
      `${step} already has a primary forward action, so save is ghost there`);
  }
  const results = actionRow("stepResults");
  assert.ok(/saveControl\(resolveBannerShowing\(state\) \? "ghost" : "primary"\)/.test(results),
    "on results save is the bar's primary, except while a re-solve banner holds it");
});

test("#432: only the first SHOWING re-solve banner in document order holds primacy", () => {
  // The three raise from independent flags and can co-show. Document order is
  // wz-stale, wz-twfmig, wz-cbar.
  assert.strictEqual(resolveBannerPrimary({}), null, "none showing, no claim");
  assert.strictEqual(resolveBannerPrimary({ loadedStale: true }), "wz-stale");
  assert.strictEqual(resolveBannerPrimary({ twfMigrated: true }), "wz-twfmig");
  assert.strictEqual(resolveBannerPrimary({ constraintsDirty: true }), "wz-cbar");
  // Co-showing pairs and the full set: the earliest in document order wins.
  assert.strictEqual(resolveBannerPrimary({ loadedStale: true, twfMigrated: true }), "wz-stale",
    "a loaded stale build that also migrated TWF raises both on first paint");
  assert.strictEqual(resolveBannerPrimary({ twfMigrated: true, constraintsDirty: true }), "wz-twfmig");
  assert.strictEqual(resolveBannerPrimary({ loadedStale: true, constraintsDirty: true }), "wz-stale");
  assert.strictEqual(
    resolveBannerPrimary({ loadedStale: true, twfMigrated: true, constraintsDirty: true }), "wz-stale",
    "all three up — still exactly one primary");
});

test("#432 review: the live re-rank reads what is ON SCREEN, not the state flags", () => {
  // `staleNote` accumulates three causes and its dismissal clears only one of
  // them, hiding the element while the flag behind it can stay truthy. Ranking
  // from state there would award `primary` to the button just hidden and ghost
  // every visible control, leaving the step with no primary at all.
  const f = fnBody(WIZARD_SRC, "function refreshResultsEmphasis() {", 4);
  const loop = srcBetween(f, "for (", "wz-save", "re-rank loop");
  assert.ok(/wz-hidden/.test(loop),
    "the re-rank decides `showing` from the element's own wz-hidden class");
  assert.ok(!/resolveBannerPrimary/.test(loop),
    "…and NOT by re-deriving the claimant from state, which can disagree with the DOM");
});

test("#432: the banner buttons take their class from the ranking, not a hardcoded primary", () => {
  const body = stepSource("stepResults");
  const hardcoded = (body.match(/class="btn primary" id="wz-(stale|twfmig|c)resolve"/g) || []);
  assert.deepStrictEqual(hardcoded, [],
    "no re-solve banner may hardcode `btn primary` — two co-showing would both claim it");
  for (const id of ["wz-stale", "wz-twfmig", "wz-cbar"]) {
    assert.ok(new RegExp(`resolveBannerPrimary\\(state\\) === "${id}"`).test(body),
      `${id}'s button asks the ranking whether it holds primacy`);
  }
});

test("#431 U3 (KTD7): resolveBannerShowing counts the three re-solve banners only", () => {
  assert.strictEqual(resolveBannerShowing({}), false);
  assert.strictEqual(resolveBannerShowing({ loadedStale: true }), true, "the stale banner");
  assert.strictEqual(resolveBannerShowing({ twfMigrated: true }), true, "the TWF migration banner");
  assert.strictEqual(resolveBannerShowing({ constraintsDirty: true }), true, "the constraints banner");
  // The four migrationBanner notices share the wz-cbar class but their buttons
  // are ghosts, so they do not contend for primacy and must not ghost save.
  for (const notice of ["expandedAwayMigrated", "utilityHealNotice", "blockLoadNotice", "overrideNotice"]) {
    assert.strictEqual(resolveBannerShowing({ [notice]: "something happened" }), false,
      `${notice} is a ghost-button notice, not a re-solve banner`);
  }
});

test("#431 U3 (KTD7): every site that mutates a re-solve banner refreshes save's emphasis", () => {
  // Banner visibility is changed imperatively, without a re-render, so a class
  // assigned at render time would never flip. A fifth banner path cannot ship
  // without a refresh call.
  assert.ok(/refreshResultsEmphasis\(\)/.test(fnBody(WIZARD_SRC, "function refreshStaleBanner() {", 4)),
    "the in-place stale toggle re-ranks");
  const calls = (WIZARD_SRC.match(/\n\s+refreshResultsEmphasis\(\)/g) || []).length;
  assert.ok(calls >= 4, `expected the four banner-mutation sites to re-rank, saw ${calls}`);
});

test("#431 U3 (R6/KTD7): save also yields to the Adjust & re-solve fold-up", () => {
  // A FOURTH primary lives inside that fold (web/wizard.js: wz-radjust-solve).
  // It is collapsed on every render, so the render-time class needs only the
  // banner check — but opening it puts two primaries on screen.
  const f = fnBody(WIZARD_SRC, "function refreshResultsEmphasis() {", 4);
  assert.ok(/wz-adjust/.test(f) && /\.open/.test(f),
    "the emphasis check reads whether the fold is open");
  const fill = fnBody(WIZARD_SRC, "function fillAdjustSlot() {", 4);
  assert.ok(/ontoggle\s*=\s*refreshResultsEmphasis/.test(fill),
    "and opening or closing the fold re-applies it");
});

test("#431 U3 (R9): the rail hosts neither the save control nor its status line", () => {
  const rail = fnBody(WIZARD_SRC, "function railHTML() {", 4);
  assert.ok(!/wz-railsave/.test(rail), "the rail's save button is gone");
  assert.ok(!/wz-railstat/.test(rail), "and its status span with it");
  assert.ok(!/wz-railsave|wz-railstat/.test(WIZARD_SRC), "no orphaned references remain");
});

test("#428 U6 (R2): each required field is marked at the field", () => {
  const body = stepSource("stepCharacter");
  for (const key of ["name", "ml", "race", "armor"]) {
    assert.ok(new RegExp(`data-req="${key}"`).test(body), `${key} is addressable as a required field`);
  }
  assert.strictEqual((body.match(/wz-req-mark/g) || []).length, 4,
    "exactly the four required fields carry the marker");
});

test("#431 U2 (R1/R4): the legend's stated count matches the markers it describes", () => {
  const body = stepSource("stepCharacter");
  const marks = (body.match(/wz-req-mark/g) || []).length;
  // The Forged branch states no count ("armor is settled"), so only the other
  // one carries a number to drift.
  const stated = body.match(/all (\w+) are needed to continue/);
  assert.ok(stated, "the non-Forged legend still states a count");
  const words = { two: 2, three: 3, four: 4, five: 5 };
  assert.strictEqual(words[stated[1]], marks,
    `the legend says ${stated[1]} but ${marks} fields are marked`);
});

test("#431 U2 (KTD2/AE5): the name field lives in the required group and binds its value", () => {
  const body = stepSource("stepCharacter");
  assert.ok(/data-req="name"/.test(body), "the name field is addressable as required");
  assert.ok(/id="wz-buildname"/.test(body), "the name input renders in the character step");
  assert.ok(/value="\$\{esc\(state\.characterName[^}]*\)\}"/.test(body),
    "the input is BOUND — an unbound field blanks the name on every render() and "
    + "would block the player on their own gate");
  assert.ok(!/data-nodirty/.test(body.slice(body.indexOf('data-req="name"') - 400,
    body.indexOf('data-req="name"') + 400)),
    "the field is not opted out of dirty-tracking (KTD9)");
});

test("#431 U2 (R9/KTD10): the rail hosts no name input and railModel sheds its save-shaped fields", () => {
  const rail = fnBody(WIZARD_SRC, "function railHTML() {", 4);
  assert.ok(!/wz-buildname/.test(rail), "the rail no longer renders the name input");
  assert.ok(!/Name this build/.test(rail), "and not its label either");
  const m = railModel({ characterName: "Sook", loadedName: "Sook" }, [{ name: "Sook" }]);
  for (const gone of ["name", "canSave", "overwrites"]) {
    assert.ok(!(gone in m), `railModel no longer returns ${gone}`);
  }
  assert.deepStrictEqual(Object.keys(m).sort(), ["empty", "loaded", "loadedName", "saved"]);
});

test("#431 U2 (R12): renaming stays reachable from every later step without a rail control", () => {
  // R12 is a guarantee, not a new control: the step dots and the results bar's
  // Edit character already reach the character step. Neither may be removed
  // without this failing.
  assert.ok(/data-goto="\$\{id\}"/.test(WIZARD_SRC),
    "the step dots are still data-goto targets");
  assert.ok(/data-goto="character"/.test(stepSource("stepResults")),
    "the results bar still reaches the character step directly");
});

// ---------------------------------------------------------------------------
// #428 U7 (R22/R23/R24) — backup leaves the wizard without leaving the app.
// KD2's known cost was that the Share tab follows a solve, so a player holding
// saves but no current solve would have no path to their backups — and a fresh
// browser could not import one at all, which is the whole point of import. One
// shared renderer serves both hosts so the two can never drift.
// ---------------------------------------------------------------------------

test("#428 U7 (AE11): no wizard step template contains an export or import control", () => {
  for (const step of ["stepIntro", "stepCharacter", "stepPool", "stepPriorities", "stepResults"]) {
    const body = stepSource(step);
    assert.ok(!/wz-export|wz-import|Export all|Import a backup|Export &amp; Data Management/.test(body),
      `${step} must not carry a backup control (R23)`);
  }
});

test("#428 U7 (AE12): export-all and import render from one shared block", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function dataBlockHTML(");
  assert.ok(at >= 0, "one renderer owns the Your data block");
  const body = src.slice(at, endAfter(src, "\n    function ", at));
  assert.ok(/Export all/.test(body) && /Import a backup/.test(body),
    "…and it carries both controls");
  // Both hosts render it — the Share panel (KTD6) and the on-demand panel that
  // makes it reachable before any solve.
  const share = src.slice(src.indexOf("function sharePanelHTML("));
  assert.ok(/dataBlockHTML\(/.test(share.slice(0, share.indexOf("\n    }"))),
    "the Share panel renders the block below the loadout export formats (KD2)");
  assert.ok(/function openDataPanel\(/.test(src),
    "…and it is reachable without a solve, which the Share tab alone cannot be");
});

test("#428 U7: the two hosts cannot collide on element ids", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function dataBlockHTML(");
  const body = src.slice(at, endAfter(src, "\n    function ", at));
  // The Share panel lives inside the results view while the on-demand panel is an
  // overlay; both can be in the DOM at once, so every id the block mints is
  // namespaced by its host.
  assert.ok(/function dataBlockHTML\(ns\)/.test(src), "the renderer takes a namespace");
  for (const id of ["wz-export", "wz-import", "wz-import-label", "wz-data-stat"]) {
    assert.ok(new RegExp(`id="${id}-\\$\\{ns\\}"`).test(body),
      `${id} is namespaced by host`);
  }
  assert.ok(/function wireDataManagement\(ns\)/.test(src),
    "…and the wiring reads the same namespace rather than a second list of ids");
});

test("#428 U7 (KTD7): #357's plan no longer says a record is written only at the end of a solve", () => {
  const fs = require("fs"); const path = require("path");
  const plan = fs.readFileSync(path.join(__dirname, "..", "docs", "plans",
    "2026-08-09-005-feat-loadout-library-compare-manual-build-plan.md"), "utf-8");
  assert.ok(!/written only at the end of a solve/.test(plan),
    "the superseded sentence is gone");
  assert.ok(/may be written at any step/.test(plan),
    "…replaced by the save model #428 owns");
  assert.ok(/2026-08-21-001-feat-wizard-structure-and-save-progress-plan/.test(plan),
    "…and the plan that superseded it is named, so the edit is traceable");
});

// ---------------------------------------------------------------------------
// #429 review fixes. Seven findings from the multi-agent review of the #428
// branch; the two data-integrity ones share a root cause — removing the
// "solve first" refusal removed a data-loss guard nobody had labelled as one.
// ---------------------------------------------------------------------------

// ---- #1 (P0): an in-progress save must not destroy a stored loadout ---------

test("#429 review #1: overwrite wording says the saved loadout is kept", () => {
  const kept = overwriteConfirmText("Sook", true, false);
  assert.ok(/Sook/.test(kept), "names the build");
  assert.ok(/kept/i.test(kept),
    "an in-progress save over a solved record must say the loadout survives");
  const replaced = overwriteConfirmText("Sook", true, true);
  assert.ok(/replace/i.test(replaced),
    "a solved save DOES replace the stored loadout, and says so");
  const plain = overwriteConfirmText("Sook", false, false);
  assert.ok(!/kept|replace/i.test(plain),
    "with no stored loadout there is nothing to promise either way");
});

test("#429 review #1: overwriteConfirmText escapes nothing and needs no store", () => {
  // Pure: it is given the two facts, never asked to look them up, so the
  // confirm and the write cannot disagree about what is being overwritten.
  assert.strictEqual(typeof overwriteConfirmText("A", false, false), "string");
});

// ---- #2 (P1): a run belongs to the record it was solved or loaded for ------

test("#429 review #2: a freshly solved run belongs to whatever name you save under", () => {
  assert.strictEqual(runBelongsTo({ fresh: true }, "Anything", ""), true);
  assert.strictEqual(runBelongsTo({ fresh: true }, "Anything", "Other"), true);
});

test("#429 review #2 (AE): a LOADED run belongs only to the record it came from", () => {
  // Load A (results, lastRun = A's run), step back, rename to B, save.
  // Attributing A's run to B writes A's snapshot, query AND build stamp into B.
  const loadedRun = { fresh: false, stampedBuildId: "buildA" };
  assert.strictEqual(runBelongsTo(loadedRun, "A", "A"), true, "saving A back is still A's run");
  assert.strictEqual(runBelongsTo(loadedRun, "B", "A"), false,
    "saving under a different name must not inherit the loaded build's loadout");
});

test("#429 review #2: no run, or a run with no record behind it, belongs to nobody", () => {
  assert.strictEqual(runBelongsTo(null, "A", "A"), false);
  assert.strictEqual(runBelongsTo(undefined, "A", ""), false);
  assert.strictEqual(runBelongsTo({ fresh: false }, "A", ""), false,
    "a loaded run with no loadedName cannot be attributed to anything");
});

test("#429 review #1+#2: the save path attributes the run and preserves the record", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function saveCurrentCharacter(");
  assert.ok(at >= 0, "wizard.js declares saveCurrentCharacter");
  const end = src.indexOf("\n    // Load a saved character", at);
  assert.ok(end > at, "the save function's end marker resolves");
  const body = src.slice(at, end);
  assert.ok(/runBelongsTo\(/.test(body),
    "the live lastRun is attributed before it is written into a record (#2)");
  assert.ok(/rec\.snapshot = prev\.snapshot/.test(body),
    "an in-progress save over a solved record carries that loadout forward (#1)");
  assert.ok(/rec\.query = prev\.query/.test(body), "…and the query it was solved with");
  assert.ok(/rec\.stampedBuildId = prev\.stampedBuildId/.test(body),
    "…and its build stamp, so the preserved loadout does not re-stamp itself current");
});

test("#429 review #2: loadCharacter clears lastRun on the branch that does not set it", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function loadCharacter(");
  const end = src.indexOf("\n    // #428 U3 (R13/R14", at);
  assert.ok(end > at, "the load function's end marker resolves");
  const body = src.slice(at, end);
  assert.ok(/state\.lastRun = null/.test(body),
    "the non-results branch resets lastRun beside its sibling per-character fields");
  assert.ok(/state\.loadedStale = false/.test(body), "…and the staleness flag that rides with it");
});

// ---- #3 (P1): the rail's own Load goes through the guard --------------------

test("#429 review #3: the rail's Load is routed through the guard, not straight to loadCharacter", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const at = src.indexOf("function wireRail(");
  assert.ok(at >= 0, "wizard.js declares wireRail");
  const end = src.indexOf("\n    function ", at + 1);
  assert.ok(end > at, "wireRail's end marker resolves");
  const body = src.slice(at, end);
  assert.ok(/requestLoad\(/.test(body),
    "Load routes through the one seam, so its policy lives in one place (#452 U3)");
  assert.ok(!/\bloadCharacter\(b\.dataset\.railload\)/.test(body),
    "…rather than reaching past it into loadCharacter directly");
  assert.ok(/state\.loadedName/.test(body),
    "deleting the build you are editing warns about the in-memory copy");
});

// ---- #4 (P1): KTD5 — the stale banner names armor as newly required --------

test("#429 review #4 (KTD5): a displayed build missing armor says so on the banner", () => {
  const run = { query: { overrides: [] } };
  const note = staleNote({ lastRun: run, overrideApplied: [], race: "Elf", ml: 34, armor: "" });
  assert.ok(note, "a pre-KD6 build that never passes the character step is still told");
  assert.ok(/[Aa]rmor/.test(note), "…and told which field");
});

test("#429 review #4: a build carrying armor raises no armor note", () => {
  const run = { query: { overrides: [] } };
  assert.strictEqual(
    staleNote({ lastRun: run, overrideApplied: [], race: "Elf", ml: 34, armor: "heavy" }), null);
});

test("#429 review #4: the Forged exemption reaches the banner too", () => {
  const run = { query: { overrides: [] } };
  assert.strictEqual(
    staleNote({ lastRun: run, overrideApplied: [], race: "Warforged", ml: 34, armor: "" }), null,
    "a docent-wearing race is not asked for an armor type it cannot pick");
});

test("#429 review #4: both causes report together rather than one hiding the other", () => {
  const run = { query: { overrides: [] } };
  const note = staleNote({ lastRun: run, overrideApplied: [], loadedStale: true,
                           race: "Elf", ml: 34, armor: "" });
  assert.ok(/predates the current gear catalog/.test(note), "the catalog cause survives");
  assert.ok(/[Aa]rmor/.test(note), "…and the armor cause is not swallowed by it");
});

// ---- #5 (P2): the scoping guard whose marker stopped resolving --------------

// A comment can quote a marker it does not use; only code hands strings to
// indexOf, so the meta-guards below read this file with its full-line comments
// stripped. Without this they flag their own explanatory prose.
function testFileCode() {
  const fs = require("fs"); const path = require("path");
  return fs.readFileSync(path.join(__dirname, "wizard.test.js"), "utf-8")
    .replace(/^[ \t]*\/\/.*$/gm, "");
}

test("#429 review #5: every source-slice guard's end marker actually resolves", () => {
  // The #91 wiring guard sliced to `function renderSavedPicker`, which #428
  // renamed — indexOf returned -1 and slice(at, -1) covered the rest of the
  // file, so four assertions could match anywhere below loadCharacter and the
  // test stayed green. This asserts the markers themselves: EVERY string this
  // file hands to indexOf must still resolve in some web/ source, whichever
  // source and whatever shape the marker takes, not just the one spelling
  // against WIZARD_SRC that the original guard knew how to look for.
  const fs = require("fs"); const path = require("path");
  const web = path.join(__dirname, "..", "web");
  const haystack = fs.readdirSync(web)
    .filter((f) => /\.(js|css|html)$/.test(f))
    .map((f) => fs.readFileSync(path.join(web, f), "utf-8"))
    .join("\n \n");
  const code = testFileCode();
  const unescape = (s) => s.replace(/\\n/g, "\n").replace(/\\"/g, '"').replace(/\\\\/g, "\\");
  const markers = [
    // markers handed straight to indexOf…
    ...[...code.matchAll(/\.indexOf\("((?:[^"\\]|\\.)*)"/g)].map((m) => unescape(m[1])),
    // …and markers handed to the construct-bounding helpers, which is where the
    // renameable ones increasingly live.
    ...[...code.matchAll(/(?:fnBody|endAfter)\(\s*[\w$.]+\s*,\s*"((?:[^"\\]|\\.)*)"/g)].map((m) => unescape(m[1])),
  ]
    // Punctuation-only anchors ("});", "}") are structural and always present;
    // the renameable markers are the ones carrying a name.
    .filter((s) => s.length >= 6 && /[A-Za-z]/.test(s));
  assert.ok(markers.length > 40, `the guard finds the slice markers it is checking (${markers.length})`);
  for (const m of new Set(markers)) {
    assert.ok(haystack.includes(m),
      `slice marker ${JSON.stringify(m)} must still exist in a web/ source — a marker `
      + "that no longer resolves makes indexOf return -1 and the slice silently widen");
  }
});

test("#430: no source-slice guard bounds a construct by a fixed character offset", () => {
  // The companion failure to a stale marker, and the quieter one. A guard that
  // reads a whole function through a fixed-width window keeps passing while the
  // function grows underneath it, until one added line pushes the last assertion
  // out of the window and the guard stops checking what it names — silently,
  // because the shortened slice still matches whatever assertions remain inside
  // it. #110's loadCharacter guard sat 86 characters from that edge. Bound a
  // construct by the construct's own end (see fnBody / migrationBlock / endAfter).
  // Fixed-width windows anchored on a STATEMENT are proximity assertions ("this
  // is set near that") and stay legitimate — this rule is about constructs.
  const code = testFileCode();
  const blocks = code.split(/\n(?=[ \t]*test\()/);
  const offenders = [];
  for (const block of blocks) {
    const name = (block.match(/test\("([^"]*)"/) || [])[1] || "(file scope)";
    // slice(v, v + N), where v was anchored on a function declaration.
    for (const m of block.matchAll(/\.slice\(\s*(\w+)\s*,\s*(\w+)\s*\+\s*(\d+|[A-Z][A-Z_0-9]{3,})\s*\)/g)) {
      if (m[1] !== m[2]) continue;
      const decl = new RegExp(`(?:const|let)\\s+${m[1]}\\s*=\\s*[\\w$.]*\\.indexOf\\(\\s*["\`]function `);
      if (decl.test(block)) offenders.push(`${name}: slice(${m[1]}, ${m[1]} + ${m[3]})`);
    }
    // The same shape written inline, with no intermediate variable.
    for (const m of block.matchAll(/\.slice\(\s*[\w$.]*\.indexOf\(\s*["`](function [^"`]+)["`]\s*\)\s*,[^;]{0,90}?\+\s*\d+\s*\)/g)) {
      offenders.push(`${name}: inline fixed window on ${m[1]}`);
    }
  }
  assert.deepStrictEqual(offenders, [],
    "these guards read a construct through a fixed-width window; bound them by the "
    + "construct's own end instead:\n  " + offenders.join("\n  "));
});

// ---- #6 (P2): a pure lookup is not an edit ---------------------------------

test("#429 review #6: the search boxes opt out of the dirty listener at declaration", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  for (const id of ["wz-pin-search", "wz-block-search", "wz-add", "wz-radd"]) {
    const at = src.indexOf(`id="${id}"`);
    assert.ok(at >= 0, `${id} exists`);
    const tag = src.slice(src.lastIndexOf("<", at), src.indexOf(">", at));
    assert.ok(/data-nodirty/.test(tag),
      `${id} is a lookup, not an edit — it must not arm the unsaved-changes guard`);
  }
  assert.ok(/closest\("\[data-nodirty\], \.wz-share"\)/.test(src),
    "…and the listener honours the opt-out beside the Share-panel exclusion");
});

// ---- #7 (P2): a fallback that explains itself ------------------------------

test("#429 review #7: the load explanation fires when the target differs from the saved step", () => {
  const fs = require("fs"); const path = require("path");
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  assert.ok(/savedStep\(i\) !== _target/.test(src),
    "a record saved on results with no optimal snapshot is bounced to priorities WITH a reason");
  assert.ok(!/if \(!savedStep\(i\)\)/.test(src),
    "the absent-step-only condition is gone — it suppressed the very message it gated");
});

// ---------------------------------------------------------------------------
// #335 U5 (R8) — pinning is unaffected, and the documented limitation holds: a
// player cannot pin the same ring to BOTH Ring slots, because applyPinId ignores
// a duplicate id for a multi-cardinality slot. A doubled pick is therefore
// solver-discretionary — the player can see one but cannot request one. That is
// recorded in the plan's Scope Boundaries rather than left to be discovered.
// ---------------------------------------------------------------------------

test("#335 U5 (R8): a duplicate ring pin is still ignored, so x2 cannot be pinned", () => {
  const M = require("../web/model.js");
  const id = [...(M.DUPLICABLE_RINGS)][0];
  const cardOf = (slot) => (slot === "Ring" ? 2 : 1);   // the real Ring cardinality
  const cons = {};
  applyPinId(cons, "Ring", id, cardOf);
  applyPinId(cons, "Ring", id, cardOf);        // the same ring a second time
  const ids = [].concat((cons.Ring && cons.Ring.variant_ids) || []).filter(Boolean);
  assert.strictEqual(ids.length, 1,
    "the repeat selection is discarded — pinning a doubled pick is deferred, not supported");
  assert.strictEqual(ids[0], id, "and the single pin is the ring the player picked");
});

// ---------------------------------------------------------------------------
// #452 — autosave on Continue. The unsaved-changes guard is gone; the forward
// path saves. `nameCollides` is the gate that makes that viable and is pure, so
// it is tested directly rather than through a dialog. Everything else here is a
// source-text assertion in this file's established idiom (no DOM).
// ---------------------------------------------------------------------------

test("#452 U2 (R5/KTD1): a name matching a DIFFERENT saved build collides", () => {
  const prev = { name: "Barbarian", snapshot: { status: "optimal" } };
  assert.strictEqual(nameCollides({ loadedName: "Sorc", nameReconciled: null }, "Barbarian", prev), true);
});

test("#452 U2 (KTD1/R-a): re-saving the build you are editing NEVER collides", () => {
  const prev = { name: "Barbarian", snapshot: { status: "optimal" } };
  const st = { loadedName: "Barbarian", nameReconciled: null };
  // The whole plan turns on this. `prev` is truthy for the loaded build, so a
  // gate keyed on `prev` alone would fire a native confirm on EVERY Continue of
  // a build saved even once — worse than the dialog #452 removes.
  for (let i = 0; i < 5; i++) {
    assert.strictEqual(nameCollides(st, "Barbarian", prev), false,
      "however many times the forward path saves, it is not an overwrite");
  }
});

test("#452 U2 (R6): a reconciled name does not collide again", () => {
  const prev = { name: "Barbarian", snapshot: null };
  const st = { loadedName: "Sorc", nameReconciled: "Barbarian" };
  assert.strictEqual(nameCollides(st, "Barbarian", prev), false);
  // …but only that name. Reconciling one build must not silently license
  // overwriting a different record.
  assert.strictEqual(nameCollides(st, "Ranger", { name: "Ranger" }), true);
});

test("#452 U2: a name matching no record never collides", () => {
  assert.strictEqual(nameCollides({ loadedName: "Sorc" }, "Brand New", null), false);
  assert.strictEqual(nameCollides({ loadedName: "Sorc" }, "", { name: "" }), false,
    "an empty name has nothing to overwrite");
  assert.strictEqual(nameCollides(null, "Barbarian", { name: "Barbarian" }), true,
    "a missing state is not a licence to skip the confirm");
});

test("#452 U2: the collision gate is what trySave consults, not `prev` alone", () => {
  const body = fnBody(WIZARD_SRC, "function trySave(nm) {", 4);
  assert.ok(/nameCollides\(state, nm, prev\)/.test(body),
    "trySave gates on the narrowed predicate");
  assert.ok(!/if \(prev\) \{/.test(body),
    "…and not on `prev` alone, which is true for the build being edited (KTD1)");
  assert.ok(/state\.nameReconciled = nm/.test(body),
    "an accepted overwrite is remembered so the next Continue is silent (R6)");
  assert.ok(/if \(res\.ok\) state\.loadedName = nm/.test(body),
    "a successful save adopts the name — without it the next Continue re-collides (R-d)");
});

test("#452 U2 (R7): loading a build clears the reconciliation", () => {
  const load = fnBody(WIZARD_SRC, "function loadCharacter(name) {", 4);
  assert.ok(/state\.nameReconciled = null/.test(load),
    "a freshly loaded build has reconciled nothing");
});

test("#452 U1 (R1): navigation saves before it moves, in both directions", () => {
  const nav = fnBody(WIZARD_SRC, "function navigate(step) {", 4);
  assert.ok(/autosaveThen\(step\)/.test(nav), "the one navigation seam autosaves");
  assert.ok(!/guardOr/.test(nav), "…rather than raising a guard");
  const body = fnBody(WIZARD_SRC, "function autosaveThen(step) {", 4);
  assert.ok(/trySave\(nm\)/.test(body),
    "it reuses the one save transaction, so an autosaved record is not a second shape (R3)");
  assert.ok(/go\(step\)/.test(body), "…and then moves");
});

test("#452 U1: a declined overwrite is the only path that does not advance", () => {
  const body = fnBody(WIZARD_SRC, "function autosaveThen(step) {", 4);
  assert.ok(/res === null/.test(body),
    "a declined overwrite is distinguished from a failed save");
  const declined = body.slice(body.indexOf("res === null"));
  assert.ok(/return/.test(declined.slice(0, 40)), "…and returns without advancing");
});

test("#452 U4 (R11/R12): a failed save reports and still advances", () => {
  const body = fnBody(WIZARD_SRC, "function autosaveThen(step) {", 4);
  const bad = body.slice(body.indexOf("if (!res.ok)"));
  assert.ok(body.indexOf("go(step)") < body.indexOf("if (!res.ok)"),
    "the step change happens before the report, so a failed save never blocks (R12)");
  assert.ok(/wz-savestat/.test(bad), "the outcome lands in the polite status span");
  assert.ok(/saveErrorText\(res\.error\)/.test(bad), "…using the existing strings, not new ones");
  assert.ok(!/confirm\(|wz-modal|showUnsavedGuard/.test(bad),
    "no path through the failure branch constructs a dialog (R12)");
});

test("#452 U3 (R10): no path can render the unsaved-changes guard", () => {
  assert.ok(!/wz-unsaved/.test(WIZARD_SRC),
    "the guard's element, handlers and every id are gone — deleted, not disabled");
  assert.ok(!/unsavedPrompt/.test(WIZARD_SRC), "…and so is the state it stashed");
  assert.ok(!/function guardOr\(|function resumePending\(/.test(WIZARD_SRC),
    "…and the gate that raised it");
  assert.strictEqual(typeof nameCollides, "function", "the collision gate replaces it");
});

test("#452 U3 (R9): loading a saved build goes straight there", () => {
  const body = fnBody(WIZARD_SRC, "function requestLoad(name) {", 4);
  assert.ok(/loadCharacter\(name\)/.test(body), "no guard stands between Load and the load");
});

test("#452 U5 (R13): the rail says builds save automatically, and stay local", () => {
  const rail = WIZARD_SRC.slice(WIZARD_SRC.indexOf("function railHTML("));
  const copy = rail.slice(0, rail.indexOf("\n    function "));
  assert.ok(/[Ss]aves automatically/.test(copy),
    "the storage sentence states that saving is not something the player opts into");
  assert.ok(/this browser only/.test(copy) && /no account/.test(copy),
    "…without weakening the privacy promise it already carried");
});

test("#452: overwriteConfirmText is unchanged — regression guard", () => {
  // Deliberately NOT proven red: this pins behaviour #452 must not disturb. Its
  // three branches are what R5's "states which of the two records carries a
  // solved loadout" is satisfied by, and rewording them would drift from the
  // Save progress path that shares them.
  assert.strictEqual(overwriteConfirmText("Sook", false, false), "Update saved build “Sook”?");
  assert.ok(/Its saved loadout is replaced/.test(overwriteConfirmText("Sook", true, true)));
  assert.ok(/Its saved loadout is kept/.test(overwriteConfirmText("Sook", true, false)));
});

test("#453 U6 (R15/R16/KTD5): the notice jump OPENS the panel it scrolls to", () => {
  const body = fnBody(WIZARD_SRC, "function jumpFromNotice(target) {", 4);
  assert.ok(/scrollIntoView/.test(body), "it still scrolls the anchor into view");
  assert.ok(/\.open = true/.test(body),
    "…and opens the fold, which is what it never did — a control that moves the "
    + "viewport and changes nothing else is indistinguishable from one that failed");
  assert.ok(/querySelector\("input, select, button/.test(body),
    "focus lands on the panel's first control, not the wrapper div it used to target");
  assert.ok(/if \(!el\) return;/.test(body),
    "a missing anchor still no-ops rather than throwing (R17, unchanged)");
});

test("#453 U6 (KTD5): `open` is set as a property so ontoggle fires", () => {
  const body = fnBody(WIZARD_SRC, "function jumpFromNotice(target) {", 4);
  // The positive assertion first: without it this test is only a ban on a
  // spelling, which the pre-change tree satisfies by never opening the fold at
  // all — passing while the defect it describes is fully present.
  assert.ok(/fold\.open = true/.test(body), "the fold is opened by property assignment");
  assert.ok(!/setAttribute\("open"/.test(body),
    "the attribute form would skip ontoggle, leaving Save wrongly primary while a "
    + "second primary (Re-solve) is on screen (#431 U3 KTD7/R6)");
});

test("#453 U4 (R9): the chip overflow expands in place, by delegation", () => {
  assert.ok(/data-statmore/.test(WIZARD_SRC), "the expander is wired");
  const at = WIZARD_SRC.indexOf('e.target.closest("[data-statmore]")');
  assert.ok(at > 0, "…through the results box's click delegation");
  const near = WIZARD_SRC.slice(at, at + 400);
  assert.ok(/classList\.toggle\("is-expanded"\)/.test(near), "it toggles the row open");
  assert.ok(/aria-expanded/.test(near), "…and says so to assistive tech");
});

// ---- #518 U3: the rail's rename control -----------------------------------

test("#518: the rail offers a rename beside every saved build, named for screen readers", () => {
  const region = fnBody(WIZARD_SRC, "function railHTML(", 4);
  assert.ok(/data-railrename=/.test(region), "each row carries a rename control");
  assert.ok(/aria-label="rename /i.test(region),
    "…identified by which build it renames, not a bare pencil");
  assert.ok(/data-railload=/.test(region) && /data-raildel=/.test(region),
    "and it sits with the load and delete controls that were already there");
});

test("#518: a rename routes through the coordinator, never through the primitives", () => {
  // deleteCharacter + saveCharacter would drop the farming progress on the floor
  // — that is the cascade U2 exists to own.
  const region = fnBody(WIZARD_SRC, "function wireRail(", 4);
  assert.ok(/CharacterStore\.renameBuild\(/.test(region), "the coordinator is what the row calls");
  assert.ok(!/CharacterStore\.deleteCharacter\(/.test(region),
    "and the rail never reaches for the delete primitive to fake a rename");
});

test("#518: renaming the build you are EDITING moves the live state with it", () => {
  // The load-boundary discipline, at a boundary that did not exist before: any
  // per-character field a stale value could leak through has to move.
  const region = fnBody(WIZARD_SRC, "function wireRail(", 4);
  assert.ok(/state\.loadedName = /.test(region), "the rail's notion of which build is open");
  assert.ok(/state\.characterName = /.test(region), "the name the next autosave writes");
  assert.ok(/state\.nameReconciled = /.test(region),
    "and the warn-once flag, which would otherwise still be holding the old name");
});

test("#518: the live-state move is guarded on it BEING the loaded build", () => {
  // Renaming some other saved build must not re-point the player at it.
  const region = fnBody(WIZARD_SRC, "function wireRail(", 4);
  assert.ok(/state\.loadedName === |=== state\.loadedName/.test(region),
    "the assignments sit behind a comparison against the loaded name");
});

test("#518: a cancelled rename prompt writes nothing", () => {
  const region = fnBody(WIZARD_SRC, "function wireRail(", 4);
  const at = region.indexOf("railrename");
  assert.ok(at > 0, "the rename branch exists");
  const branch = region.slice(at);
  assert.ok(/=== null\)\s*return|== null\)\s*return/.test(branch),
    "a dismissed prompt returns before any store call");
  assert.ok(branch.indexOf("return") < branch.indexOf("CharacterStore.renameBuild"),
    "…and returns BEFORE the coordinator is reached");
});

test("#518: a rename refreshes the share picker so it cannot list a stale name", () => {
  const region = fnBody(WIZARD_SRC, "function wireRail(", 4);
  assert.ok(/renderSharePicker\(\)/.test(region), "the dropdown is re-rendered after the move");
});

test("#518: the collision refusal names the build already holding the name", () => {
  const msg = renameRefusalText({ reason: "collision", from: "Aurelia", to: "Bram" });
  assert.ok(msg.includes("Bram"), "the player is told WHICH name is taken");
  assert.ok(/nothing was changed/i.test(msg), "and that their build is untouched");
});

test("#518: an empty name and a vanished build each get their own refusal", () => {
  const empty = renameRefusalText({ reason: "empty", from: "Aurelia", to: "" });
  assert.ok(/needs a name/i.test(empty));
  assert.ok(/nothing was changed/i.test(empty));
  const gone = renameRefusalText({ reason: "missing", from: "Aurelia", to: "X" });
  assert.ok(gone.includes("Aurelia") && /no longer saved/i.test(gone));
});

test("#518: a failed rename that rolled back says nothing was changed", () => {
  const msg = renameRefusalText({ reason: "quota", stage: "build", rolledBack: true,
    from: "Aurelia", to: "Aurelia Mk2" });
  assert.ok(/nothing was changed/i.test(msg));
  assert.ok(!msg.includes("Aurelia Mk2") || !/farming/i.test(msg),
    "no claim about stranded progress when there is none");
});

test("#518: a failed rename whose ROLLBACK also failed says where the ticks went", () => {
  // The one case where "nothing was changed" would be a lie. It must not be
  // said, and the player needs to know the entry is reachable under Your data.
  const msg = renameRefusalText({ reason: "quota", stage: "build", rolledBack: false,
    from: "Aurelia", to: "Aurelia Mk2" });
  assert.ok(!/nothing was changed/i.test(msg), "the honest case does not claim a clean failure");
  assert.ok(msg.includes("Aurelia Mk2"), "it names where the progress ended up");
  assert.ok(/farming/i.test(msg) && /your data/i.test(msg),
    "…and where the player can clear it");
});

// ---- #518 U4: disclosing ticks a build did not earn ------------------------

test("#518: a build saved under a name that already has ticks discloses the count", () => {
  assert.strictEqual(farmingTakeover("Kestrel", false, 6, false), 6);
});

test("#518: an ordinary update of an existing build discloses nothing", () => {
  // The name was ALREADY a saved build, so its ticks are its own. Disclosing
  // here would fire on every autosave of every build that has ever farmed.
  assert.strictEqual(farmingTakeover("Kestrel", true, 6, false), 0);
});

test("#518: a name with no ticks, and an empty name, disclose nothing", () => {
  assert.strictEqual(farmingTakeover("Kestrel", false, 0, false), 0);
  assert.strictEqual(farmingTakeover("", false, 6, false), 0);
  assert.strictEqual(farmingTakeover("   ", false, 6, false), 0);
});

test("#518: the disclosure fires once per name, not once per save", () => {
  // Autosave saves on every navigation. A per-save disclosure is a
  // per-navigation disclosure.
  assert.strictEqual(farmingTakeover("Kestrel", false, 6, true), 0);
});

test("#518: the takeover sentence names the count and pluralizes it", () => {
  const many = farmingTakeoverText("Kestrel", 6);
  assert.ok(many.includes("Kestrel") && /6 farming ticks/.test(many));
  assert.ok(/not .*this build|were not made/i.test(many),
    "it says the ticks are not this build's work");
  const one = farmingTakeoverText("Kestrel", 1);
  assert.ok(/1 farming tick\b/.test(one), "singular at one");
});

test("#518: the save path consults the gate and never opens a dialog", () => {
  // THE GUARD for the no-modal decision. A build is saved on every navigation,
  // so a confirm here is the defect autosave removed when it narrowed
  // nameCollides. A later change that reaches for a modal goes red.
  const fn = fnBody(WIZARD_SRC, "function saveCurrentCharacter(", 4);
  assert.ok(/farmingTakeover\(/.test(fn), "the gate is consulted where the write happens");
  // Scoped to the TAKEOVER branch, not the whole save path: trySave legitimately
  // opens the overwrite confirm, which nameCollides already narrows so it cannot
  // fire on every autosave. This disclosure has no such narrowing — it is raised
  // by the save itself — so it must not block at all.
  const branch = fn.slice(fn.indexOf("farmingTakeover("));
  assert.ok(!/window\.confirm\(/.test(branch) && !/window\.alert\(/.test(branch),
    "nothing in the takeover branch blocks the player");
});

test("#518: the disclosure renders in the rail, with both answers", () => {
  const region = fnBody(WIZARD_SRC, "function railHTML(", 4);
  assert.ok(/farmingTakeoverText\(/.test(region), "the sentence is rendered where builds live");
  assert.ok(/data-railclearfarm=/.test(region), "…with a way to clear the ticks");
  assert.ok(/data-railkeepfarm=/.test(region), "…and a way to keep them, which is the default");
});

test("#518: clearing from the notice routes through the store that owns the key", () => {
  const region = fnBody(WIZARD_SRC, "function wireRail(", 4);
  assert.ok(/FarmingList\.clearProgress\(/.test(region),
    "not a hand-rolled write of a blob only farming.js documents");
});

test("#518: loading another build clears a takeover notice raised for the last one", () => {
  // The documented leak family: the state object outlives any one character, so
  // a per-character field with no unconditional reset on the load path stays
  // live from the previous build. A notice naming build A, still on screen under
  // build B, is exactly that — and it reads as B having inherited A's ticks.
  const region = fnBody(WIZARD_SRC, "function loadCharacter(", 4);
  assert.ok(/state\.farmingTakeover = null;/.test(region),
    "the notice is cleared on every load, beside the other per-character resets");
});

// ---------------------------------------------------------------------------
// #772 — the per-character leak, closed as a CLASS rather than as four fields.
//
// `state` outlives any one character. A key on `INPUT_KEYS` — the allowlist that
// decides what a save writes — with no unconditional assignment on the load path
// therefore stays live from the previous build, and the next save persists it
// into the loaded build's record. Four keys had no assignment: `pinnedAugments`
// (the reported case: pin an augment on one build, load a second, the pin is on
// the second too, and saving it makes that permanent), `excludedSets`,
// `ownedPacks` and `excludedTypes`.
//
// The prose above #518's takeover reset already named this family. Naming it is
// not a guard — the next input key added to `INPUT_KEYS` would leak in exactly
// the same silence. Both sides of "every saved input is reset on load" are
// readable here, so `AGENTS.md` says assert it rather than date it.

const { INPUT_KEYS } = require("../web/persist.js");

/** Keys on `INPUT_KEYS` that correctly have NO `state.<key> =` on the load path,
 *  each with the reason it is not a leak. Deliberately tiny and deliberately
 *  explicit: an exemption is a claim that a key is not per-character state, and
 *  every one of these is a save MARKER or a read-only legacy key rather than a
 *  field the wizard carries.
 *
 *  Asserted to be a SUBSET of INPUT_KEYS below, so a rename cannot leave a dead
 *  entry here quietly exempting nothing while the real key leaks. */
const LOAD_RESET_EXEMPT = {
  // #346 (U3) — read-only legacy: `rungFromInputs(i)` derives `state.craftingRung`
  // from it, and pickInputs no longer writes it. It is never live state.
  excludeCraftingSystems: "legacy input, folded into craftingRung by rungFromInputs",
  // #91 (U4/KTD8) and #348 (U7) — generation markers, not state. Each is READ off
  // the record (`!!i.utility_tier_aware`) to pick a healing branch, and stamped
  // unconditionally by pickInputs. There is no `state.utility_tier_aware`.
  utility_tier_aware: "save marker read by healUtilityTier; never held on state",
  utility_container_aware: "save marker read by healUtilityContainer; never held on state",
};

test("#772: every saved input is reset on the load path, or is a documented marker", () => {
  const region = fnBody(WIZARD_SRC, "function loadCharacter(", 4);
  const exempt = Object.keys(LOAD_RESET_EXEMPT);
  for (const k of exempt) {
    assert.ok(INPUT_KEYS.includes(k),
      `the exemption list names "${k}", which is not on INPUT_KEYS — a stale exemption ` +
      `hides nothing and reads as coverage`);
  }
  const leaking = INPUT_KEYS
    .filter((k) => !exempt.includes(k))
    .filter((k) => !new RegExp(`state\\.${k}\\s*=`).test(region));
  assert.deepStrictEqual(leaking, [],
    `these saved inputs are never assigned in loadCharacter, so they stay live from the ` +
    `previously loaded build and the next save writes them into this one's record: ` +
    `${leaking.join(", ")}`);
});

test("#772: the four reported leaks each restore with an explicit absent-to-default branch", () => {
  const region = fnBody(WIZARD_SRC, "function loadCharacter(", 4);
  // Not merely "assigned" — assigned from the RECORD, with the absent branch
  // written out. `state.pinnedAugments = []` would pass the sweep above while
  // silently discarding a pin the player saved, which is the opposite defect.
  for (const k of ["pinnedAugments", "excludedSets", "ownedPacks", "excludedTypes"]) {
    assert.ok(new RegExp(`state\\.${k} = [^;]*\\bi\\.${k}\\b`, "s").test(region),
      `${k} must be restored FROM the saved record, not just cleared`);
  }
  // `ownedPacks` is the one nullable member: `null` means the pack question was
  // never answered, which filters nothing, while `[]` means the player owns none.
  // Collapsing them would empty the roster for every save written before #246.
  const packs = /state\.ownedPacks = [\s\S]*?;/.exec(region);
  assert.ok(packs && /:\s*null;/.test(packs[0]),
    "an absent ownedPacks must load as null (no filter), never as an empty list");
  // The three string arrays sanitize at the boundary, like pinnedSets/blocklist:
  // a hand-edited backup can carry non-strings, and those render as ghost rows
  // the strict-equality removers can never delete.
  for (const k of ["pinnedAugments", "excludedSets", "ownedPacks"]) {
    const m = new RegExp(`state\\.${k} = [\\s\\S]*?;`).exec(region);
    assert.ok(m && /typeof x === "string"/.test(m[0]),
      `${k} must sanitize its elements at the load boundary`);
  }
});

test("#772: pickInputs round-trips the four keys, so the restore has something to read", () => {
  // The other half of the contract, and the reason the sweep above is not enough
  // on its own: a key restored on load but dropped on save reads exactly like the
  // leak it replaced — the pin survives until you reload, then vanishes.
  const { pickInputs } = require("../web/persist.js");
  const out = pickInputs({
    pinnedAugments: ["Deconstructor"],
    excludedSets: ["Quickblade"],
    ownedPacks: ["Isle of Dread"],
    excludedTypes: { "Constitution||Quality": { stat: "Constitution", bonus_type: "Quality" } },
  }, "Leaky");
  assert.deepStrictEqual(out.pinnedAugments, ["Deconstructor"]);
  assert.deepStrictEqual(out.excludedSets, ["Quickblade"]);
  assert.deepStrictEqual(out.ownedPacks, ["Isle of Dread"]);
  assert.deepStrictEqual(out.excludedTypes,
    { "Constitution||Quality": { stat: "Constitution", bonus_type: "Quality" } });
});

// ---------------------------------------------------------------------------
// #773 — the wizard's side of player-authored items: the load-boundary
// sanitizer, the uid allocator, and the panel's wiring.

const W772 = require("../web/wizard.js");
const CI772 = require("../web/custom-items.js");

test("#773: the load boundary keeps an entry it cannot validate, and repairs its uid", () => {
  // The rule every saved list in this app follows: an entry the current build
  // cannot honour is LABELLED, never dropped. Dropping it would make a saved item
  // vanish on reload, which is indistinguishable from never having saved it.
  const out = W772.restoreCustomItems([
    { uid: 3, name: "Fine", slot: "Ring", ml: 30, affixes: [{ stat: "Constitution", bonus_type: "Quality", value: 3 }] },
    { name: "No uid", slot: "Ring", ml: 30, affixes: [] },
    { uid: 3, name: "Duplicate uid", slot: "Ring", ml: 30, affixes: [] },
    { uid: "junk", name: "Bad uid", slot: "Ring", ml: 30, affixes: [] },
  ]);
  assert.strictEqual(out.length, 4, "nothing is dropped");
  const uids = out.map((e) => e.uid);
  assert.strictEqual(new Set(uids).size, 4, `uids must be unique; got ${uids.join(", ")}`);
  for (const u of uids) assert.ok(Number.isInteger(u) && u >= 1, `bad uid ${u}`);
});

test("#773: the load boundary sanitizes types, so a hand-edited backup cannot make a ghost row", () => {
  // persist.js's stated reason for sanitizing at the READ boundary: a bad row
  // stored back into localStorage outlives the session that produced it.
  const [e] = W772.restoreCustomItems([{
    uid: 1, name: 42, slot: null, type: undefined, ml: "30",
    augments: ["Red", 7, "", null],
    affixes: [{ stat: 5, bonus_type: null, value: "3" }],
  }]);
  assert.strictEqual(typeof e.name, "string");
  assert.strictEqual(typeof e.slot, "string");
  assert.strictEqual(typeof e.type, "string");
  assert.strictEqual(e.ml, 30);
  assert.deepStrictEqual(e.augments, ["Red", "7"], "empties dropped, everything else a trimmed string");
  assert.strictEqual(typeof e.affixes[0].stat, "string");
  assert.strictEqual(typeof e.affixes[0].bonus_type, "string");
});

test("#773: a non-object row is discarded rather than becoming an unnamed ghost", () => {
  assert.deepStrictEqual(W772.restoreCustomItems(["nope", null, 7, []]), []);
  assert.deepStrictEqual(W772.restoreCustomItems(null), []);
  assert.deepStrictEqual(W772.restoreCustomItems(undefined), []);
});

test("#773: the next uid is one past the highest in use, never the list length", () => {
  // Derived from the list, not persisted: a saved counter and a saved list can
  // disagree, and only the list is the truth about which ids are taken. Keying
  // on length would re-issue a uid after a delete and move a pin onto another item.
  assert.strictEqual(W772.nextCustomUid([]), 1);
  assert.strictEqual(W772.nextCustomUid([{ uid: 1 }, { uid: 9 }]), 10);
  assert.strictEqual(W772.nextCustomUid([{ uid: 4 }]), 5, "not 2 — the length is not the answer");
  assert.strictEqual(W772.nextCustomUid(null), 1);
});

test("#773: isPlayerAuthored reads the marker, and agrees with the module", () => {
  const rec = CI772.toVariant({ uid: 1, name: "Mine", slot: "Ring", ml: 30, augments: [],
    affixes: [{ stat: "Constitution", bonus_type: "Quality", value: 3 }] });
  assert.strictEqual(W772.isPlayerAuthored(rec), true);
  assert.strictEqual(W772.isPlayerAuthored({ variant_id: "Mine (yours)" }), false,
    "a name-shaped impostor with no marker is not player-authored");
  assert.strictEqual(W772.isPlayerAuthored(null), false);
});

test("#773: the solve pool is widened at ONE seam, and browse is not touched", () => {
  // `poolItems()` is the whole contract: every surface that offers, resolves or
  // explains an item reads it, and `dataset.items` is never mutated. A second,
  // divergent widening is the bug this asserts against — a custom item the pin
  // search cannot find is one that cannot be forced into a slot, which is the
  // reported use case.
  const src = WIZARD_SRC;
  assert.ok(/function poolItems\(\)/.test(src), "the seam exists");
  assert.ok(/return mine\.length \? \(dataset\.items \|\| \[\]\)\.concat\(mine\)/.test(src),
    "…and it CONCATENATES rather than mutating dataset.items");
  // The pin flow must read it: both the search that offers items and the lookup
  // that resolves a saved pin.
  const pinResolve = srcBetween(src, "const itemByPinId =", "\n", "itemByPinId");
  assert.ok(/poolItems\(\)/.test(pinResolve),
    "a pinned custom item must resolve, or the pin list shows it as a lost id");
  assert.ok(/filterVariants\(poolItems\(\)/.test(src),
    "the pin search must offer the player's own items");
});

test("#773: the owned pool appends the player's items AFTER its filter, never through it", () => {
  // A Trove export lists what the CATALOG knows the player has. An item they
  // typed in is owned by construction and by definition absent from that export,
  // so filtering it would delete exactly the gear inventory mode exists to include.
  const fn = fnBody(WIZARD_SRC, "function candidateItems(", 4);
  const owned = fn.slice(fn.indexOf("ownedPoolAdmits"));
  assert.ok(/\.concat\(customVariants\(\)\)/.test(owned),
    "the owned branch appends the custom items after the filter");
});

test("#773: deleting a described item takes its pin with it", () => {
  // A pin naming a deleted item is a slot constraint pointing at nothing, which
  // slotConstraintBodies documents as a SILENT no-op — the solve would quietly
  // stop honouring a pin the player can no longer see or remove.
  const region = srcBetween(WIZARD_SRC, "data-custom-rm]", "renderCustomList(); renderCustomForm();", "delete handler");
  assert.ok(/removePinFrom\(/.test(region), "the delete removes the pin");
  assert.ok(/Object\.keys\(state\.slotConstraints/.test(region),
    "…in whichever slot holds it, since a weapon can be pinned to either hand");
});

test("#773: renaming a described item MIGRATES its pin rather than stranding it", () => {
  // The cost of making the id the display name, paid where it is incurred. Named
  // in custom-items.js's header as the reason the opaque id was rejected.
  const region = srcBetween(WIZARD_SRC, "data-custom-save]", "renderPinList();", "save handler");
  assert.ok(/M\.customId\(before\)/.test(region), "the OLD id is computed from the pre-edit entry");
  assert.ok(/applyPinId\(/.test(region) && /removePinFrom\(/.test(region),
    "and the pin is moved, not merely dropped");
});

test("#773: nothing reaches the saved list until it validates", () => {
  // So the pool can never contain a half-typed item, and abandoning an edit
  // cannot corrupt the saved entry. The draft lives outside state.customItems.
  const region = srcBetween(WIZARD_SRC, "data-custom-save]", "renderPinList();", "save handler");
  const validateAt = region.indexOf("M.validateEntry(");
  const writeAt = region.indexOf("state.customItems =");
  assert.ok(validateAt > 0 && writeAt > validateAt,
    "the write to state.customItems must come after the validation, not before it");
  assert.ok(/if \(!v\.ok\)/.test(region) && /d\.errors = v\.errors/.test(region),
    "and a refusal renders the reasons rather than failing silently");
});

test("#773: the draft is session state and is NOT on the saved-input allowlist", () => {
  // Which item you are part-way through describing is a fact about this session,
  // not about the build — the same rule `loadedName` follows.
  const { INPUT_KEYS: IK772 } = require("../web/persist.js");
  assert.ok(IK772.includes("customItems"), "the LIST is saved");
  assert.ok(!IK772.includes("customDraft"), "the DRAFT is not");
  assert.ok(!IK772.includes("customUid"), "nor the uid counter, which is derived on load");
});

// ---------------------------------------------------------------------------
// #548 — the quota wording. The old text was "Storage full — remove some saves."
// It named the wrong thing: four saved builds are ~150 KB of a ~5 MB budget,
// about 3%, while the version store had grown without a cap. Following that
// instruction deleted deliberate work and freed almost nothing.

test("#548: the quota message no longer tells the player to delete their builds", () => {
  const msg = saveErrorText("quota");
  assert.ok(!/remove some saves/i.test(msg),
    "the old wording pointed at the smallest consumer of the budget");
  assert.ok(/version history/i.test(msg),
    "it must say the reclaim already happened, or the advice reads as untried");
  assert.ok(/Your data/i.test(msg),
    "and point at the surface that can actually show what is stored");
  // The other branches are untouched.
  assert.strictEqual(saveErrorText("no-name"), "Name this build first.");
  assert.strictEqual(saveErrorText("whatever"), "Could not save.");
});

test("#548: a save that cost history says so, and a normal one stays quiet", () => {
  assert.strictEqual(saveOkText("Tank", 0), "Saved \u201CTank\u201D.",
    "the ordinary case must not grow a caveat it did not earn");
  assert.strictEqual(saveOkText("Tank", undefined), "Saved \u201CTank\u201D.",
    "an absent count is not a reclaim");

  const one = saveOkText("Tank", 1);
  assert.ok(/1 automatic version snapshot was cleared/.test(one), one);
  const many = saveOkText("Tank", 37);
  assert.ok(/37 automatic version snapshots were cleared/.test(many), many);
  for (const m of [one, many]) {
    assert.ok(/Named versions were kept/.test(m),
      "silently shortening history is the same defect class as the message this replaced");
    // Not `.indexOf("\u2026")`: the source-slice guard above scans this file for that
    // shape and requires the literal to resolve in a web/ source. This is a
    // prefix check on a rendered message, not a slice marker.
    assert.ok(/^Saved \u201CTank\u201D/.test(m), "it is still a success message");
  }
});

// ---------------------------------------------------------------------------
// #539 — the set pin's control surface. Ranking the stats a set grants does not
// force it; pinning the set does.

const _ds539 = {
  augment_set_defs: { "Cruel Cut": {}, Quickblade: {}, "Dusk Raider": {} },
  membership_set_defs: { "Dread Stalker": {} },
  items: [{ parsed_set_bonuses: [{ set: "Legendary Shaman's Fury", pieces_required: 2, affixes: [{ stat: "X" }] }] },
          { parsed_set_bonuses: [{ set: "No Tier", pieces_required: null, affixes: [] }] }],
};

test("#539: the pinnable list spans all three ways a set reaches the solve", () => {
  assert.deepStrictEqual(pinnableSets(_ds539),
    ["Cruel Cut", "Dread Stalker", "Dusk Raider", "Legendary Shaman's Fury", "Quickblade"],
    "Set Augments, craftable memberships, and gear sets carrying a real tier");
  assert.ok(!pinnableSets(_ds539).includes("No Tier"),
    "a set with no piece threshold cannot be required — there is nothing to satisfy");
  assert.deepStrictEqual(pinnableSets(null), [], "no dataset is an empty list, not a throw");
});

test("#539: add is idempotent and reports what it actually added", () => {
  assert.deepStrictEqual(addSetPins([], ["Cruel Cut"]), { list: ["Cruel Cut"], added: ["Cruel Cut"] });
  assert.deepStrictEqual(addSetPins(["Cruel Cut"], ["Cruel Cut"]),
    { list: ["Cruel Cut"], added: [] }, "a duplicate changes nothing and says so");
  assert.deepStrictEqual(addSetPins(["Cruel Cut"], ["Quickblade", ""]).list, ["Cruel Cut", "Quickblade"]);
  assert.deepStrictEqual(addSetPins(null, null), { list: [], added: [] });
});

test("#539: remove takes one pin and leaves the rest", () => {
  assert.deepStrictEqual(removeSetPin(["A", "B", "C"], "B"), ["A", "C"]);
  assert.deepStrictEqual(removeSetPin(["A"], "Z"), ["A"], "removing an absent pin is a no-op");
});

test("#539: a pin naming a vanished set is LABELLED, never dropped", () => {
  // Same contract blockStale has: an upstream rename must not silently delete a
  // constraint the player set, because the rename may be reverted.
  assert.deepStrictEqual(setPinStale(["Cruel Cut", "Renamed Away"], _ds539), ["Renamed Away"]);
  assert.deepStrictEqual(setPinStale([], _ds539), []);
});

test("#539: the slow warning fires on Set Augments, and only from two", () => {
  // Measured: ~41s for four pinned Set Augments against a ~6.5s baseline. A gear
  // set is nearly free, because its pieces are items the pool already carries
  // rather than copies minted per host — so it must NOT trigger the warning.
  assert.strictEqual(setPinSlowNotice([], _ds539), "");
  assert.strictEqual(setPinSlowNotice(["Cruel Cut"], _ds539), "", "one is not slow enough to warn about");
  assert.strictEqual(setPinSlowNotice(["Legendary Shaman's Fury", "Dread Stalker"], _ds539), "",
    "gear sets and memberships are cheap; warning about them would be crying wolf");

  const two = setPinSlowNotice(["Cruel Cut", "Quickblade"], _ds539);
  assert.ok(/2 pinned Set Augments/.test(two), two);
  assert.ok(/has not stalled/.test(two),
    "the point of the warning is that a long solve is not a hang");
  assert.ok(/3 pinned Set Augments/.test(
    setPinSlowNotice(["Cruel Cut", "Quickblade", "Dusk Raider"], _ds539)));
});

// ---------------------------------------------------------------------------
// #689 — combat style JOINS the character gate.
//
// An unset style meant UNCONSTRAINED (`buildQuery`: "Empty arrays / unset style
// => unconstrained"), and every off-hand gate in web/weapon-taxonomy.js keys on
// the style. So a player who declared Two Weapon Fighting and picked no style was
// handed whatever scored, tower shields included — a loadout byte-identical to an
// explicit Sword & Board request, and one the declared feat cannot be used with.
// Reported 2026-09-03; the reproduction is in data/bug_reports.txt.
// ---------------------------------------------------------------------------

test("#689: an unset style blocks the character step, on the style key alone", () => {
  const st = { characterName: "Sook", race: "Human", ml: 34, armor: "light" };
  assert.deepStrictEqual(missingRequired(st), ["style"],
    "isolated: every other required field is answered, so only style can be reported");
  assert.ok(!canAdvance("character", st), "the gate is ENFORCED, not merely displayed");
  assert.ok(/[Cc]ombat style/.test(missingRequiredMessage(st)), missingRequiredMessage(st));
});

test("#689: every offered style satisfies the gate", () => {
  // No exemption exists for style, unlike armor's Forged one, so the gate must be
  // satisfiable by every option the wizard actually offers — otherwise it is a gate
  // some player can never pass.
  const WT = require("../web/weapon-taxonomy.js");
  const styles = (WT.STYLES || WT.WeaponTaxonomy && WT.WeaponTaxonomy.STYLES) || [];
  assert.ok(styles.length >= 6, `expected the six styles, got ${styles.length}`);
  for (const s of styles) {
    assert.ok(canAdvance("character",
      { characterName: "Sook", race: "Human", ml: 34, armor: "light", style: s.id }),
      `${s.id} must satisfy the gate`);
  }
});

test("#689: style is required of the Forged too — only ARMOR carries an exemption", () => {
  for (const race of ["Warforged", "Bladeforged"]) {
    assert.deepStrictEqual(
      missingRequired({ characterName: "Sook", race, ml: 34, armor: "" }), ["style"],
      `${race} is exempt from armor and NOT from style`);
  }
});

test("#689: style is reported after armor, matching the on-screen order", () => {
  // `missingRequired` doubles as the scroll-to-first-missing order.
  assert.deepStrictEqual(
    missingRequired({ characterName: "", race: "", ml: 0, armor: "", style: "" }),
    ["name", "ml", "race", "armor", "style"]);
});

test("#689: a record saved without a style is flagged on load", () => {
  // Loading lands on `priorities` or `results` (stepOnLoad), so a saved build never
  // passes through the character gate. Without this flag the new requirement would
  // do nothing at all for existing characters — they would go on solving
  // unconstrained forever, which is the reported defect.
  assert.strictEqual(styleMissingOnLoad({ ml: 34, armor: "light" }), true);
  assert.strictEqual(styleMissingOnLoad({ ml: 34, style: "" }), true);
  assert.strictEqual(styleMissingOnLoad({ ml: 34, style: "sword-board" }), false);
  assert.strictEqual(styleMissingOnLoad(undefined), true, "an absent record reads as missing");
});

test("#689: the load flag raises a banner, ranked below the TWF migration", () => {
  assert.strictEqual(resolveBannerPrimary({ styleMissing: true }), "wz-stylemig");
  assert.strictEqual(resolveBannerPrimary({ styleMissing: true, twfMigrated: true }), "wz-twfmig",
    "the TWF migration also changes the off hand and is the more specific statement");
  assert.strictEqual(resolveBannerPrimary({ styleMissing: false }), null);
  assert.ok(resolveBannerShowing({ styleMissing: true }));
});

// ---- #744 / #747 — priority reordering and bound discoverability -----------
// `S` is scoped to the U4 block above, so bind the sentinel again here rather
// than depending on a name defined several hundred lines away.
const SENT = require("../web/model.js").UTILITY_SENTINEL;

test("#744: movePriority is pure, and top/bottom saturate rather than reject", () => {
  const { movePriority } = require("../web/wizard.js");
  const list = ["A", "B", "C", "D"];
  assert.deepStrictEqual(movePriority(list, 3, 0), ["D", "A", "B", "C"], "to the top");
  assert.deepStrictEqual(movePriority(list, 0, Infinity), ["B", "C", "D", "A"], "to the bottom");
  assert.deepStrictEqual(list, ["A", "B", "C", "D"], "input untouched");
  // Saturating is what lets a caller say "top"/"bottom" without knowing the list.
  assert.deepStrictEqual(movePriority(list, 2, -99), ["C", "A", "B", "D"]);
  assert.deepStrictEqual(movePriority(list, 1, 99), ["A", "C", "D", "B"]);
  assert.deepStrictEqual(movePriority(list, 1, 1), ["A", "B", "C", "D"], "a no-op move");
});

test("#744: a one-step move is exactly the swap the buttons used to do", () => {
  // The unification is only safe if it is behaviour-preserving for the adjacent
  // case. Assert that against a hand-written swap rather than trusting it.
  const { movePriority } = require("../web/wizard.js");
  const base = ["A", "B", "C", "D"];
  for (let i = 0; i < base.length; i++) {
    for (const d of [-1, 1]) {
      const j = i + d;
      if (j < 0 || j >= base.length) continue;
      const swapped = base.slice();
      [swapped[i], swapped[j]] = [swapped[j], swapped[i]];
      assert.deepStrictEqual(movePriority(base, i, j), swapped,
        `move ${i}->${j} must equal the old swap`);
    }
  }
});

test("#744: the pinned Utility sentinel is the bottom, and cannot be displaced", () => {
  const { movePriority, lastRankedIndex } = require("../web/wizard.js");
  const withPin = ["A", "B", "C", SENT];
  assert.strictEqual(lastRankedIndex(withPin), 2, "one above the sentinel");
  assert.strictEqual(lastRankedIndex(["A", "B"]), 1, "no sentinel: the true end");
  assert.strictEqual(lastRankedIndex([SENT]), -1, "sentinel only: nothing ranked");
  // "Send to bottom" lands ABOVE the sentinel, never below it.
  assert.deepStrictEqual(movePriority(withPin, 0, Infinity), ["B", "C", "A", SENT]);
  // A drop aimed AT the sentinel row clamps the same way (#348 U6/R1).
  assert.deepStrictEqual(movePriority(withPin, 0, 3), ["B", "C", "A", SENT]);
  // And the sentinel itself is not movable through this path.
  assert.deepStrictEqual(movePriority(withPin, 3, 0), withPin, "sentinel refuses to move");
});

test("#744: movePriority refuses an out-of-range or non-integer source", () => {
  const { movePriority } = require("../web/wizard.js");
  const list = ["A", "B"];
  for (const bad of [-1, 2, 99, 1.5, NaN, null, undefined, {}]) {
    assert.deepStrictEqual(movePriority(list, bad, 0), list,
      `source ${String(bad)} must be refused`);
  }
  // A numeric STRING is coerced on purpose, not refused: the call sites read
  // `dataset` attributes, and being strict here would make the primitive
  // unusable from the markup it exists to serve.
  assert.deepStrictEqual(movePriority(list, "1", 0), ["B", "A"], "a numeric string is accepted");
  assert.deepStrictEqual(movePriority(null, 0, 0), [], "a non-array is an empty list");
  // A NaN destination must do NOTHING. Saturating it would reorder the list on
  // what is really a bug upstream — the drop path builds `to` from a dataset
  // attribute, so an unparseable one is silent corruption, not "move to top".
  for (const bad of [NaN, undefined, "x", {}]) {
    assert.deepStrictEqual(movePriority(list, 0, bad), list,
      `destination ${String(bad)} must be a no-op`);
  }
  assert.deepStrictEqual(movePriority(list, 0, Infinity), ["B", "A"], "but Infinity still means bottom");
});

test("#744 (re-ratified by #745): every ranked row renders six controls, disabled at the ends", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const ctl = srcBetween(src, "function reorderControlsHTML", "\n    }", "#744 controls");
  // #745 added the link toggle as a sixth control. It carries its state on
  // aria-pressed (which also drives the pressed style) and is disabled on the
  // first ranked row, which has nothing above it to link to.
  for (const d of ["link", "top", "up", "down", "bottom", "del"]) {
    assert.ok(ctl.includes(`b("${d}"`), `the ${d} control is rendered`);
  }
  assert.ok(/b\("link", "⛓", linked \? "unlink from the row above" : "link to the row above", atTop, ` aria-pressed="\$\{linked\}"`\)/.test(ctl),
    "the link toggle states which way it will go, carries aria-pressed, and is off at the top");
  // The disabled rule comes from the shared helper, not a re-spelled predicate.
  assert.ok(ctl.includes("lastRankedIndex(state.priorities)"),
    "the bottom is asked for, never recomputed inline");
  assert.ok(!/priorities\[i \+ 1\] === _utilitySentinel/.test(ctl),
    "the old inline sentinel test is gone, not duplicated beside the helper");
  // Every button says what it does to BOTH a screen reader and a mouse hover.
  assert.ok(/aria-label="\$\{label\}" title="\$\{label\}"/.test(ctl),
    "aria-label and title come from one string, so they cannot drift");
});

test("#744: the click handler and the drop handler share one reorder primitive", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  // No swap survives anywhere in the file: a second reorder path is exactly the
  // drift this unification removed.
  assert.ok(!/\[state\.priorities\[i [-+] 1\], state\.priorities\[i\]\] =/.test(src),
    "no hand-written swap remains");
  assert.ok(!/state\.priorities\.splice\(to, 0, m\)/.test(src),
    "the drop handler no longer splices directly");
  // #745 — the five sites now go through the GROUP primitive, and NONE bypass
  // it: a direct movePriority on state would move one member out of its block.
  assert.strictEqual((src.match(/movePriorityGroup\(state\.priorities, state\.priorityLinks/g) || []).length, 5,
    "four buttons plus the drop handler, all through movePriorityGroup");
  assert.strictEqual((src.match(/movePriority\(state\.priorities/g) || []).length, 0,
    "and nothing reaches around it to move a single row");
});

test("#747: both bounds carry a visible label naming the concept", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const bounds = srcBetween(src, `<span class="wz-bounds">`, "${ceilingHintHTML(stat)}", "#747 bounds");
  // The words are the point: `max` alone is the one nobody guesses, which is how
  // two players in one thread worked around this control without finding it.
  assert.ok(/Min <em>floor<\/em>/.test(bounds), "the floor box is labelled on screen");
  assert.ok(/Max <em>cap<\/em>/.test(bounds), "the cap box is labelled on screen");
  assert.ok(!/placeholder="max"/.test(bounds),
    "`max` is no longer carrying the explanation alone as a placeholder");
});

test("#747: an active cap is named in the collapsed summary, beside Required", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf-8");
  const sum = srcBetween(src, "function advSummaryHTML", "\n    }", "#747 summary");
  assert.ok(/wz-adv-cap/.test(sum), "the cap has a summary chip");
  assert.ok(/adv\.cap != null/.test(sum), "and it is driven by the model's cap, not a second flag");
  // A floor already reads as "Required" there; naming it twice would be two
  // labels for one fact, so only the cap gets a number.
  assert.ok(/adv\.required/.test(sum), "Required is still the floor's word");
});

test("#773/#774/#795: the effect picker offers only names the form will accept", () => {
  // The invariant is unchanged and the mechanism is not. #773 filtered a free-text
  // datalist; since #795 the picker is a SELECT built from the placement table, so
  // "offer" now means "appears in some menu of some item type". Offering a name and
  // then refusing it is still the worst version of a picker, and a name is still
  // acceptable in either form — a typed magnitude or an on/off flag. Only the
  // untyped-only third kind is refused.
  const v = pickerVocabulary(realData);
  const CI = require("../web/custom-items.js");
  const placements = realData.essence_placements;
  const ctx = { vocab: v, placements };
  const offered = new Set();
  for (const group of Object.keys(placements.groups)) {
    for (const menu of ["Prefix", "Suffix", "Extra"]) {
      for (const row of CI.effectsFor(group, menu, 36, ctx)) offered.add(row.stat);
    }
  }
  assert.ok(offered.size > 50, `a real list, not an empty one: ${offered.size}`);
  const wrong = [...offered].filter((s) => !canDeclareCredit(s, v) && !isPresenceOnly(s, v));
  assert.deepStrictEqual(wrong, [],
    `these are offered but would be refused: ${wrong.slice(0, 8).join(", ")}`);
  // Strictly narrower than the priority picker's list: the bench can only offer
  // what the game lets you craft, which is a subset of what you can rank.
  const all = datalistStats(v);
  assert.ok(offered.size < all.length, "the bench's list is the narrower of the two");
  assert.ok(![...offered].some((s) => /Utility effects/i.test(s)), "the sentinel is not an effect");
  // And the stats the reported items actually carry are all there.
  for (const s of ["Assassinate", "Armor-Piercing", "Constitution", "Doublestrike"]) {
    assert.ok(offered.has(s), `${s} must be offerable on a described item`);
  }
});

test("#817: the bonus-type control reads as reporting, not choosing", () => {
  // The mechanic FIXES an enchantment's bonus type; the tool asks only because
  // the wiki publishes it for 22 of 157 effects. Presented as a bare "Bonus
  // type…" dropdown over ~25 options, a data gap read as a design choice — and
  // the asymmetry made it worse: the Mark of House Cannith menu is 95% filled in
  // (it holds the Insightful effects #815 typed) while Prefix and Suffix are 24%
  // and 17%, so the other two looked broken rather than unsourced.
  const form = fnBody(WIZARD_SRC, "function renderCustomForm(", 4);
  assert.ok(!/">Bonus type/.test(form),
    "the placeholder must not present a data gap as a free choice");
  assert.ok(/Type on your item/.test(form), "…it asks what the item shows");
  // And the help must say WHY, or the control is just differently worded.
  assert.ok(/read it off your item/i.test(form), "the help tells the player where to look");
  assert.ok(/not yours to choose/i.test(form), "…and that the mechanic fixes it");
  // Still discloses that a supplied value is theirs — #808's obligation survives.
  assert.ok(/marked as your own/i.test(form), "a supplied type is still disclosed as theirs");
});

test("#808: the panel names the mechanic, and its disclosure covers both halves", () => {
  // The fold was titled "Items you own that this tool does not" until #808 - a
  // description of the MOTIVATION, from #773, when the form took free-form
  // effects. Since #795 it is an Essence Crafting bench, and a player looking for
  // Cannith or Essence crafting had no reason to open it.
  const pool = srcBetween(WIZARD_SRC, 'poolFold("custom"', 'poolFold("pin"', "custom pool fold");
  assert.ok(/Essence Craft/i.test(pool), "the fold must name the mechanic");
  // Findability in the other direction: Essence Crafting IS Cannith Crafting
  // (U79, sourced in #797), and the only player report on file says "CC rings".
  // The old copy named the two as if they were different systems.
  assert.ok(/Cannith/i.test(pool), "…and carry the name players still search for");
  assert.ok(!/Items you own that this tool does not/.test(pool), "the old title is gone");

  // The disclosure must describe BOTH halves. It used to say flatly "These
  // numbers are yours, not wiki-sourced", which stopped being true when #795
  // began filling sourced placements and #799 began applying the automatic
  // Enhancement Bonus - it under-claimed the tool and contradicted the ✓ legend.
  assert.ok(!/These numbers are yours, not wiki-sourced/.test(pool),
    "the flat 'none of this is sourced' claim is wrong since #795/#799");
  // #810 split the provenance three ways — magnitude, bonus type, neither — so
  // the copy has to say that the LEVEL drives the numbers, not just that "the
  // wiki fills some things in".
  assert.ok(/minimum level sets the numbers/i.test(pool),
    "it must say the level drives the magnitudes");
  assert.ok(/crafting table publishes/i.test(pool), "…and which half the wiki fills");
  assert.ok(/Anything you supply is yours/i.test(pool), "…and which half is the player's");
  // The provable-answer framing is the REASON the split matters, so it stays.
  assert.ok(/provable/i.test(pool), "the provenance rationale is kept");
});

test("#795: the bench renders a select per menu, not a free-text effect field", () => {
  // #773 rendered a free-text input over its own datalist, and the guard here was
  // that the datalist had to be rendered on the same step — `wz-stats` lives in
  // stepPriorities() and a step renders only its own body, so pointing at it gave
  // an input with no suggestions while the help text said to pick from the list.
  //
  // #795 removes the failure mode rather than guarding it: a <select> built from
  // the placement table cannot offer a name that is not in it, and cannot be typed
  // into at all. So the assertion moves to the property that replaced it.
  const form = fnBody(WIZARD_SRC, "function renderCustomForm(", 4);
  // The attribute AND the element. Checking only `list="…"` left the orphaned
  // `<datalist id="wz-custom-stats">` in place, still interpolating the deleted
  // `statOpts`, and the form threw the moment a player opened it — green tests,
  // dead panel. Found by opening it in a browser, which is why that step is not
  // optional for a UI change.
  assert.ok(!/wz-custom-stats/.test(form), "no free-text effect datalist remains, element or attribute");
  assert.ok(!/data-custom-stat=/.test(form), "…and no stat input to type a name into");
  assert.ok(!/statOpts/.test(form), "…and nothing still references the deleted options list");
  assert.ok(/data-custom-effect=/.test(form), "each menu renders a picker");
  assert.ok(/M\.effectsFor\(/.test(form), "…whose options come from the placement table");
  assert.ok(/M\.menusFor\(/.test(form), "…and whose menus come from the item's own group");
  assert.ok(/M\.essenceGroupFor\(/.test(form), "…which is decided by slot and type");
});

test("#773: loading another build clears a half-typed item, like every other per-character reset", () => {
  // The #772 family again, in the one place this feature could rejoin it: a
  // draft open on build A, still on screen under build B, adds A's item to B on
  // save. Asserted here rather than waiting for the report, because the whole
  // point of #772's guard is that naming a leak family does not close it.
  const region = fnBody(WIZARD_SRC, "function loadCharacter(", 4);
  assert.ok(/customDraft = null;/.test(region),
    "the draft is cleared on every load, beside blockStage and farmingTakeover");
});

// ---------------------------------------------------------------------------
// #774 — on/off effects reach the panel: the picker offers them, the row changes
// shape for them, and the load boundary keeps the marker that says which kind a
// stored effect is.

test("#774/#795: the bench offers on/off effects, and still refuses untyped-only", () => {
  // #773 filtered to stats that take a bonus type and a number, which excluded
  // every flag; widening that was the visible half of #774. Under #795 the test
  // is over the PLACEMENT table, because an on/off effect no item type can host
  // is not something this form can offer or refuse — it is simply not craftable.
  const v = pickerVocabulary(realData);
  const CI = require("../web/custom-items.js");
  const placements = realData.essence_placements;
  const ctx = { vocab: v, placements };
  const offered = new Set();
  for (const group of Object.keys(placements.groups)) {
    for (const menu of ["Prefix", "Suffix", "Extra"]) {
      const host = group === "Armors" ? { type: "Heavy armor", arcane_spell_failure: 35 } : null;
      for (const row of CI.effectsFor(group, menu, 36, ctx, host)) offered.add(row.stat);
      if (group === "Armors" && menu === "Prefix") {
        assert.ok(!CI.effectsFor(group, menu, 36, ctx).some(row => row.stat === "Twilight"),
          "an unspecified blank cannot establish Twilight eligibility");
      }
    }
  }
  // Every presence-only stat that IS a placement must be offered. The qualifier is
  // the whole difference from the pre-#795 version of this test.
  const craftablePresence = new Set();
  for (const menus of Object.values(placements.groups)) {
    for (const rows of Object.values(menus)) {
      for (const row of rows) {
        if (row.rankable && isPresenceOnly(row.stat, v) && !canDeclareCredit(row.stat, v)) {
          craftablePresence.add(row.stat);
        }
      }
    }
  }
  assert.ok(craftablePresence.size > 5, "a real craftable-presence population");
  const missing = [...craftablePresence].filter((s) => !offered.has(s));
  assert.deepStrictEqual(missing, [],
    `these on/off effects are craftable but not offered: ${missing.slice(0, 8).join(", ")}`);
  // The untyped-only third kind is still refused by validateEntry, so it must stay
  // out — offering it would be the exact defect #773's filter was added to fix.
  const untypedOffered = [...(v.untypedOnly || [])].filter((s) => offered.has(s));
  assert.deepStrictEqual(untypedOffered, [],
    `untyped-only stats are offered but would be refused: ${untypedOffered.join(", ")}`);
  assert.ok(!offered.has("Utility effects"), "the sentinel is still not an effect");
});

test("#774/#795: a menu row drops the bonus type and value when it cannot ask for them", () => {
  // Asking for a bonus type on a flag is asking a question with no right answer.
  // #795 adds a second case with the same shape: a SOURCED enchantment already
  // has both from the wiki, so asking would invite the player to overwrite a
  // published number with a guess.
  const form = fnBody(WIZARD_SRC, "function renderCustomForm(", 4);
  assert.ok(/isPresenceOnly\(/.test(form), "the row's shape is decided by the shared predicate");
  assert.ok(/wz-custom-flag/.test(form), "…and a flag row says what it is");
  assert.ok(/wz-custom-sourced/.test(form), "…and a sourced row says where its value came from");
  // The two controls must be inside the typed branch only, not rendered and
  // hidden: a disabled select still submits its value and still reads as a
  // question. Both non-typed arms are checked, since either regressing would put
  // a question back on a row that has no answer to give.
  const rows = srcBetween(form, "const menuRows", "}).join(\"\");", "menuRows");
  const sourcedArm = rows.slice(rows.indexOf("row.sourced"), rows.indexOf("isPresenceOnly"));
  const flagArm = rows.slice(rows.indexOf("isPresenceOnly"), rows.indexOf("} else if (row) {"));
  for (const [label, arm] of [["sourced", sourcedArm], ["flag", flagArm]]) {
    assert.ok(!/data-custom-bt/.test(arm) && !/data-custom-val/.test(arm),
      `a ${label} row must not render the bonus-type or value controls at all`);
  }
});

test("#800: the edit path carries a combined row's pair, and the list prints it", () => {
  // Two bugs found by opening the form in a browser, both invisible to a green
  // suite, and both the same shape: code that rebuilds an affix FIELD BY FIELD
  // and therefore drops whatever fields it was not written for.
  //
  //  - the edit path rebuilt the draft without `combined`/`parts`, so reopening a
  //    saved combined item showed an empty Prefix and lost the pair;
  //  - the list summary read `stat`/`bonus_type`/`value` off the row, which a
  //    combined row does not carry, and printed three empty strings - an item
  //    with no effects, which is exactly what the player had just been refused.
  const edit = srcBetween(WIZARD_SRC, "[data-custom-edit]", "[data-custom-rm]", "edit path");
  assert.ok(/a\.combined/.test(edit), "the edit path must recognise a combined row");
  assert.ok(/parts:/.test(edit), "…and copy its parts");
  // #828 MOVED, NOT DROPPED: the flattening these two lines pinned now lives in
  // `custom-items.js::nativeAffixes`, so that the bench summary and the solver's
  // copy of the item are minted by ONE function. The property is unchanged and
  // is asserted behaviourally there — "a combined prefix contributes both
  // effects, still one slot" and "a presence flag carries no magnitude". What is
  // pinned HERE is the thing that made the original bug possible: the summary
  // must not read affix fields off the row itself, because a combined row does
  // not carry them.
  const list = fnBody(WIZARD_SRC, "function renderCustomList(", 4);
  assert.ok(/nativeAffixes\(/.test(list),
    "the summary must mint its affixes through the shared function, not its own copy");
  assert.ok(!/a\.bonus_type/.test(list),
    "…and must not read `bonus_type` off the row — that is what printed three "
    + "empty strings for a combined item");
  // The behaviour itself, through the module, so this test fails if the move
  // lost it rather than only if the wording changed.
  const CI828 = require("../web/custom-items.js");
  const combined = CI828.nativeAffixes({ affixes: [{ menu: "Prefix", combined: "X", parts: [
    { stat: "Seeker", bonus_type: "", value: 13 },
    { stat: "Deception", bonus_type: "", value: 12 }] }] }, {});
  assert.deepStrictEqual(combined.map((a) => a.name), ["Seeker", "Deception"],
    "a combined row still expands to its pair");
  const flag = CI828.nativeAffixes({ affixes: [{ menu: "Prefix", stat: "Eternal Faith",
    presence: true }] }, {});
  assert.deepStrictEqual(flag.map((a) => [a.name, a.type]), [["Eternal Faith", "Bool"]],
    "a flag is still minted by name with no magnitude");
});

test("#795: choosing an enchantment re-renders, and the level does too", () => {
  // The row can only take its shape once the enchantment is known — sourced rows
  // show a locked value, flags show neither control, typed rows ask for both — so
  // the picker must re-render on change. #773's version of this guarded a
  // free-text field where re-rendering per KEYSTROKE would have moved the caret;
  // a <select> has no caret, so the rule is simply "re-render on change".
  const fn = fnBody(WIZARD_SRC, "function wireCustomForm(", 4);
  const region = srcBetween(fn, "[data-custom-effect]", "[data-custom-bt]", "effect handlers");
  assert.ok(/el\.onchange = /.test(region), "the picker commits on change");
  assert.ok(/renderCustomForm\(\)/.test(region), "…and re-renders, so the row can change shape");
  // ML is no longer cosmetic: it gates the Extra menu, gates every Insight
  // enchantment, and is the row the sourced magnitudes are read from. A form that
  // did not re-render on it would show a bench for the wrong level.
  // It must WRITE the value before re-rendering, not lean on `oninput` having
  // run: a `change` can arrive without a preceding `input`, and the bench would
  // then be rebuilt from the previous level.
  const mlArm = srcBetween(fn, "ml.onchange", "const slot =", "ml onchange");
  assert.ok(/customDraft\.ml = e\.target\.value/.test(mlArm),
    "the level handler writes the value it re-renders from");
  assert.ok(/renderCustomForm\(\)/.test(mlArm), "…and then re-renders the bench");
});

test("#774: the load boundary coerces the on/off marker to a real boolean", () => {
  // A hand-edited backup can carry anything. A truthy string here would read as a
  // flag on a stat that has a magnitude, and the item would grant a toggle
  // instead of its number.
  const [e] = W772.restoreCustomItems([{
    uid: 1, name: "Mine", slot: "Ring", ml: 30,
    affixes: [{ stat: "Ghost Touch", presence: "yes" }, { stat: "Constitution", bonus_type: "Quality", value: 3 }],
  }]);
  assert.strictEqual(e.affixes[0].presence, true);
  assert.strictEqual(e.affixes[1].presence, false, "absent means not a flag, as a real boolean");
});

// --- #846 — the results panel's on-demand solves use the solve overlay ----------
{
  const src = fs.readFileSync(path.join(__dirname, "..", "web", "wizard.js"), "utf8");
  test("#846: the overlay can withhold Stop, and re-arms it on every ordinary solve", () => {
    assert.ok(/function overlay\(on, title, sub, opts\)/.test(src), "overlay takes an options bag");
    assert.ok(/stop\.hidden = !!\(opts && opts\.stop === false\);/.test(src),
      "Stop is hidden exactly when the caller says the run cannot be stopped, shown otherwise");
    assert.ok(/function busyFor\(on, title, sub\) \{ overlay\(on, title, sub, \{ stop: false \}\); \}/.test(src),
      "the results panel's hook withholds Stop — the probes are synchronous with no abandon seam");
  });
  test("#846: every renderResults call site passes the busy hook", () => {
    const calls = src.match(/renderResults\(box, \{[^\n]*\}\);/g) || [];
    assert.ok(calls.length >= 3, `expected the three results renders, found ${calls.length}`);
    for (const c of calls) assert.ok(/onBusy: busyFor/.test(c), `a results render without the busy hook: ${c.slice(0, 120)}`);
  });
}

// ---- #849: "Report a problem" on the Share tab ------------------------------
{
  const sliceFn = (name) => {
    const at = WIZARD_SRC.indexOf(`function ${name}(`);
    assert.ok(at > 0, `${name} exists`);
    return WIZARD_SRC.slice(at, WIZARD_SRC.indexOf("\n    function ", at + 1));
  };

  test("#849: the Share panel carries the report block, and its copy names what the file holds", () => {
    const html = sliceFn("sharePanelHTML");
    assert.ok(/id="wz-share-report"/.test(html), "the button");
    assert.ok(/class="wz-share-report"/.test(html), "in its own block, not the export row");
    assert.ok(/ownedNames/.test(html), "the copy names the one list a player may strip");
    assert.ok(/Nothing is sent until you press Submit/.test(html), "the title says nothing leaves the page on click");
    assert.ok(/saves a reproduction file/.test(html) && !/copies/.test(html), "the copy says the file is saved, not copied");
  });

  test("#849: the report button saves the file through the exporter and opens the form synchronously", () => {
    const fn = sliceFn("wireShareExports");
    assert.ok(/getElementById\("wz-share-report"\)/.test(fn), "wired");
    assert.ok(/LoadoutExport\.toReportJSON\(rec, ctx\)/.test(fn), "the payload comes from the exporter");
    assert.ok(/LoadoutExport\.reportIssueUrl\(ctx\)/.test(fn), "so does the URL");
    assert.ok(/JSON\.stringify\(LoadoutExport\.toReportJSON\(rec, ctx\)\)/.test(fn) && !/toReportJSON\(rec, ctx\), null, 2/.test(fn),
      "the report is MINIFIED — pretty-printing doubles a file that is already 56 KB");
    assert.ok(/typeof BUILD !== "undefined" \? BUILD : null/.test(fn), "the footer BUILD rides as appBuild, guarded for the node harness");
    assert.ok(/datasetBuild: currentBuildId\(\)/.test(fn), "the dataset build rides beside it — the two move independently");
    assert.ok(/downloadFile\(fname, text, "application\/json"\)/.test(fn), "always a file");
    assert.ok(!/clipboard/.test(fn.slice(fn.indexOf("reportBtn.onclick"), fn.indexOf("// BBCode is meant"))), "never the clipboard");
    // The popup is opened INSIDE the click, right after the download, with no await between.
    const dl = fn.indexOf('downloadFile(fname, text, "application/json")');
    const open = fn.indexOf('window.open(url, "_blank", "noopener")', dl);
    assert.ok(dl > 0 && open > dl && !/await|\.then\(/.test(fn.slice(dl, open)), "window.open follows the download synchronously");
    assert.ok(/open it here/.test(fn), "a blocked popup is reported with the URL as a link, not swallowed");
  });

  test("#849: the report block is styled", () => {
    const css = fs.readFileSync(path.join(__dirname, "..", "web", "styles.css"), "utf-8");
    assert.ok(/\.wz-share-report\s*\{/.test(css), "the block has a rule");
  });
}

test("editing legacy armor keeps its own saved grant through an augment change only", () => {
  const vm = require("vm");
  const M = require("../web/custom-items.js");
  const handlers = ["edit", "save", "color", "effect"].reduce((out, key) => {
    out["[data-custom-" + key + "]"] = {};
    return out;
  }, {});
  const form = {querySelectorAll: selector => handlers[selector] ? [handlers[selector]] : []};
  const edit = handlers["[data-custom-edit]"], save = handlers["[data-custom-save]"];
  const color = handlers["[data-custom-color]"], select = handlers["[data-custom-effect]"];
  const context = vm.createContext({
    _customItemsModule: () => M, vocab: pickerVocabulary(realData), dataset: realData,
    canDeclareCredit, isPresenceOnly, wzEsc: String, customDraft: null,
    catalogNameSet: () => new Set(), renderCustomList() {}, markDirty() {},
    document: {getElementById: id => id === "wz-custom-form" ? form : null},
    state: {customUid: 8, customItems: []}
  });
  for (const func of ["customItemCtx", "wireCustomList", "renderCustomForm", "wireCustomForm"]) {
    vm.runInContext(fnBody(WIZARD_SRC, "function " + func + "(", 4), context);
  }
  context.wireCustomList(form);
  for (const [effect, other] of [["Sacred", "Twilight"], ["Twilight", "Sacred"]]) {
    const grant = {menu:"Prefix", effect, stat:effect, presence:true, sourced:false};
    context.state.customItems = [{uid:7, name:"Saved armor", slot:"Armor", type:"", ml:20,
      affixes:[grant], augments:[]}];
    edit.dataset = {customEdit:"7"};
    edit.onclick();
    assert.ok(form.innerHTML.includes('value="' + effect + '" selected'));
    assert.ok(!form.innerHTML.includes('value="' + other + '"'));
    color.onchange({target:{getAttribute:() => "Blue", checked:true}});
    save.onclick();
    const saved = JSON.parse(JSON.stringify(context.state.customItems[0]));
    assert.deepStrictEqual(saved.augments, ["Blue"]);
    assert.deepStrictEqual(saved.affixes, [grant]);
    assert.strictEqual(saved.uid, 7);
    edit.onclick();
    select.onchange({target:{getAttribute:() => "Prefix", value:other}});
    save.onclick();
    assert.match(form.innerHTML, /requires a verified host/);
    assert.deepStrictEqual(JSON.parse(JSON.stringify(context.state.customItems[0])), saved);
    for (const changed of [{uid:8}, {ml:21}, {type:"Docent"}]) {
      assert.strictEqual(M.retainsArmorFlag(saved, {...saved, ...changed}, grant), false);
    }
  }
});
