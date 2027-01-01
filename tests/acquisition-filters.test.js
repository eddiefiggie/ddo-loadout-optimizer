"use strict";
const historicalVariant = require("./_historicalVariant");
const assert = require("assert");
const path = require("path");
const { test } = require("./_harness");
const D = require("../web/dataset");
const M = require("../web/model");
const S = require("../web/solver");
const Store = require("../web/persist");
const X = require("../web/exporters");
const d = D.normalizeDataset(require("../web/data/items.json"));
const item = name => {
  const v = d.items.find(v => v.variant_id === name);
  assert.ok(v, name);
  return v;
};
const raid = item("The Volley's Aria");
const event = item("Spectral Great Axe (level 32)");
const q = { mlCap: 36, craftingRung: "everything", targets: ["Constitution"] };

test("raid and event filters preserve alternative routes and six Festive exceptions", () => {
  const r = { ...q, excludeRaidGear: true };
  const e = { ...q, excludeEventGear: true };
  const both = { ...r, ...e };
  assert.match(M.pinConflict(raid, r), /raid acquisition filter/);
  assert.equal(M.pinConflict(raid, e), null);
  assert.match(M.pinConflict(event, e), /event acquisition filter/);
  assert.equal(M.pinConflict(event, r), null);
  const mixed = { ...raid, acquisition_routes: ["raid", "event"] };
  assert.equal(M.pinConflict(mixed, r), null);
  assert.equal(M.pinConflict(mixed, e), null);
  assert.match(M.pinConflict(mixed, both), /raid and event/);
  assert.equal(M.pinConflict({ ...raid, acquisition_routes: ["raid", "unclassified"] }, both), null);
  const alternate = item("Emerald of Arcane Empowerment");
  assert.deepStrictEqual(alternate.augment_locations.map(row => row.place).sort(), ["Hunt or Be Hunted", "Hunter Rune"]);
  assert.equal(M.pinConflict(alternate, both), null, "unclassified barter route");
  const festive = d.items.filter(v => /^Diamond of Festive .* \+2$/.test(v.variant_id));
  assert.equal(festive.length, 6);
  for (const v of festive) assert.equal(M.pinConflict(v, both), null);
  assert.match(M.pinConflict(item("Sapphire of Snowpeaks Speed"), e), /event acquisition filter/);
  const set = "Legendary Bulwark";
  assert.match(M.setAugmentGateReasons([], r, { [set]: d.augment_set_defs[set] }).get(set).reason, /raid/);
});

test("raid materials and stations restrict specific crafting choices", () => {
  const query = { ...q, targets: ["Seeker", "Armor-Piercing", "Constitution"], excludeRaidGear: true };
  const model = M.buildModel([], query, [], [], d.viktranium, d.seal);
  const unrestricted = M.buildModel([], { ...query, excludeRaidGear: false }, [], [], d.viktranium, d.seal);
  assert.ok(unrestricted.viktranium.some(o => o.name === "Woeful: Quality Seeker"));
  assert.ok(!model.viktranium.some(o => o.name === "Woeful: Quality Seeker"));
  assert.ok(model.viktranium.some(o => o.name === "Woeful Armor Piercing (legendary)"));
  assert.ok(model.viktranium.some(o => o.slot_type === "Miserable"));
  assert.ok(unrestricted.seal.some(o => o.seal_type === "Undeath"));
  assert.deepStrictEqual(model.seal, []);
  assert.match(M.pinConflict(item("Legendary Cataclysmic Dart"), query), /raid/);
  assert.equal(M.acquisitionConflict(item("Legendary Calamitous Dart"), query), null);
  for (const name of ["Ophael's Cincture", "Rocard, Champion's Cuffs"]) {
    assert.match(M.acquisitionConflict(item(name), query), /raid/);
  }
});

test("actual solver, persistence and shared result retain an explicit acquisition exclusion", async () => {
  const highs = await require("../web/vendor/highs")({ locateFile: f => path.join(__dirname, "../web/vendor", f) });
  const solve = query => S.solveLexicographic(M.buildModel([raid, item("Legendary Burrowing Claws")],
    query, [], d.nearly_complete), highs);
  const original = await solve(q);
  assert.equal(original.perTarget.Constitution, 16);
  const defaults = await solve({ ...q, excludeRaidGear: false, excludeEventGear: false });
  assert.deepStrictEqual(original.perTarget, defaults.perTarget);
  const inputs = Store.pickInputs({ excludeRaidGear: true, excludeEventGear: false });
  const query = { ...q, ...inputs };
  const result = await solve(query);
  assert.equal(result.perTarget.Constitution, 15);
  assert.deepStrictEqual(result.acquisitionFilters, ["raid"]);
  const saved = Store.serializeCharacter("Filter test", inputs, { query, result });
  const shared = JSON.parse(JSON.stringify(X.toPortableJSON(saved))).core;
  assert.equal(shared.inputs.excludeRaidGear, true);
  assert.equal(shared.inputs.excludeEventGear, false);
  assert.deepStrictEqual(shared.snapshot.acquisitionFilters, ["raid"]);
  assert.match(X.toMarkdown({ name: "Filter test", inputs, query, snapshot: result }), /excluded reviewed raid sources/);
});

test("reviewed event reward and augment census survives normalization", () => {
  const query = { ...q, excludeEventGear: true };
  for (const [source, count] of Object.entries({
    "The Night Revels": 139, "Timeline Fragment Exchange": 108, "Treasure of Crystal Cove": 288,
    "Anniversary Party": 115, "Mimic Hunt": 21, "Snowpeaks Festival": 4, Festivult: 1,
  })) {
    const rewards = d.items.filter(v => v.location_quest === source);
    assert.equal(rewards.length, count, source);
    for (const v of rewards) assert.match(M.acquisitionConflict(v, query), /event/, v.variant_id);
  }
  for (const name of ["Sapphire of Snowpeaks Speed", "Ruby of Ghostbane", "Ruby of the Adamantine Blessing",
    "Ruby of the Endless Night", "Ruby of the Iron Hand", "Ruby of the Snowpeaks", "Ruby of the Surging Tide",
    "Ruby of the Vampire Slayer", "Green Steel Greatclub"]) {
    assert.match(M.pinConflict(item(name), query), /event/, name);
  }
  assert.equal(M.acquisitionConflict(item("Green Steel Light Hammer"), query), null);
});

test("raid census includes Von, Dryad and Legendary Vision rewards", () => {
  const raidOnly = { ...q, excludeRaidGear: true };
  assert.equal(d.items.filter(v => v.acquisition_routes?.includes("raid")).length, 828);
  for (const name of ["Dirge's Bulwark", "Azure Necklace of Prophecy", "Blightstaff", "Aerania, the Boltbow"]) {
    assert.match(M.pinConflict(item(name), raidOnly), /raid/, name);
  }
  assert.equal(M.pinConflict(item("Emerald of Arcane Empowerment"), raidOnly), null);
});

test("Madstone Boots upgraded state obeys the base raid restriction in the solver", async () => {
  const highs = await require("../web/vendor/highs")({ locateFile: f => path.join(__dirname, "../web/vendor", f) });
  const boots = [item("Madstone Boots"), item("Madstone Boots [Upgraded]"), item("Boots of the Woodsman")];
  const solve = async flags => {
    const query = { ...q, targets: ["Dexterity"], ...flags };
    const model = M.buildModel(boots, query, [], d.nearly_complete);
    return (await S.solveLexicographic(model, highs)).perTarget.Dexterity;
  };
  assert.equal(await solve({}), 6);
  assert.equal(await solve({ excludeRaidGear: false, excludeEventGear: false }), 6);
  assert.equal(await solve({ excludeEventGear: true }), 6);
  assert.equal(await solve({ excludeRaidGear: true }), 2);
  const states = d.items.filter(v => v.upgraded_from);
  assert.equal(states.length, 24);
  for (const v of states) assert.deepStrictEqual(v.acquisition_routes, item(v.upgraded_from.item).acquisition_routes);
});

test("legacy Cove ownership needs a matching level and upgrade tier", () => {
  const Import = require("../web/import");
  const page = "Epic Brawling Gloves (legacy) (level 24)";
  const name = page + " (tier 3)";
  assert.equal(Import.ownedHasCatalogName(new Set([page]), name), false);
  assert.equal(Import.ownedHasCatalogName(new Set([page + " (tier 1)"]), name), false);
  assert.equal(Import.ownedHasCatalogName(new Set([name]), name), true);
});

test("raid exclusion removes Wicked Woeful weapon recipes from a legal ordinary host", async () => {
  const { highs } = await require("./parity/capture_golden").solveEnv();
  const host = item("Legendary Calamitous Dart");
  for (const excludeRaidGear of [false, true]) {
    const query = { ...q, targets: ["Doublestrike"], excludeRaidGear,
      slotConstraints: { [host.slot]: { type: "pin", variant_id: host.variant_id } } };
    const model = M.buildModel([host], query, [], [], d.viktranium);
    const result = await S.solveLexicographic(model, highs);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.effective.Doublestrike, excludeRaidGear ? 0 : 3);
    assert.strictEqual(result.vikPlaced.some(r => r.name === "Woeful Shadow"), !excludeRaidGear);
  }
});

test("Wicked accessory lore selects one raid recipe and stacks by bonus type", async () => {
  const { highs } = await require("./parity/capture_golden").solveEnv();
  const host = item("Legendary Downcast Robe");
  const option = d.viktranium.find(o => o.name === "Woeful: Negative Spell Crit Chance");
  assert.strictEqual(option.block_key, "craft:viktranium:Woeful|Accessory:" + option.name);
  for (const [excludeRaidGear, expected] of [[false, 30], [true, 27]]) {
    const control = {...host, affixes: [...host.affixes, ...[["Equipment", 20], ["Insight", 2]]
      .map(([bonus_type, value]) => ({stat: "Void Lore", name: "Void Lore", type: bonus_type, bonus_type, value, unit: "pct"}))]};
    const query = {...q, targets: ["Void Lore"], excludeRaidGear,
      slotConstraints: {[host.slot]: {type: "pin", variant_id: host.variant_id}}};
    const model = M.buildModel([control], query, [], [], [option]);
    const result = await S.solveLexicographic(model, highs);
    assert.strictEqual(result.status, "optimal");
    assert.strictEqual(result.effective["Void Lore"], expected);
    assert.strictEqual(result.vikPlaced.length, excludeRaidGear ? 0 : 1);
  }
});

test("#1135 legacy rune arm ownership and saved pins resolve to the single native raid item", async () => {
  const I = require("../web/import");
  const F = require("../web/farming");
  const legacy = "Dinosaur Bone Rune Arm", name = "Dinosaur Bone Runearm";
  const host = item(name);
  assert(!d.items.some(v => v.variant_id === legacy));
  assert.deepStrictEqual(host.acquisition_routes, ["raid"]);
  assert.deepStrictEqual(host.dino_slots_norm, ["Fang||Armor", "Fang||Weapon", "Scale||Armor", "Scale||Weapon"]);
  assert.deepStrictEqual(host.augment_slots, ["Green", "Yellow"]);
  assert(host.affixes.some(a => a.name === "Maximum Charge Tier" && Number(a.value) === 5));
  const owned = I.parseTroveCsv("Name,Quantity\n" + legacy + ",1\n" + name + ",1");
  assert.equal(owned.quantities.get(name), 2);
  assert.deepStrictEqual(I.filterItemsToOwned(d.items, owned.ownedNames), [host]);
  const inputs = {ownedNames: [legacy], blocklist: [legacy], slotConstraints: {
    "Off Hand": {type: "pin", variant_id: legacy}
  }};
  const snapshot = {chosen: [{slot: "Off Hand", variant: {variant_id: legacy}}]};
  const saved = Store.migrateRecord({inputs, query: inputs, snapshot});
  assert.strictEqual(saved.snapshot, snapshot);
  for (const settings of [saved.inputs, saved.query]) {
    assert.deepStrictEqual(settings.ownedNames, [name]);
    assert.deepStrictEqual(settings.blocklist, [name]);
    assert.equal(settings.slotConstraints["Off Hand"].variant_id, name);
  }
  const {highs} = await require("./parity/capture_golden").solveEnv();
  for (const pool of [[host, item("Legendary Burrowing Claws")], I.filterItemsToOwned(d.items, owned.ownedNames)]) {
    for (const excludeRaidGear of [false, true]) {
      const query = {...q, targets: ["Maximum Charge Tier"], style: "crossbow", excludeRaidGear,
        slotConstraints: saved.inputs.slotConstraints};
      const result = await S.solveLexicographic(M.buildModel(pool, query, d.dino_inserts, []), highs);
      const equipped = F.equippedEntries(result).find(entry => entry.item === name);
      assert.equal(!!equipped, !excludeRaidGear);
      if (equipped) {
        assert.equal(equipped.source, "Skeletons in the Closet");
        assert(X.toMarkdown({name: "Rune arm", inputs: {}, query, snapshot: result}).includes(name));
      } else assert.match(M.pinConflict(host, query), /raid/);
    }
  }
});

test("#1137 filtered cloak and helmet pins respect the reviewed raid source", async () => {
  const {highs} = await require("./parity/capture_golden").solveEnv();
  const farming = require("../web/farming");
  const hosts = ["Dinosaur Bone Cloak", "Dinosaur Bone Helmet"].map(item);
  const control = item("Dinosaur Bone Belt");
  assert.equal(M.acquisitionConflict(control, {...q, excludeRaidGear: true}), null);
  const pins = {};
  for (const host of hosts) {
    pins[host.slot] = {type: "pin", variant_id: host.variant_id};
    assert.deepStrictEqual(host.acquisition_routes, ["raid"]);
    assert.equal(host.location_quest, "Skeletons in the Closet");
    assert.equal(host.set_membership_slot.pool.length, 6);
    assert(host.dino_slots_norm.length > 0);
    assert.match(M.pinConflict(host, {...q, excludeRaidGear: true}), /raid/);
  }
  for (const excludeRaidGear of [false, true]) {
    const query = {...q, targets: ["Intelligence"], excludeEventGear: true, excludeRaidGear, slotConstraints: pins};
    const result = await S.solveLexicographic(M.buildModel([...hosts, control], query, d.dino_inserts, []), highs);
    const entries = farming.equippedEntries(result);
    for (const host of hosts) {
      const row = entries.find(x => x.item === host.variant_id);
      assert.equal(!!row, !excludeRaidGear, host.variant_id);
      if (row) assert.equal(row.source, host.location_quest);
    }
  }
});

test("#1256 exact raid-dependent armor and sword pins obey the no-raid filter", async () => {
  const highs = await require("../web/vendor/highs")({ locateFile: f => path.join(__dirname, "../web/vendor", f) });
  const names = ["Dinosaur Bone Armor", "Reflection of the Warblade",
    ...["Docent", "Heavy Armor", "Light Armor", "Medium Armor", "Outfit", "Robe"]
      .map(kind => kind + " of the Warblade's Reflection")];
  for (const name of names) {
    const host = item(name);
    for (const excludeRaidGear of [false, true]) {
      const slot = host.category === "weapon" ? "Main Hand" : host.slot;
      const query = {...q, excludeRaidGear, slotConstraints: {[slot]: {type: "pin", variant_id: name}}};
      const r = await S.solveLexicographic(M.buildModel([host], query, [], []), highs);
      assert.equal(r.status, excludeRaidGear ? "infeasible" : "optimal", name);
      if (!excludeRaidGear) assert.ok(r.chosen.some(c => c.variant.variant_id === name), name);
    }
  }
  assert.equal(M.acquisitionConflict(item("Dinosaur Bone Belt"), {...q, excludeRaidGear: true}), null);
});

test("#1430 Mythic Arcane Armor remains usable without a live farming route", async () => {
  const F = require("../web/farming");
  const I = require("../web/import");
  const R = require("../web/results");
  const P = require("../web/projection");
  const {highs} = await require("./parity/capture_golden").solveEnv();
  const name = "Mythic Arcane Armor", armor = item(name);
  const owned = I.parseTroveCsv("Name,Quantity\n" + name + ",1");
  const pool = I.filterItemsToOwned(d.items, owned.ownedNames);
  assert.deepStrictEqual(pool, [armor]);
  const stat = "Arcane Casting Dexterity";
  const query = {...q, targets: [stat], mlCap: 26, race: "Human", excludeRaidGear: true,
    excludeEventGear: true, slotConstraints: {Armor: {type: "pin", variant_id: name}}};
  assert.equal(M.acquisitionConflict(armor, query), null);
  assert.equal(M.pinConflict(armor, query), null);
  assert.ok(M.pinConflict(armor, {...query, mlCap: 25}));
  assert.equal(I.filterItemsToOwned([armor], new Set(["Arcane Armor"])).length, 0);
  const snapshot = await S.solveLexicographic(M.buildModel(pool, query), highs);
  assert.equal(snapshot.status, "optimal");
  assert.equal(snapshot.chosen[0].variant.variant_id, name);
  assert.equal(snapshot.effective[stat], 15);
  const rec = {name, inputs: {priorities: [stat]}, query, snapshot};
  const plan = F.farmingPlan(rec);
  assert.deepStrictEqual(plan.sources, []);
  assert.deepStrictEqual(plan.groups, []);
  assert.deepStrictEqual(plan.unsourced, []);
  assert.deepStrictEqual(plan.retired.map(i => i.item), [name]);
  assert.equal(armor.no_drop_source, true);
  const historical = "Historical only — Fashion Madness end chest";
  assert.equal(P.itemSource(armor).text, historical);
  const html = R.farmingPanel(plan, {[name]: true});
  assert.match(html, /is-got/);
  for (const text of [html, F.farmingMarkdown(plan), R.sourceLine(armor), X.toMarkdown(rec), X.toCsv(rec),
                      X.toBBCode(rec), X.toGearset(rec), X.toPrintHtml(rec),
                      JSON.stringify(X.toPortableJSON(rec, "2026-12-27T03:58:00Z").resolved)]) {
    assert.ok(text.includes(historical), text);
    assert.doesNotMatch(text, /Heart of Madness|page\/Fashion_Madness/);
  }
  for (const id of ["Arcane Armor", "Epic Arcane Armor"]) {
    const variant = item(id);
    const normal = F.farmingPlan({snapshot: {chosen: [{slot: "Armor", variant}]}});
    assert.equal(normal.sources[0].name, "Fashion Madness");
    assert.equal(normal.sources[0].adventurePack, "Heart of Madness");
    assert.equal(variant.no_drop_source, undefined);
    assert.equal(variant.historical_source, undefined);
  }
});

const legacyElfcraft = ["Chain Armor", "Chain Shirt", "Docent", "Plate Armor", "Robe"]
  .map(s => item("Elfcrafted " + s));

test("#1374 owned ML10 Elfcrafted armor keeps historical grants but cannot enter new solves", async () => {
  const I = require("../web/import");
  const {highs} = await require("./parity/capture_golden").solveEnv();
  const stat = "Minor Spell Penetration";
  const base = {...q, mlCap: 10, targets: [stat], race: "Human", armorTypes: ["cloth"]};
  assert.equal(M.eligible(legacyElfcraft, base).length, 0);
  const unpinned = await S.solveLexicographic(M.buildModel(legacyElfcraft.map(historicalVariant), base), highs);
  assert.equal(unpinned.chosen[0].variant.variant_id, "Elfcrafted Robe");
  for (const armor of legacyElfcraft) {
    const name = armor.variant_id;
    const owned = I.parseTroveCsv("Name,Quantity\n" + name + ",1");
    const pool = I.filterItemsToOwned(d.items, owned.ownedNames);
    assert.deepStrictEqual(pool, [armor]);
    const query = {...base, race: armor.race_req || "Human", armorTypes: ["cloth", "light", "medium"],
      slotConstraints: {Armor: {type: "pin", variant_id: name}}};
    const prior = historicalVariant(armor);
    assert.ok(M.pinConflict(prior, {...query, mlCap: 9}));
    assert.equal(M.pinConflict(prior, query), null);
    const store = {getItem() { return this.value; }, setItem(k, v) { this.value = v; }};
    assert(Store.saveCharacter(Store.serializeCharacter(name, {priorities: [stat]}, {query}), store).ok);
    const saved = Store.loadCharacter(name, store);
    const blocked = await S.solveLexicographic(M.buildModel(pool, saved.query), highs);
    assert.match(blocked.reason, /Source verification pending/);
    const result = await S.solveLexicographic(M.buildModel([prior], saved.query), highs);
    assert.equal(result.status, "optimal");
    assert.equal(result.chosen[0].variant.variant_id, name);
    // Preserve the prior optimizer output only. This does not verify the spell mechanic.
    assert.equal(result.effective[stat], 7);
  }
});

test("#1374 only current Elfcraft trades appear as live sources", () => {
  const F = require("../web/farming");
  const R = require("../web/results");
  const B = require("../web/browse");
  const plan = variant => F.farmingPlan({snapshot: {chosen: [{slot: "Armor", variant}]}});
  for (const suffix of ["Breastplate", "Docent", "Leather Armor", "Plate Armor", "Robe"]) {
    const v = item("Elfcraft " + suffix);
    assert.equal(v.location_kind, "crafting");
    assert.equal(v.location_url, "https://ddowiki.com/page/Elfcraft_Armor");
    assert.equal(plan(v).sources[0].name, "Elfcraft Armor");
    assert.equal(B.noDropBadge(v), "");
    assert.equal(v.historical_source, undefined);
  }
  for (const v of legacyElfcraft) {
    const p = plan(v);
    assert.match(B.noDropBadge(v), /no known live drop source/i);
    assert.deepStrictEqual(p.sources, []);
    assert.deepStrictEqual(p.groups, []);
    assert.deepStrictEqual(p.retired.map(x => x.item), [v.variant_id]);
    for (const text of [R.farmingPanel(p, {}), F.farmingMarkdown(p), R.sourceLine(v)]) {
      assert.match(text, /Historical only — Elfcraft Armor exchange/);
      assert.doesNotMatch(text, /page\/Elfcraft_Armor/);
    }
    assert.ok(F.farmingMarkdown(p).includes(v.wiki_url));
  }
});
