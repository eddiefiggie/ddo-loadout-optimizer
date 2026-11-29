"use strict";
const assert = require("assert");
const path = require("path");
const { test } = require("./_harness");
const D = require("../web/dataset");
const M = require("../web/model");
const S = require("../web/solver");
const dataset = D.normalizeDataset(require("../web/data/items.json"));
const engine = require("../web/vendor/highs")({ locateFile: f => path.resolve(__dirname, "../web/vendor", f) });
function record(id) {
  const item = dataset.items.find(i => i.variant_id === id);
  assert.ok(item, id);
  return item;
}
function slot(item) {
  return { slot: item.slot, cardinality: 1, variants: [item] };
}
function emptyHost(name) {
  return { slot: name, variant_id: name, affixes: [], augment_slots_norm: { colors: ["Yellow"] } };
}
const bulwark = "Legendary Bulwark";
const defs = { [bulwark]: dataset.augment_set_defs[bulwark] };

test("#1006 pinning a set augment suppresses both Gem wildcard groups on its host", async () => {
  const gem = record("Legendary Gem of Many Facets");
  const partners = ["Legendary Sacred Band", "Legendary Green Blade"].map(record);
  const sets = partners.map(p => p.parsed_set_bonuses[0].set);
  sets.forEach((name, i) => assert.ok(gem.joker_set_groups[i].includes(name)));
  // Isolate the placement decision: preserve both real tiers with socketless
  // anchors so only the Gem or an alternate host can take the third copy.
  const anchors = partners.map(p => ({ ...p, augment_slots_norm: { colors: [] } }));
  for (const alternate of [false, true]) {
    const hosts = ["Boots", "Belt"].map(emptyHost);
    if (alternate) hosts.push(emptyHost("Helmet"));
    const result = await S.solveLexicographic({
      worn: [...anchors, gem, ...hosts].map(slot), mlCap: 36,
      targets: ["Radiance", "Impulse"], pinnedSets: [bulwark], augment_set_defs: defs,
    }, await engine);
    assert.equal(result.status, "optimal");
    const copies = result.setAugmentsPlaced;
    assert.equal(new Set(copies.map(c => c.host)).size, 3);
    const gemCopy = copies.find(c => c.host === gem.variant_id);
    assert.equal(Boolean(gemCopy), !alternate);
    if (gemCopy) assert.ok(["Green", "Yellow"].includes(gemCopy.slot_color));
    const active = result.setsActive.map(s => s.set);
    assert.ok(active.includes(bulwark));
    for (const set of sets) assert.equal(active.includes(set), alternate, set);
  }
});

test("Gem random set 1 completes only the selected Wiki tier", async () => {
  for (const prefix of ["", "Epic ", "Legendary "]) {
    const gem = record(prefix + "Gem of Many Facets");
    const belt = record(prefix + "Belt of the Mroranon");
    const cloak = record(prefix + "Cloak of the Silver Concord");
    const chosen = prefix + "Mroranon's Might";
    const other = prefix + "Silver Concord's Subtlety";
    assert.ok([chosen, other].every(set => gem.joker_set_groups[0].includes(set)));
    const result = await S.solveLexicographic({
      worn: [gem, belt, cloak].map(slot), mlCap: 36, targets: ["Strength", "Armor-Piercing"],
    }, await engine);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.jokerPlaced.map(pick => pick.set), [chosen]);
    assert.deepStrictEqual(result.setsActive.map(tier => tier.set), [chosen]);
    const bonuses = result.breakdown.Strength.filter(row => row.sourceKind === "set");
    assert.deepStrictEqual(bonuses.map(row => row.value), [prefix === "" ? 1 : prefix === "Epic " ? 2 : 3]);
  }
});

test("Gem prefix supplies the third Kundarak piece while a competing Raven roll stays inactive", async () => {
  for (const prefix of ["", "Epic ", "Legendary "]) {
    const gem = record(prefix + "Gem of Many Facets");
    const partners = ["Kundarak Delving Boots", "Kundarak Delving Suit", "Raven's Sight"].map(n => record(prefix + n));
    const set = prefix + "Kundarak Delving Equipment";
    assert.ok([set, prefix + "Raven's Eye"].every(n => gem.joker_set_groups[0].includes(n)));
    const result = await S.solveLexicographic({
      worn: [gem, ...partners].map(slot), mlCap: 36, targets: ["Sneak Attack Dice", "Search"],
    }, await engine);
    assert.strictEqual(result.status, "optimal");
    assert.deepStrictEqual(result.jokerPlaced.map(pick => pick.set), [set]);
    assert.deepStrictEqual(result.setsActive.map(tier => tier.set), [set]);
  }
});

test("#1005 Bulwark and worn Legendary Conditioning use one percentage maximum", async () => {
  const vocab = D.buildPickerVocabulary(dataset);
  assert.deepEqual(D.migratePriorities(["Maximum Hit Points", "Conditioning"], vocab).priorities, ["Conditioning"]);
  const gem = record("Legendary Gem of Many Facets");
  const ring = record("Legendary Sacred Band");
  const gloves = record("Legendary Burrowing Claws");
  for (const [mlCap, items, expected] of [
    [5, [record("Gem of Many Facets")], 0], [20, [record("Epic Gem of Many Facets")], 0],
    [36, [gem, ring], 0], [36, [gem, ring, gloves], 10],
    [36, [gem, ring, record("Baphomet's Reign")], 15],
  ]) {
    const query = { mlCap, race: "Human", armorTypes: ["light"], style: "ranged",
      targets: ["Conditioning", "False Life"], craftingRung: "everything", includeArtifact: true,
      ownedSetAugments: [bulwark], pinnedSets: expected === 10 ? [] : [bulwark],
      slotConstraints: Object.fromEntries(items.map(i => [i.slot, { type: "pin", variant_id: i.variant_id }])) };
    const model = M.buildModel(items, query, [], [], [], [], {}, [], defs);
    const result = await S.solveLexicographic(model, await engine);
    assert.equal(result.status, "optimal");
    assert.equal(result.effective.Conditioning, expected);
    assert.equal(result.effective["False Life"], 0);
    if (expected === 15) assert.equal(result.setPinReport[0].verdict, "pinned");
    assert.equal(result.setAugmentsPlaced.length, expected ? 3 : 0);
    if (mlCap < 30) assert.match(result.setPinReport[0].why, /ML 30/);
  }
});

test("#1000 and #1013 Skull and Volley select-one ability craft, same-type cloak and generic nonraid control", async () => {
  const skull = record("The Skull of the Horned King");
  const volley = record("The Volley's Aria");
  const cloak = record("Cloak of Summer's End (level 36)");
  const gloves = record("Legendary Burrowing Claws");
  const abilities = ["Constitution", "Strength", "Dexterity", "Intelligence", "Wisdom", "Charisma"];
  for (const [items, targets, expected] of [
    ...abilities.map(ability => [[skull], [ability], 16]),
    [[skull, cloak], ["Constitution"], 16], [[gloves], ["Constitution"], 15],
    ...abilities.map(ability => [[volley], [ability], 16]),
    [[volley], abilities, 16], [[skull], abilities, 16],
  ]) {
    const query = { mlCap: 36, race: "Human", armorTypes: ["light"], style: "ranged",
      targets, includeArtifact: false, craftingRung: "everything",
      slotConstraints: Object.fromEntries(items.map(i => [i.slot, { type: "pin", variant_id: i.variant_id }])) };
    const model = M.buildModel(items, query, [], dataset.nearly_complete, [], [], {}, [], {}, null,
      dataset.nearly_complete_per_item, [], []);
    const result = await S.solveLexicographic(model, await engine);
    assert.equal(result.status, "optimal");
    assert.equal(result.effective[targets[0]], items.includes(cloak) ? 23 : expected);
    assert.equal(result.ncPlaced.length, 1);
    const craft = result.ncPlaced[0];
    assert.equal(craft.item, items[0].variant_id);
    assert.equal(craft.bonus_type, "Enhancement");
    assert.equal(craft.value, expected);
    for (const other of targets.slice(1)) assert.equal(result.effective[other], 0);
  }
});

test("Gem suffix activates one Desert tier and loses it on a suppressed host", async () => {
  for (const [prefix, value] of [["", 2], ["Epic ", 4], ["Legendary ", 6]]) {
    const gem = record(prefix + "Gem of Many Facets");
    const chosen = "The " + prefix + "Desert's Starless Nights";
    const other = "The " + prefix + "Desert's Writhing Storm";
    const anchors = ["Bracers of the Demon's Consort", "Cloak of the Zephyr"].map(name =>
      ({ ...record(prefix + name), augment_slots_norm: { colors: [] } }));
    assert.ok([chosen, other].every(set => gem.joker_set_groups[1].includes(set)));
    const model = { worn: [gem, ...anchors].map(slot), mlCap: 36, targets: ["Void Lore", "Lightning Lore"] };
    const result = await S.solveLexicographic(model, await engine);
    assert.equal(result.status, "optimal");
    assert.deepStrictEqual(result.jokerPlaced.map(p => p.set), [chosen]);
    assert.deepStrictEqual(result.setsActive.map(t => t.set), [chosen]);
    assert.deepStrictEqual(result.breakdown["Void Lore"].filter(r => r.sourceKind === "set").map(r => r.value), [value]);
    if (prefix === "Legendary ") {
      const suppressed = await S.solveLexicographic({ ...model,
        worn: [...model.worn, ...["Boots", "Belt"].map(name => slot(emptyHost(name)))],
        pinnedSets: [bulwark], augment_set_defs: defs }, await engine);
      assert.equal(suppressed.status, "optimal");
      assert.ok(suppressed.setAugmentsPlaced.some(copy => copy.host === gem.variant_id));
      assert.deepStrictEqual(suppressed.setsActive.map(t => t.set), [bulwark]);
    }
    if (prefix === "") {
      const ring = await S.solveLexicographic({ ...model,
        ownedMode: true, worn: [record("Mysterious Ring"), ...anchors].map(slot) }, await engine);
      assert.equal(ring.status, "optimal");
      assert.deepStrictEqual(ring.setsActive, []);
    }
  }
});

test("#1035 each Ring copy contributes one farmed heroic set roll", async () => {
  const ring = record("Mysterious Ring");
  const names = ring.joker_set_groups[0];
  assert.equal(names.length, 4);
  assert.ok(ring.duplicable_ring);
  for (const [index, stat] of ["Kinetic Lore", "Fire Lore", "Void Lore", "Lightning Lore"].entries()) {
    const partner = dataset.items.find(i => i.slot !== "Ring" && i.parsed_set_bonuses.some(t => t.set === names[index]));
    assert.ok(partner, names[index]);
    const model = { worn: [ring, partner].map(slot), mlCap: 36, targets: [stat] };
    const result = await S.solveLexicographic(model, await engine);
    assert.deepStrictEqual(result.setsActive.map(s => s.set), [names[index]]);
    assert.deepStrictEqual(result.jokerPlaced.map(p => [p.host, p.origin, p.set]), [[ring.variant_id, "drop", names[index]]]);
    const owned = await S.solveLexicographic({ ...model, ownedMode: true }, await engine);
    assert.deepStrictEqual(owned.setsActive, []);
  }
  const gem = record("Gem of Many Facets");
  const coexist = await S.solveLexicographic({ worn: [ring, gem].map(slot), mlCap: 36,
    targets: ["Void Lore"] }, await engine);
  assert.deepStrictEqual(coexist.setsActive.map(t => t.set), [names[2]]);
  assert.deepStrictEqual(coexist.jokerPlaced.map(p => p.origin || "gem").sort(), ["drop", "gem"]);

  const partner = { ...record("Bracers of the Demon's Consort"), augment_slots_norm: { colors: [] } };
  const suppress = await S.solveLexicographic({ worn: [ring, partner, emptyHost("Belt"), emptyHost("Boots")].map(slot),
    mlCap: 36, targets: ["Void Lore"], pinnedSets: [bulwark], augment_set_defs: defs }, await engine);
  assert.deepStrictEqual(suppress.setsActive.map(t => t.set), [bulwark]);
  assert.deepStrictEqual(suppress.jokerPlaced, []);
  assert.ok(suppress.setAugmentsPlaced.some(p => p.host === ring.variant_id));

  const cap = { mlCap: 3, targets: ["Void Lore"], craftingRung: "everything" };
  assert.equal(M.craftedMlOf(ring, M.queryGates(cap)), 3);
  assert.equal(M.eligible([ring], { ...cap, craftingRung: "printed-only" }).length, 0);
  const model = { worn: [{ ...slot(ring), cardinality: 2 }], mlCap: 36, targets: ["Void Lore"] };
  const result = await S.solveLexicographic(model, await engine);
  assert.equal(result.chosen.length, 2);
  assert.deepStrictEqual(new Set(result.jokerPlaced.map(p => p.host)), new Set(["Mysterious Ring", "Mysterious Ring::twin"]));
  assert.deepStrictEqual(result.setsActive.map(s => s.set), [names[2]]);
  const persist = require("../web/persist");
  const exports = require("../web/exporters");
  const rec = { name: "Rings", inputs: { priorities: ["Void Lore"] },
    snapshot: JSON.parse(JSON.stringify(persist.stripResult(result))) };
  const portable = exports.toPortableJSON(rec);
  assert.deepStrictEqual(portable.resolved.loadout.map(row => row.dropRoll.host).sort(),
    ["Mysterious Ring", "Mysterious Ring::twin"]);
  assert.ok(portable.resolved.loadout.every(row => row.dropRoll.set === names[2] && !row.crafting.length));
  assert.ok(exports.toMarkdown(rec).includes("Required drop roll"));
  const farm = require("../web/farming").farmingPlan(rec);
  assert.equal(farm.sources.flatMap(s => s.items).filter(i => i.item.includes(names[2])).length, 2);
  assert.ok(!farm.crafts.some(c => c.family === "dropRoll"));
});

test("#1035 a suppressed second Ring remains equipped when it hosts Bulwark", async () => {
  const ring = record("Mysterious Ring");
  const result = await S.solveLexicographic({
    worn: [{ ...slot(ring), cardinality: 2 }, slot(emptyHost("Belt"))], mlCap: 36,
    targets: ["Conditioning"], augment_set_defs: defs,
  }, await engine);
  assert.equal(result.effective.Conditioning, 10);
  const worn = new Set(result.chosen.map(c => c.variant.variant_id));
  assert.ok(worn.has("Mysterious Ring::twin"));
  assert.ok(result.setAugmentsPlaced.every(p => worn.has(p.host)));
});

test("#1037 Platinum Knuckles occupy Gloves and count once toward Part of the Family", async () => {
  for (const [prefix, value] of [["", 10], ["Legendary ", 15]]) {
    const [wraps, gloves, sigil, armor] = ["Platinum Knuckles", "Hammerfist", "Family Recruit Sigil", "Enforcer's Coat"]
      .map(n => record(prefix + n));
    const engineInstance = await engine;
    const solve = (pool, pins, ownedMode = false) => {
      const query = { targets: ["Melee Power"], mlCap: 36, style: "unarmed", race: "Human",
        armorTypes: ["medium", "light"], ownedMode, craftingRung: "printed-only",
        slotConstraints: Object.fromEntries(pins.map(v => [v.slot === "Weapon" ? "Main Hand" : v.slot,
          { type: "pin", variant_id: v.variant_id }])) };
      return S.solveLexicographic(M.buildModel(pool, query), engineInstance);
    };
    const impossible = await solve([wraps, gloves, sigil], [wraps, gloves, sigil], true);
    assert.equal(impossible.status, "infeasible");
    assert.match(impossible.reason, /occupies both.*Gloves/);
    const free = await solve([wraps, gloves, sigil], []);
    assert.equal(free.status, "optimal");
    assert.deepStrictEqual(free.setsActive, []);
    const legal = await solve([wraps, armor, sigil, gloves], [wraps, armor, sigil], true);
    assert.equal(legal.status, "optimal");
    assert.equal(legal.chosen.filter(c => c.variant.variant_id === wraps.variant_id).length, 1);
    assert.ok(!legal.chosen.some(c => c.variant.variant_id === gloves.variant_id));
    assert.equal(legal.breakdown["Melee Power"].find(r => r.sourceKind === "set").value, value);
    const rec = { name: "Knuckles", inputs: {}, snapshot: require("../web/persist").stripResult(legal) };
    const exportText = require("../web/exporters").toMarkdown(rec);
    assert.ok(exportText.includes("also occupies Gloves"));
    assert.ok(!exportText.includes("Hammerfist"));
    const farm = require("../web/farming").farmingPlan(rec);
    assert.ok(!farm.sources.flatMap(s => s.items).some(i => i.item.includes("Hammerfist")));
  }
  const control = dataset.items.find(v => v.type === "Handwraps" && !v.also_occupies && v.ml <= 15);
  assert.ok(control);
  const gloves = record("Hammerfist");
  const result = await S.solveLexicographic(M.buildModel([control, gloves], {
    mlCap: 36, targets: ["Melee Power"], style: "unarmed", race: "Human",
    slotConstraints: { "Main Hand": { type: "pin", variant_id: control.variant_id },
      Gloves: { type: "pin", variant_id: gloves.variant_id } },
  }), await engine);
  assert.equal(result.status, "optimal");
  assert.equal(result.chosen.length, 2);
});

test("#1035 a floated second Ring is reported only for required socket capacity", async () => {
  const ring = record("Mysterious Ring");
  const aug = record("Arrowbound Topaz");
  const model = { worn: [{ ...slot(ring), cardinality: 2 }], targets: ["Doubleshot"], mlCap: 36, augments: [aug] };
  const optimum = await S.solveLexicographic(model, await engine);
  const alternate = S.solveConstrained(optimum.program, await engine, { objectiveStat: "Doubleshot", tieBreak: false });
  for (const result of [optimum, alternate]) {
    assert.equal(result.effective.Doubleshot, 4);
    assert.equal(result.augmentsPlaced.length, 1);
    assert.equal(result.chosen.length, 1);
  }
});

test("#1035 an ordinary Starless member needs only one farmed Ring roll", async () => {
  const ring = record("Mysterious Ring");
  const bracers = record("Bracers of the Demon's Consort");
  const model = { worn: [{ ...slot(ring), cardinality: 2 }, slot(bracers)],
    mlCap: 36, targets: ["Void Lore"] };
  const optimum = await S.solveLexicographic(model, await engine);
  const alternate = S.solveConstrained(optimum.program, await engine, { objectiveStat: "Void Lore", tieBreak: false });
  for (const result of [optimum, alternate]) {
    assert.equal(result.effective["Void Lore"], optimum.effective["Void Lore"]);
    assert.deepStrictEqual(result.chosen.map(c => c.variant.variant_id).sort(), [bracers.variant_id, ring.variant_id]);
    assert.deepStrictEqual(result.jokerPlaced.map(p => p.host), [ring.variant_id]);
    assert.equal(result.setsActive[0].set, ring.joker_set_groups[0][2]);
    const snapshot = require("../web/persist").stripResult(result);
    const farm = require("../web/farming").farmingPlan({ inputs: {}, snapshot });
    assert.equal(farm.sources.flatMap(s => s.items).filter(i => i.item.includes(ring.variant_id)).length, 1);
  }
});

test("Sphere of Souls offers one Feytwisted season, with no inferred owned roll", async () => {
  const sphere = record("Sphere of Souls");
  const seasons = ["Autumn", "Spring", "Summer", "Winter"].map(s => "Eminence of " + s);
  assert.deepStrictEqual(sphere.joker_set_groups, [seasons]);
  assert.equal(sphere.set_bonus.length, 0);
  for (const season of seasons) {
    const partner = dataset.items.find(i => i.variant_id !== sphere.variant_id && i.slot !== sphere.slot
      && i.parsed_set_bonuses.some(t => t.set === season));
    const tiers = sphere.drop_roll_tiers.filter(t => t.set === season);
    assert.deepStrictEqual(tiers.map(t => t.pieces_required), [2, 3, 4, 5, 6, 7]);
    assert.deepStrictEqual(tiers, partner.parsed_set_bonuses.filter(t => t.set === season));
    const model = { worn: [sphere, partner].map(slot), targets: [tiers[0].affixes[0].stat], mlCap: 36 };
    const result = await S.solveLexicographic(model, await engine);
    assert.deepStrictEqual(result.jokerPlaced.map(p => [p.set, p.origin]), [[season, "drop"]]);
    const snapshot = JSON.parse(JSON.stringify(require("../web/persist").stripResult(result)));
    const rec = {name: "Season", inputs: {}, snapshot};
    const output = require("../web/exporters").toPortableJSON(rec);
    const row = output.resolved.loadout.find(r => r.dropRoll);
    assert.equal(row.dropRoll.set, season);
    assert.equal(row.dropRoll.wiki_url, sphere.set_drop_roll_source);
    assert.ok(require("../web/farming").farmingPlan(rec).sources.flatMap(s => s.items)
      .some(i => i.item.includes("Sphere of Souls") && i.item.includes(season)));
    for (const constraint of [{ownedMode: true}, {excludedSets: [season]}]) {
      const restricted = await S.solveLexicographic({...model, ...constraint}, await engine);
      assert.deepStrictEqual(restricted.jokerPlaced, []);
    }
  }
});

test("Wiki cohort preserves each ordinary member and every typed threshold", () => {
  const expected = require("./fixtures/wiki-batch-20.json");
  assert.equal(Object.keys(expected).length, 21);
  for (const [name, entry] of Object.entries(expected)) {
    const members = dataset.items.filter(i => i.set_bonus.some(b => b.set === name));
    assert.deepStrictEqual(members.map(i => i.variant_id).sort(), entry.members, name);
    for (const member of members) {
      const actual = Object.fromEntries(member.parsed_set_bonuses.filter(t => t.set === name).map(t => {
        assert.ok(t.wiki_url.includes("oldid=730838"), name);
        return [t.pieces_required, t.affixes.map(a => [a.stat, a.bonus_type, a.value, a.unit])];
      }));
      assert.deepStrictEqual(actual, entry.tiers, name);
    }
  }
});
