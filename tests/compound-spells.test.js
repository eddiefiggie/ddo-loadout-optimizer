// #928 — production dataset -> model -> real HiGHS -> receipts and saved choices.
const assert = require("assert");
const path = require("path");
const { test, fail } = require("./_harness");
const D = require("../web/dataset.js");
const M = require("../web/model.js");
const S = require("../web/solver.js");
const W = require("../web/wizard.js");
const P = require("../web/projection.js");
const R = require("../web/results.js");
const X = require("../web/exporters.js");
const data = D.normalizeDataset(require("../web/data/items.json"));
const vocab = D.buildPickerVocabulary(data);
const original = data.items.find((v) => v.variant_id === "Epic Storm");
assert.ok(original, "the real source item must exist");
const copy = (v) => JSON.parse(JSON.stringify(v));
const power = "Power of the Thunderstorm";
const lore = "Thunderstorm Lore";
const targets = ["Magnetism", "Resonance", "Lightning Lore", "Sonic Lore"];
const aff = (name, type, value) => ({ name, type, value, unit: "flat" });
const excluded = [{ stat: power, bonus_type: "Equipment" }];
const query = (extra = {}) => ({ mlCap: 36, targets, craftingRung: "gear-only", ...extra });
const vendor = path.join(__dirname, "../web/vendor/");

(async () => {
  const H = await require(vendor + "highs.js")({ locateFile: (f) => vendor + f });
  const solve = (items, extra = {}) => S.solveLexicographic(M.buildModel(items, query(extra)), H);

  const flamePower = "Power of the Flames of Purity";
  const flameLore = "Purifying Flame Lore";
  const flameTargets = ["Combustion", "Radiance", "Fire Lore", "Radiance Lore"];

  await test("Blight and Moonlit Haunt retain their scores and credit only complete channels", async () => {
    for (const [id, power, lore, amount, chance, implement, acid, unsupported] of [
      ["Bramble-Casters", "Power of the Blight", "Blighted Lore", 80, 12, 0, true, "Radiance"],
      ["Staff of the Winter Solstice", "Power of the Moonlit Haunt", "Moonlit Haunt Lore", 148, 22, 29, false, "Impulse"],
    ]) {
      const host = data.items.find(v => v.variant_id === id);
      const stats = [power, lore, "Nullification", "Void Lore", "Corrosion", "Acid Lore", unsupported,
        acid ? "Radiance Lore" : "Kinetic Lore"];
      const result = await solve([host], { targets: stats });
      assert.deepStrictEqual(stats.map(stat => result.perTarget[stat]), [
        amount, chance, amount + implement, chance, (acid ? amount : 0) + implement,
        acid ? chance : 0, implement, 0,
      ]);
      assert.ok(result.breakdown.Nullification.some(r => r.source === id && r.via === power && r.value === amount));
      const clean = W.cleanExclusionMap({ power: { stat: power, bonus_type: "Equipment" },
        lore: { stat: lore, bonus_type: "Equipment" } }, vocab, {});
      const saved = { priorities: ["Nullification", "Void Lore"], excludedTypes: clean };
      for (const [stat, label] of [["Nullification", power], ["Void Lore", lore]]) {
        assert.deepStrictEqual(W.advancedRowModel(stat, saved, vocab).originSkipped.map(e => e.stat), [label]);
      }
      assert.equal(W.advancedRowModel(unsupported, saved, vocab).originSkipped.length, 0);
      const overlap = copy(host);
      overlap.affixes.push(aff("Nullification", "Equipment", amount + 1), aff("Void Lore", "Equipment", 5));
      const sameType = await solve([overlap], { targets: stats });
      assert.equal(sameType.perTarget.Nullification, amount + 1 + implement);
      assert.equal(sameType.perTarget[power], amount);
      const excluded = await solve([overlap], { targets: stats,
        excludedTypes: [power, lore].map(stat => ({ stat, bonus_type: "Equipment" })) });
      assert.equal(excluded.perTarget["Void Lore"], 5);
      assert.equal(excluded.perTarget[power], 0);
      assert.equal(excluded.perTarget.Nullification, amount + 1 + implement);
      assert.deepStrictEqual(D.migratePriorities([power, lore], vocab).priorities, [power, lore]);
    }
  });

  await test("Summer's Impertenence credits the verified Fire critical damage channel", async () => {
    const staff = data.items.find(v => v.variant_id === "Staff of the Summer Solstice");
    const belt = data.items.find(v => v.variant_id === "Flamewhip Belt");
    const source = "Summer's Impertenence";
    const fire = "Fire Intensity";
    const radiance = "Radiance Intensity";
    const result = await solve([staff], { targets: [fire, radiance] });
    assert.equal(result.perTarget[fire], 20);
    assert.equal(result.perTarget[radiance], 0);
    assert.deepStrictEqual(result.breakdown[fire].map(r => [r.source, r.via, r.bonus_type]),
      [[staff.variant_id, source, "Enhancement"]]);
    assert.equal((await solve([belt], { targets: [fire] })).perTarget[fire], 12);
    assert.equal((await solve([staff, belt], { targets: [fire] })).perTarget[fire], 20);
    assert.equal((await solve([staff], { targets: [source] })).perTarget[source], 1);
    assert.deepStrictEqual(D.migratePriorities([fire, source], vocab).priorities, [fire, source]);
    assert.match(R.equippedBody(staff, -1, null, new Map()), /Summer&#39;s Impertenence[^<]*Fire Intensity \+20%/);
    assert.equal(D.expandedAwayFor(vocab, source), null);
    const skipped = await solve([staff, belt], { targets: [fire],
      excludedTypes: [{ stat: source, bonus_type: "Enhancement" }] });
    assert.equal(skipped.perTarget[fire], 12);
  });

  await test("All six Purity carriers grant both Equipment powers and lores at each Wiki magnitude", async () => {
    for (const [name, magnitude, chance, implement] of [
      ["Luminous Truth", 97, 14, 15], ["Epic Luminous Truth", 111, 16, 20],
      ["Legendary Luminous Truth", 146, 21, 30], ["Staff of Irian", 145, 21, 28],
      ["Staff of the Summer Solstice", 148, 22, 29], ["Page Regalia: Divinity's Hand", 158, 23, 0],
    ]) {
      const staff = data.items.find(v => v.variant_id === name);
      assert.ok(staff, name);
      const result = await solve([staff], { targets: flameTargets });
      assert.strictEqual(result.status, "optimal");
      for (const stat of flameTargets) {
        const isLore = stat.endsWith("Lore");
        const value = isLore ? chance : magnitude;
        assert.strictEqual(result.perTarget[stat], value + (isLore ? 0 : implement), name + " " + stat);
        const receipt = result.breakdown[stat].filter(r => r.bonus_type === "Equipment");
        assert.deepStrictEqual(receipt.map(r => [r.source, r.via, r.value]),
          [[name, isLore ? flameLore : flamePower, value]]);
      }
      const legacy = await solve([staff], { targets: [flamePower, flameLore] });
      assert.deepStrictEqual(legacy.perTarget, { [flamePower]: magnitude, [flameLore]: chance });
      const excludedTypes = [flamePower, flameLore].map(stat => ({ stat, bonus_type: "Equipment" }));
      const skipped = await solve([staff], { targets: flameTargets, excludedTypes });
      assert.deepStrictEqual(skipped.perTarget, { Combustion: implement, Radiance: implement,
        "Fire Lore": 0, "Radiance Lore": 0 });
      const rendered = R.equippedBody(result.chosen[0].variant, -1, null, new Map());
      for (const [label, value] of [[flamePower, magnitude], [flameLore, chance]]) {
        assert.ok(rendered.includes(label + " +" + value), label);
      }
    }
  });

  await test("Luminous Truth uses the Equipment maximum and source-specific saved exclusions", async () => {
    const staff = copy(data.items.find(v => v.variant_id === "Luminous Truth"));
    staff.affixes.push(aff("Combustion", "Equipment", 100), aff("Radiance Lore", "Equipment", 10));
    const result = await solve([staff], { targets: flameTargets });
    assert.deepStrictEqual(result.perTarget, { Combustion: 115, Radiance: 112, "Fire Lore": 14, "Radiance Lore": 14 });
    assert.deepStrictEqual(D.migratePriorities([flamePower, flameLore], vocab).priorities, [flamePower, flameLore]);
    const onlyStaff = D.buildPickerVocabulary({ ...data, items: [staff] });
    assert.strictEqual(D.expandedAwayFor(onlyStaff, flamePower), null);
    const legacy = await solve([staff], { targets: [flamePower, flameLore] });
    assert.deepStrictEqual(legacy.perTarget, { [flamePower]: 97, [flameLore]: 14 });
    const saved = { old: { stat: flameLore, bonus_type: "Equipment" } };
    const clean = W.cleanExclusionMap(saved, vocab, {});
    const row = W.advancedRowModel("Fire Lore", { priorities: flameTargets, excludedTypes: clean }, vocab);
    assert.strictEqual(row.originSkipped.length, 1);
    assert.strictEqual(row.originSkipped[0].stat, flameLore);
    const excludedTypes = Object.values(clean);
    const skipped = await solve([staff], { targets: flameTargets, excludedTypes });
    assert.deepStrictEqual(skipped.perTarget, { Combustion: 115, Radiance: 112, "Fire Lore": 0, "Radiance Lore": 10 });
  });

  await test("compound: actual Epic Storm credits both powers and lores with original receipts", async () => {
    const result = await solve([original]);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.perTarget, { Magnetism: 131, Resonance: 131, "Lightning Lore": 16, "Sonic Lore": 16 });
    for (const stat of targets) {
      const label = stat.includes("Lore") ? lore : power;
      assert.ok(result.breakdown[stat].some((r) => r.via === label && r.source === "Epic Storm"));
    }
    assert.ok(result.breakdown.Magnetism.some((r) => r.crossAdd === "Universal Spell Power" && r.value === 20));
    const html = R.equippedBody(result.chosen[0].variant, -1, null, new Map());
    const md = X.toMarkdown({ name: "Compound regression", inputs: query(), snapshot: result });
    for (const text of [power + " +111", lore + " +16"]) {
      assert.ok(html.includes(text), text);
      assert.ok(md.includes(text), text);
    }
    assert.strictEqual(P.collapseExpansions(original.affixes).filter((a) => P.affixLabel(a) === power + " +111").length, 1);
  });

  await test("compound: same-type native max, different types, Potency and universals keep their arithmetic", async () => {
    const item = copy(original);
    item.affixes.push(aff("Magnetism", "Equipment", 100), aff("Resonance", "Equipment", 120),
      aff("Magnetism", "Insight", 15), aff("Lightning Lore", "Equipment", 18),
      aff("Sonic Lore", "Insight", 3), aff("Universal Spell Lore", "Exceptional", 5));
    // This is the normalized shape emitted for Potency/Spell Lore, not an
    // invented additive channel: same Equipment bucket must keep the maximum.
    item.affixes.push({ ...aff("Magnetism", "Equipment", 110), via: "Potency" },
      { ...aff("Sonic Lore", "Equipment", 14), via: "Spell Lore" });
    const result = await solve([item]);
    assert.deepStrictEqual(result.perTarget, { Magnetism: 146, Resonance: 140, "Lightning Lore": 23, "Sonic Lore": 24 });
  });

  await test("compound: source exclusion preserves lower native same-host fallback and engraved display", async () => {
    const item = copy(original);
    item.affixes.push(aff("Magnetism", "Equipment", 90), aff("Resonance", "Equipment", 80));
    const before = JSON.stringify(item);
    const result = await solve([item], { excludedTypes: excluded });
    assert.strictEqual(result.perTarget.Magnetism, 110);
    assert.strictEqual(result.perTarget.Resonance, 100);
    assert.ok(!result.breakdown.Magnetism.some((r) => r.via === power));
    assert.strictEqual(JSON.stringify(item), before, "catalog is immutable");
    assert.ok(result.chosen[0].variant.affixes.some((a) => a.origin_stat === power));
    assert.ok(R.equippedBody(result.chosen[0].variant, -1, null, new Map()).includes(power + " +111"));
  });

  await test("compound: source exclusion is applied before dominance and keeps native alternative", async () => {
    const native = copy(original);
    native.variant_id = "Native fallback regression";
    native.source_item = native.variant_id;
    native.affixes = [aff("Magnetism", "Equipment", 90), aff("Resonance", "Equipment", 80)];
    const result = await solve([original, native], { targets: ["Magnetism", "Resonance"], excludedTypes: excluded });
    assert.strictEqual(result.perTarget.Magnetism, 90);
    assert.strictEqual(result.chosen[0].variant.variant_id, native.variant_id);
  });

  await test("compound: source exclusion respects bonus type and leaves universal sources", async () => {
    const rain = data.items.find((v) => v.variant_id === "Bottled Rainstorm");
    const result = await solve([original, rain], { excludedTypes: [...excluded,
      { stat: "Power of the Frozen Storm", bonus_type: "Insight" }, { stat: lore, bonus_type: "Equipment" }] });
    assert.strictEqual(result.perTarget.Magnetism, 56, "20 Implement plus 36 Quality; Insight excluded");
    assert.strictEqual(result.perTarget.Resonance, 20);
    assert.strictEqual(result.perTarget["Lightning Lore"], 0);
    assert.strictEqual(result.perTarget["Sonic Lore"], 0);
  });

  await test("compound: direct program entry filters source before max without mutating model", async () => {
    const item = copy(original);
    item.affixes.push(aff("Magnetism", "Equipment", 75));
    const model = { targets: ["Magnetism"], mlCap: 36,
      worn: [{ slot: "Main Hand", cardinality: 1, variants: [item] }], excludedTypes: excluded };
    const before = JSON.stringify(model);
    const result = await S.solveLexicographic(model, H);
    assert.strictEqual(result.perTarget.Magnetism, 95);
    assert.strictEqual(JSON.stringify(model), before);
    assert.ok(result.chosen[0].variant.affixes.some((a) => a.origin_stat === power));
  });

  await test("compound: atomic crafted option preserves original receipt while source is excluded", async () => {
    const item = copy(original);
    item.affixes = []; item.nearly_complete = "Regression"; item.nc_tier = "Legendary";
    const components = original.affixes.filter((a) => a.origin_stat === power).map((a) =>
      ({ ...a, stat: a.name, bonus_type: a.type }));
    const opt = { category: "Regression", tier: "Legendary", name: "Atomic craft",
      affixes: [...components, { stat: "Constitution", bonus_type: "Enhancement", value: 8 }] };
    const result = await S.solveLexicographic({ targets: ["Constitution", "Magnetism"], mlCap: 36,
      worn: [{ slot: "Main Hand", cardinality: 1, variants: [item] }], nearlyComplete: [opt], excludedTypes: excluded }, H);
    assert.strictEqual(result.perTarget.Constitution, 8);
    assert.strictEqual(result.perTarget.Magnetism, 0);
    assert.ok(result.ncPlaced[0].affixes.some((a) => a.via === power));
  });

  await test("compound: saved priorities preserve order, deduplicate and disclose bounds", () => {
    const saved = { affixes: ["Strength", power, "Resonance", lore, "Dexterity"],
      floors: { [power]: 111, Strength: 10 }, caps: { [lore]: 16, Dexterity: 30 } };
    const result = W.applySavedBundle(saved, [], vocab);
    assert.deepStrictEqual(result.priorities, ["Strength", "Resonance", "Magnetism", "Sonic Lore", "Lightning Lore", "Dexterity"]);
    assert.deepStrictEqual(result.targetFloors, { Strength: 10 });
    assert.deepStrictEqual(result.targetCaps, { Dexterity: 30 });
    assert.strictEqual(result.droppedBounds.length, 2);
    const message = D.migrationMessage(result.substitutions, result.droppedBounds);
    assert.ok(message.includes(power) && message.includes(lore));
    assert.strictEqual(D.migratePriorities(result.priorities, vocab).substitutions.length, 0);
  });

  await test("compound: full-value declared credits survive canonical wizard cleanup", () => {
    const map = { old: { stat: power, bonus_type: "Equipment", value: 120 },
      native: { stat: "Magnetism", bonus_type: "Equipment", value: 125 },
      lore: { stat: lore, bonus_type: "Insight", value: 4 } };
    const credits = W.cleanCreditMap(map, vocab);
    assert.strictEqual(credits["Magnetism||Equipment"].value, 125);
    assert.strictEqual(credits["Resonance||Equipment"].value, 120);
    assert.strictEqual(credits["Lightning Lore||Insight"].value, 4);
    assert.strictEqual(credits["Sonic Lore||Insight"].value, 4);
    assert.ok(!Object.values(credits).some((c) => c.stat === power || c.stat === lore));
  });

  await test("compound: source exclusions remain specific and removable across saved reloads", () => {
    const state = { priorities: ["Magnetism", "Resonance"], excludedTypes: { legacy: excluded[0] } };
    const clean = W.cleanExclusionMap(state.excludedTypes, vocab, {});
    assert.deepStrictEqual(Object.values(clean), excluded);
    const reloaded = JSON.parse(JSON.stringify({ ...state, excludedTypes: clean }));
    const row = W.advancedRowModel("Magnetism", reloaded, vocab);
    assert.strictEqual(row.originSkipped.length, 1);
    assert.strictEqual(row.badgeCount, 1);
    assert.strictEqual(row.skipped.length, 0, "native Equipment is not excluded");
    assert.ok(W.originExclusionsHTML(row.originSkipped).includes("Remove exclusion"));
    delete reloaded.excludedTypes[row.originSkipped[0].key];
    assert.strictEqual(W.advancedRowModel("Magnetism", reloaded, vocab).originSkipped.length, 0);
  });

  await test("compound: saved source credit wins its same-source skip, independently declared component does not", async () => {
    const state = { priorities: targets, declaredCredits: { old: { stat: power, bonus_type: "Equipment", value: 100 } },
      excludedTypes: { old: excluded[0] } };
    const migrated = W.migrateSavedBonusChoices(state, vocab);
    assert.deepStrictEqual(migrated.excludedTypes, {});
    const result = await solve([original], migrated);
    assert.strictEqual(result.perTarget.Magnetism, 131);
    const separate = W.migrateSavedBonusChoices({ ...state,
      declaredCredits: { own: { stat: "Magnetism", bonus_type: "Equipment", value: 100 } } }, vocab);
    assert.deepStrictEqual(Object.values(separate.excludedTypes), excluded);
    const suppressed = await solve([original], separate);
    assert.strictEqual(suppressed.perTarget.Magnetism, 120);
  });

  await test("compound: saved-load credit migration runs before orphan removal", () => {
    const source = require("fs").readFileSync(path.join(__dirname, "../web/wizard.js"), "utf8");
    const load = source.slice(source.indexOf("if (_dnMig && _dnMig.migratePriorities)"));
    const split = load.indexOf("migrateSavedBonusChoices(state,");
    const drop = load.indexOf("delete state.declaredCredits[k]");
    assert.ok(split >= 0 && split < drop, "live load must split credits before orphan cleanup");
  });

  await test("compound unchanged guard: narrow and unverified damage scopes stay unexpanded", () => {
    for (const name of ["Power of the Blight", "Power of the Moonlit Haunt",
      "Blighted Lore", "Moonlit Haunt Lore", "Frozen Thunderstorm Lore", "Sacred Ground Lore"]) {
      assert.strictEqual(D.expandedAwayFor(vocab, name), null, name);
    }
    const blight = data.items.find((v) => v.variant_id === "Blightstaff");
    assert.ok(!blight.affixes.some((a) => a.via === "Power of the Blight" && a.name === "Radiance"));
  });
})().catch((e) => fail("compound-spells: unexpected runner error", e));
