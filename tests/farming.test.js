// #501 — the farming list: grouping, the gaps it must state rather than hide,
// and per-character progress. Pure logic; a fake Storage stands in for the
// browser's.
// Run: node tests/farming.test.js
const assert = require("assert");
const F = require("../web/farming.js");
const R = require("../web/results.js");

const { test } = require("./_harness");

function fakeStorage(limit) {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => {
      if (limit != null && String(v).length > limit) {
        const e = new Error("quota"); e.name = "QuotaExceededError"; throw e;
      }
      map.set(k, String(v));
    },
    removeItem: (k) => map.delete(k),
  };
}

const it = (id, slot, loc, ml, extra) => ({
  slot, variant: Object.assign({ variant_id: id, minimum_level: ml, location_quest: loc,
    affixes: [], set_bonus: [] }, extra || {}),
});
function rec(chosen) {
  return { name: "T", inputs: { priorities: [] },
    snapshot: { status: "optimal", chosen, effective: {}, perTarget: {}, breakdown: {},
      setsActive: [], augmentsPlaced: [] } };
}

test("#501: sources are ordered by how much each one gives you", () => {
  // The ordering IS the feature. "Three of your items drop here" turns thirteen
  // lookups into one run, and it is the only thing this list tells a player that
  // the Loadout tab does not.
  const plan = F.farmingPlan(rec([
    it("Lone Boots", "Feet", "Blue Water Inn", 30),
    it("Tor Ring", "Ring", "Gianthold Tor", 30),
    it("Tor Cloak", "Cloak", "Gianthold Tor", 30),
  ]));
  assert.deepStrictEqual(plan.sources.map((s) => s.name), ["Gianthold Tor", "Blue Water Inn"],
    "the richest run leads, whatever order the slots came in");
});

test("#501: two of the same item is TWO, not one", () => {
  // A build wearing two of the same ring needs two of them. A list that says
  // "1" has told the player to stop farming too early.
  const plan = F.farmingPlan(rec([
    it("Twin Ring", "Ring", "Gianthold Tor", 30),
    it("Twin Ring", "Ring", "Gianthold Tor", 30),
  ]));
  const entry = plan.sources[0].items[0];
  assert.strictEqual(entry.copies, 2, "both copies counted");
  assert.deepStrictEqual(entry.slots, ["Ring", "Ring"], "and both slots named");
  assert.strictEqual(plan.counts.items, 2, "the headline count is copies, not distinct names");
  assert.strictEqual(plan.counts.distinctItems, 1, "…and the distinct count is kept separately");
  assert.ok(/×2/.test(R.farmingPanel(plan, {}, {})), "the view prints the multiplier");
});

test("#501: an item with no recorded source is a visible group, never dropped", () => {
  // 211 of 8,047 gear variants carry no location. Filtering them out would give
  // the cleanest possible list and silently omit items the player must still go
  // and get — the exclude-until-verified rule cuts the other way here: disclose
  // the gap, do not hide the item.
  const plan = F.farmingPlan(rec([
    it("Tor Ring", "Ring", "Gianthold Tor", 30),
    it("Mystery Belt", "Belt", null, 30),
  ]));
  assert.deepStrictEqual(plan.unsourced.map((u) => u.item), ["Mystery Belt"]);
  const html = R.farmingPanel(plan, {}, {});
  assert.ok(/Source not recorded/.test(html), "it has its own heading");
  assert.ok(/Mystery Belt/.test(html), "…and the item is listed under it");
  assert.ok(/gap in the data, not a claim/.test(html),
    "and the heading does not overclaim — no location is a gap, not proof of unobtainability");
});

test("#501: the no-known-source flag survives onto the farming list", () => {
  // #262's disclosure matters MORE here than anywhere else in the app: this is
  // the surface that sends a player out to hunt for the thing.
  const Pj = require("../web/projection.js");
  const plan = F.farmingPlan(rec([
    it("Ghost Gloves", "Gloves", "Special event items", 30, { no_drop_source: true }),
  ]));
  assert.strictEqual(plan.sources[0].items[0].noDropSource, true);
  const html = R.farmingPanel(plan, {}, {});
  assert.ok(html.includes(Pj.NO_DROP_SOURCE_WORDING), "the ONE shared wording, not a respelling");
  assert.ok(F.farmingMarkdown(plan, {}).includes(Pj.NO_DROP_SOURCE_WORDING),
    "and the export carries it too — a shared list must not drop the warning");
});

test("#501/#495: a sourced pack is named, and an unsourced one is still stated", () => {
  // #501 pinned that the pack gap was disclosed on every surface and never guessed.
  // #495 closed the gap where the DDO wiki states a pack — so the promise changes
  // shape but not substance: name it when it is sourced, SAY SO when it is not, and
  // guess it in neither case. Both halves are pinned here.
  const v = (id, q, pack, kind) => ({ slot: "Ring", variant: {
    variant_id: id, slot: "Ring", ml: 30, minimum_level: 30, affixes: [],
    location_quest: q, location_pack: pack, location_kind: kind } });

  const named = F.farmingPlan({ snapshot: { chosen: [
    v("Tor Ring", "Gianthold Tor", "Ruins of Gianthold", "pack-quest")] } });
  assert.strictEqual(named.sources[0].adventurePack, "Ruins of Gianthold");
  assert.ok(/Ruins of Gianthold/.test(R.farmingPanel(named, {}, {})), "named on the panel");

  const gap = F.farmingPlan({ snapshot: { chosen: [
    v("Odd Ring", "Random", null, "unknown")] } });
  assert.strictEqual(gap.sources[0].adventurePack, null,
    "explicitly null, so a view renders the gap rather than nothing");
  assert.ok(/Adventure pack not recorded/.test(R.farmingPanel(gap, {}, {})), "stated per source");
  assert.ok(/Source unknown/.test(F.farmingMarkdown(gap, {})),
    "and the export names the remainder rather than claiming full coverage");
});

test("#495: a non-pack source says why it has no pack, rather than 'not recorded'", () => {
  // The wordings differ because the facts do. A vendor has no pack because a vendor
  // is not pack content; collapsing that into "not recorded" would imply a missing
  // datum where there is nothing to miss.
  const vendor = F.farmingPlan({ snapshot: { chosen: [{ slot: "Belt", variant: {
    variant_id: "V Belt", slot: "Belt", ml: 20, location_quest: "Morten Edgewright",
    location_pack: null, location_kind: "vendor" } }] } });
  const html = R.farmingPanel(vendor, {}, {});
  assert.ok(/not pack content/.test(html), `vendor wording: ${html.slice(0, 0) || "missing"}`);
  assert.ok(!/Adventure pack not recorded/.test(html), "and NOT the missing-datum wording");
});

test("#285: a crafted item names its predecessor instead of landing in 'no source'", () => {
  // These items are not unobtainable — the wiki documents exactly how to get them,
  // and before the backfill the farming list said "Source unknown", which is the
  // least useful thing it could say about them.
  const v = (id, quest, kind, lineage) => ({ slot: "Ring", variant: {
    variant_id: id, slot: "Ring", ml: 30, location_quest: quest,
    location_pack: null, location_kind: kind, location_lineage: lineage } });
  const plan = F.farmingPlan({ snapshot: { chosen: [
    v("Epic Thing", "", "crafting", { kind: "epic-crafted", from: "Thing" }),
    v("Legendary Thing", "", "crafting", { kind: "legendary-crafted", from: "Epic Thing" }),
  ] } });
  assert.strictEqual(plan.unsourced.length, 0, "neither is 'no source' any more");
  const names = plan.sources.map((s) => s.name).sort();
  assert.deepStrictEqual(names,
    ["Epic-crafted from Thing", "Legendary-crafted from Epic Thing"],
    "each names ONE step, the way the wiki states it");
  assert.deepStrictEqual(plan.groups.map((g) => g.name), ["Crafting"],
    "and they group as crafting, not under a pack they do not have");
});

test("#285: an item with a real source is NOT re-filed under its lineage", () => {
  // The lineage is extra information about such an item, not a replacement for the
  // quest it already tells the player about.
  const plan = F.farmingPlan({ snapshot: { chosen: [{ slot: "Ring", variant: {
    variant_id: "Base Thing", slot: "Ring", ml: 20, location_quest: "Some Quest",
    location_pack: "A Pack", location_kind: "pack-quest",
    location_lineage: { kind: "epic-crafted", from: "Older Thing" } } }] } });
  assert.strictEqual(plan.sources[0].name, "Some Quest", "the real source still wins");
  assert.strictEqual(plan.groups[0].name, "A Pack");
});

test("#495: sources group by pack first, with siblings for what is not pack content", () => {
  const v = (id, q, pack, kind) => ({ slot: "Ring", variant: {
    variant_id: id, slot: "Ring", ml: 30, location_quest: q,
    location_pack: pack, location_kind: kind } });
  const plan = F.farmingPlan({ snapshot: { chosen: [
    v("a", "Gianthold Tor", "Ruins of Gianthold", "pack-quest"),
    v("b", "The Crucible", "Ruins of Gianthold", "pack-quest"),
    v("c", "Morten Edgewright", null, "vendor"),
    v("d", "Ritual Table", null, "crafting"),
    v("e", "Random", null, "unknown"),
  ] } });
  const names = plan.groups.map((g) => g.name);
  assert.strictEqual(names[0], "Ruins of Gianthold", "packs lead — 'do I own this?' first");
  assert.strictEqual(plan.groups[0].sources.length, 2, "two quests, one pack, one run");
  assert.strictEqual(plan.groups[0].itemCount, 2);
  assert.deepStrictEqual(names.slice(1).sort(),
    ["Crafting", "Source unknown", "Vendors"], "the rest are SIBLING groups, not one bucket");
  assert.ok(plan.groups.slice(1).every((g) => !g.isPack));
});

// The augment hunting list. Augments carry no `location_quest`; the build stamps
// the wiki's own `locations` field onto the named ones (src/wiki_links.py), and
// the list states which of four facts applies to each gem rather than one vague
// "no data".
const AUGS = new Map([
  ["Legendary Sapphire of Riposte", { variant_id: "Legendary Sapphire of Riposte", category: "augment",
    augment_page_url: "https://ddowiki.com/page/Item:Legendary_Sapphire_of_Riposte",
    augment_locations: [
      { place: "ToEE: Depths of the Temple", place_url: "https://ddowiki.com/page/ToEE:_Depths_of_the_Temple", how: "loot", detail: "Any rare encounter chest" },
      { place: "Zoo Creeper", place_url: "https://ddowiki.com/page/Zoo_Creeper", how: "loot", detail: "end chest" }] }],
  ["Solar Gem of Attack (Legendary)", { variant_id: "Solar Gem of Attack (Legendary)", category: "augment",
    augment_page_url: "https://ddowiki.com/page/Item:Solar_Gem_of_Attack_(Legendary)",
    augment_locations: [
      { place: "Zoo Creeper", place_url: "https://ddowiki.com/page/Zoo_Creeper", how: "loot", detail: "end chest (rare)" },
      { place: "Zoo Creeper", place_url: "https://ddowiki.com/page/Zoo_Creeper", how: "loot", detail: "optional chest" }] }],
  ["Diamond of Constitution +12", { variant_id: "Diamond of Constitution +12", category: "augment", acquirable: true,
    augment_page_url: "https://ddowiki.com/page/Item:Diamond_of_Constitution_%2B12" }],
  ["Solar Gem of Attack (Epic)", { variant_id: "Solar Gem of Attack (Epic)", category: "augment" }],
]);
const HUNT_IN = [
  { host: "Ring A", name: "Legendary Sapphire of Riposte" },
  { host: "Ring B", name: "Legendary Sapphire of Riposte" },
  { host: "Helm", name: "Solar Gem of Attack (Legendary)" },
  { host: "Belt", name: "Diamond of Constitution +12" },
  { host: "Belt", name: "Solar Gem of Attack (Epic)" },
  { host: "Belt", name: "Renamed Upstream" },
];

test("hunt: each augment states which of the four facts applies", () => {
  const h = F.huntingList(HUNT_IN, AUGS);
  const by = Object.fromEntries(h.items.map((a) => [a.name, a]));
  assert.strictEqual(by["Legendary Sapphire of Riposte"].status, "named");
  assert.strictEqual(by["Diamond of Constitution +12"].status, "common",
    "an acquirable augment is bought or found anywhere, not farmed");
  assert.strictEqual(by["Solar Gem of Attack (Epic)"].status, "no-page",
    "a named augment the wiki has no page for is NOT 'common' and NOT 'unknown'");
  assert.strictEqual(by["Renamed Upstream"].status, "unknown", "no record reached the list");
  assert.strictEqual(new Set(Object.values(F.HUNT_STATUS_WORDING)).size, 3,
    "three distinct sentences for the three statuses with no locations");
});

test("hunt: one row per augment, with every host and copy counted", () => {
  const h = F.huntingList(HUNT_IN, AUGS);
  const rip = h.items.find((a) => a.name === "Legendary Sapphire of Riposte");
  assert.strictEqual(rip.copies, 2, "two slotted copies means farm two");
  assert.deepStrictEqual(rip.hosts, ["Ring A", "Ring B"]);
  assert.strictEqual(h.items.filter((a) => a.name === rip.name).length, 1, "deduplicated");
  assert.strictEqual(h.items[0].status, "named", "the ones with places to go lead the list");
});

test("hunt: a place yielding several of your augments is a run, counted once per augment", () => {
  const h = F.huntingList(HUNT_IN, AUGS);
  assert.strictEqual(h.runs.length, 1, "only Zoo Creeper drops more than one of them");
  assert.strictEqual(h.runs[0].place, "Zoo Creeper");
  assert.deepStrictEqual(h.runs[0].augments.sort(),
    ["Legendary Sapphire of Riposte", "Solar Gem of Attack (Legendary)"],
    "two lines naming Zoo Creeper for one gem still count that gem once");
});

test("hunt: without a lookup every augment is 'unknown', never silently sourceless", () => {
  const h = F.huntingList(HUNT_IN, null);
  assert.ok(h.items.every((a) => a.status === "unknown"));
});

test("hunt: the panel links each augment and each place to the wiki", () => {
  const plan = F.farmingPlan(rec([it("Host Ring", "Ring", "Gianthold Tor", 30)]));
  plan.hunt = F.huntingList(HUNT_IN, AUGS);
  const html = R.farmingPanel(plan, {}, {});
  assert.ok(/Augment hunting list/.test(html));
  assert.ok(html.includes('href="https://ddowiki.com/page/Item:Legendary_Sapphire_of_Riposte"'), "the augment's own page");
  assert.ok(html.includes('href="https://ddowiki.com/page/Zoo_Creeper"'), "the place it drops in");
  assert.ok(/Places that drop more than one of your augments/.test(html), "the runs lead");
  assert.ok(html.includes(F.HUNT_STATUS_WORDING["no-page"]), "the no-page gem says so");
  assert.ok(html.includes(F.HUNT_STATUS_WORDING.common), "the common gem says so");
  assert.ok(!/href="[^"]*Solar_Gem_of_Attack_\(Epic\)/.test(html), "no link is built for a page that does not exist");
  assert.ok(/rel="noopener"/.test(html) && /target="_blank"/.test(html), "opens in a new tab, without an opener");
});

test("links: a source and its pack link to the wiki only when the build confirmed the page", () => {
  const plan = F.farmingPlan(rec([
    it("Tor Ring", "Ring", "Gianthold Tor", 30, { location_pack: "Ruins of Gianthold", location_kind: "pack-quest",
      location_url: "https://ddowiki.com/page/Gianthold_Tor", location_pack_url: "https://ddowiki.com/page/Ruins_of_Gianthold" }),
    it("Odd Boots", "Feet", "Some Unpaged Place", 30),
  ]));
  const tor = plan.sources.find((s) => s.name === "Gianthold Tor");
  assert.strictEqual(tor.url, "https://ddowiki.com/page/Gianthold_Tor");
  assert.strictEqual(tor.packUrl, "https://ddowiki.com/page/Ruins_of_Gianthold");
  assert.strictEqual(plan.sources.find((s) => s.name === "Some Unpaged Place").url, null);
  const html = R.farmingPanel(plan, {}, {});
  assert.ok(html.includes('href="https://ddowiki.com/page/Gianthold_Tor"'));
  assert.ok(html.includes('href="https://ddowiki.com/page/Ruins_of_Gianthold"'));
  assert.ok(!/<a[^>]*>Some Unpaged Place<\/a>/.test(html), "an unconfirmed title stays plain text");
  const md = F.farmingMarkdown(plan, {});
  assert.ok(md.includes("## [Gianthold Tor](https://ddowiki.com/page/Gianthold_Tor)"));
  assert.ok(md.includes("Adventure pack: [Ruins of Gianthold](https://ddowiki.com/page/Ruins_of_Gianthold)"));
  assert.ok(md.includes("## Some Unpaged Place"), "…and plain in the Markdown too");
});

test("links: a crafting step links to its system's page from the build's confirmed map", () => {
  const plan = F.farmingPlan(rec([it("Host", "Ring", "Gianthold Tor", 30)]),
    { craftUrls: { vik: "https://ddowiki.com/page/Viktranium_Experiment_crafting" } });
  assert.deepStrictEqual(plan.crafts, [], "this fixture prescribes no craft");
  plan.crafts = [{ host: "Host", label: "Slot Dolorous Viktranium augment", family: "vik",
    url: "https://ddowiki.com/page/Viktranium_Experiment_crafting" },
    { host: "Host", label: "Unseal one effect", family: "seal", url: null }];
  const html = R.farmingPanel(plan, {}, {});
  assert.ok(html.includes('href="https://ddowiki.com/page/Viktranium_Experiment_crafting"'));
  assert.ok(/Unseal one effect/.test(html) && !/<a[^>]*>Unseal one effect/.test(html));
});

test("hunt: the render path's augment lookup is hoisted, not in a let's dead zone", () => {
  // The first solve with the hunting list failed outright — "Cannot access
  // 'farmAugById' before initialization" — because renderResults calls
  // currentPlan() from a function declared above the cache's `let`. Nothing in
  // the DOM-free suites drives renderResults end to end, so the source is the
  // only place this is checkable.
  const src = require("fs").readFileSync(require("path").join(__dirname, "..", "web", "results.js"), "utf8");
  assert.ok(/\bvar farmAugById\b/.test(src), "declared with var");
  assert.ok(!/\b(let|const) farmAugById\b/.test(src), "never with let/const");
  assert.ok(/FarmingList\.farmingPlan\(liveRecord\(\), farmOpts\(\)\)/.test(src),
    "and the live plan is built WITH the lookup, or every augment reads 'unknown'");
});

// #867 — the item names themselves link to their own wiki pages.
test("#867: each item name links to its own wiki page, in the panel and the Markdown", () => {
  const plan = F.farmingPlan(rec([
    it("Tor Ring", "Ring", "Gianthold Tor", 30, { wiki_url: "https://ddowiki.com/page/Item:Tor_Ring" }),
    it("Odd Boots", "Feet", null, 30, { wiki_url: "https://ddowiki.com/page/Item:Odd_Boots" }),
    it("Bare Belt", "Belt", "Gianthold Tor", 30),
  ]));
  const html = R.farmingPanel(plan, {}, {});
  assert.ok(/<a class="wiki-link"[^>]*href="https:\/\/ddowiki\.com\/page\/Item:Tor_Ring"[^>]*>Tor Ring<\/a>/.test(html));
  assert.ok(html.includes('href="https://ddowiki.com/page/Item:Odd_Boots"'), "the unsourced group links too");
  assert.ok(/>Bare Belt</.test(html) && !/<a[^>]*>Bare Belt<\/a>/.test(html), "no URL, no link");
  const md = F.farmingMarkdown(plan, {});
  assert.ok(md.includes("- [Tor Ring](https://ddowiki.com/page/Item:Tor_Ring) — Ring"));
  assert.ok(md.includes("- [Odd Boots](https://ddowiki.com/page/Item:Odd_Boots) — Feet"));
  assert.ok(md.includes("- Bare Belt — Belt"));
});

test("#867: the name link is outside the checkbox's label, so a click cannot tick it", () => {
  const plan = F.farmingPlan(rec([it("Tor Ring", "Ring", "Gianthold Tor", 30,
    { wiki_url: "https://ddowiki.com/page/Item:Tor_Ring" })]));
  const html = R.farmingPanel(plan, {}, {});
  const label = html.match(/<label class="farm-check">[\s\S]*?<\/label>/)[0];
  assert.ok(!/<a\b/.test(label), "no link inside the label");
  assert.ok(/aria-label="Collected: Tor Ring"/.test(label), "the box still says what it ticks");
  assert.ok(/data-item="Tor Ring"/.test(label), "and still keys progress by the item");
});

// Deliberately NOT proven red: before #867 no name was a link at all, so this
// passes there vacuously. It guards the new link code against a non-http URL.
test("#867: a non-http URL is never a link, in either surface", () => {
  const plan = F.farmingPlan(rec([it("Odd Ring", "Ring", "Gianthold Tor", 30, { wiki_url: "javascript:alert(1)" })]));
  assert.ok(!/<a[^>]*>Odd Ring<\/a>/.test(R.farmingPanel(plan, {}, {})));
  assert.ok(F.farmingMarkdown(plan, {}).includes("- Odd Ring — Ring"));
});

test("links: a Markdown link cannot be broken by the name it carries", () => {
  const plan = F.farmingPlan(rec([it("R", "Ring", "Odd [Name]", 30,
    { location_url: "https://ddowiki.com/page/Odd_(x)" })]));
  const md = F.farmingMarkdown(plan, {});
  assert.ok(md.includes("## [Odd \\[Name\\]](https://ddowiki.com/page/Odd_(x%29)"), md);
});

test("#501: progress is per character, and a failed write does not look saved", () => {
  const st = fakeStorage();
  assert.deepStrictEqual(F.loadProgress("Sook", st), {}, "nothing ticked to begin with");
  const on = F.toggleAcquired("Sook", "Tor Ring", st);
  assert.strictEqual(on.ok, true);
  assert.deepStrictEqual(F.loadProgress("Sook", st), { "Tor Ring": true });
  // A second character farming the same item has NOT got it because the first did.
  assert.deepStrictEqual(F.loadProgress("Other", st), {}, "progress does not leak between characters");
  const off = F.toggleAcquired("Sook", "Tor Ring", st);
  assert.deepStrictEqual(off.acquired, {}, "toggling again clears it");

  // A store that cannot take the write must report failure, so the caller can
  // put the tick back rather than leave a box looking saved that never was.
  const tiny = fakeStorage(5);
  const res = F.toggleAcquired("Sook", "Tor Ring", tiny);
  assert.strictEqual(res.ok, false, "the failure is reported, not swallowed");
});

test("#501: a ticked item stays on the list", () => {
  // Struck through, not removed. A farming plan you can no longer read is not a
  // record of what you did.
  const plan = F.farmingPlan(rec([it("Tor Ring", "Ring", "Gianthold Tor", 30)]));
  const html = R.farmingPanel(plan, { "Tor Ring": true }, {});
  assert.ok(/is-got/.test(html), "it is marked collected");
  assert.ok(/Tor Ring/.test(html), "…and still listed");
  assert.ok(/checked/.test(html), "with its box checked, so a re-render keeps the state");
});

test("#501: the character name reaches the panel as its own input, not via the query", () => {
  // `query` does not carry the character name, so reading it from there filed
  // every tick under "" — the panel would tell a player with a perfectly good
  // build name to go and name their build. Source-text, because the wiring is
  // not observable from either function's output.
  const src = require("fs").readFileSync(require("path").join(__dirname, "..", "web", "results.js"), "utf8");
  assert.ok(/function renderResults\(container, \{[^}]*characterName[^}]*\}\)/.test(src),
    "renderResults takes it as an option of its own");
  assert.ok(/const farmCharacter = String\(characterName \|\| ""\)\.trim\(\)/.test(src),
    "…and the farming list reads THAT, not query.characterName");
  const wiz = require("fs").readFileSync(require("path").join(__dirname, "..", "web", "wizard.js"), "utf8");
  const passes = (wiz.match(/characterName: state\.characterName/g) || []).length;
  const renders = (wiz.match(/renderResults\(box, \{/g) || []).length;
  assert.strictEqual(passes, renders,
    "every renderResults call site passes it — a missed one silently stops saving ticks on that path");
});

console.log("\n-- merge on restore (doc-review round 1) --");

test("MERGE: a restore keeps ticks recorded since the export", () => {
  // The shipped bug. writeProgress replaced the whole store, so importing a
  // backup wiped every acquisition the player had ticked since that export.
  const st = fakeStorage();
  F.toggleAcquired("LocalBuild", "Local Item", st);
  F.mergeProgress({ FileBuild: { "File Item": true } }, st);
  const got = F.readProgress(st);
  assert.deepStrictEqual(Object.keys(got).sort(), ["FileBuild", "LocalBuild"],
    "both characters survive the restore");
  assert.strictEqual(got.LocalBuild["Local Item"], true, "the local tick is not lost");
});

test("MERGE: an incoming character REPLACES that character's own ticks", () => {
  // Per-character, the backup is the record: a tick is a boolean with no
  // timestamp, so an untick made before the export cannot be told apart from a
  // tick made after it. Merging within one character would resurrect unticked
  // items forever; merging BETWEEN characters is unambiguous and is what this
  // does.
  const st = fakeStorage();
  F.toggleAcquired("Build", "Old Item", st);
  F.mergeProgress({ Build: { "New Item": true } }, st);
  assert.deepStrictEqual(F.readProgress(st).Build, { "New Item": true });
});

test("MERGE: falsy and malformed entries are sanitized at the boundary", () => {
  const st = fakeStorage();
  F.mergeProgress({ A: { keep: true, drop: false, gone: 0 }, B: null, C: "nope" }, st);
  const got = F.readProgress(st);
  assert.deepStrictEqual(got.A, { keep: true }, "only true survives");
  assert.ok(!("B" in got) && !("C" in got), "a non-object character entry is not stored");
});

test("MERGE: a failed write reports failure rather than a silent loss", () => {
  const st = fakeStorage(1);
  assert.strictEqual(F.mergeProgress({ A: { x: true } }, st).ok, false,
    "the caller must be able to tell the player the restore did not land");
});

// ---- #518: moving a character's progress to a new name --------------------

test("#518: renameProgress moves every tick to the new key and leaves nothing behind", () => {
  const st = fakeStorage();
  F.toggleAcquired("Aurelia", "Bloodrage Crystal", st);
  F.toggleAcquired("Aurelia", "Legendary Ring", st);
  F.toggleAcquired("Aurelia", "Epic Cloak", st);
  assert.strictEqual(F.renameProgress("Aurelia", "Aurelia Mk2", st).ok, true);
  const got = F.readProgress(st);
  assert.deepStrictEqual(got["Aurelia Mk2"],
    { "Bloodrage Crystal": true, "Legendary Ring": true, "Epic Cloak": true });
  assert.ok(!("Aurelia" in got), "the old key is gone, not merely emptied");
});

test("#518: renaming a character with no progress succeeds with nothing to do", () => {
  // A build with no ticks is renamed like any other. Reporting failure here
  // would abort the rename for the commonest case.
  const st = fakeStorage();
  F.toggleAcquired("Someone Else", "Item", st);
  const r = F.renameProgress("Bare", "Bare Mk2", st);
  assert.strictEqual(r.ok, true);
  assert.strictEqual(r.missing, true, "the caller can still tell nothing moved");
  assert.ok(!("Bare Mk2" in F.readProgress(st)), "and no empty entry is invented");
});

test("#518: every other character's progress is untouched by a move", () => {
  const st = fakeStorage();
  F.toggleAcquired("Aurelia", "A", st);
  F.toggleAcquired("Bram", "B", st);
  F.toggleAcquired("Kestrel", "C", st);
  F.renameProgress("Aurelia", "Aurelia Mk2", st);
  const got = F.readProgress(st);
  assert.deepStrictEqual(got.Bram, { B: true });
  assert.deepStrictEqual(got.Kestrel, { C: true });
});

test("#518: a failed write reports failure and leaves the stored blob as it was", () => {
  const st = fakeStorage();
  F.toggleAcquired("Aurelia", "A", st);
  const before = st.getItem(F.PROGRESS_KEY);
  const tiny = {
    getItem: st.getItem,
    setItem: () => { const e = new Error("quota"); e.name = "QuotaExceededError"; throw e; },
    removeItem: st.removeItem,
  };
  assert.strictEqual(F.renameProgress("Aurelia", "Aurelia Mk2", tiny).ok, false);
  assert.strictEqual(st.getItem(F.PROGRESS_KEY), before,
    "a failed rename must not half-move the entry");
});

test("#518: a move onto an occupied key REPLACES rather than merges", () => {
  // Pinned so the coordinator's collision refusal stays the only thing standing
  // between the two entries. A later caller must not assume a merge that does
  // not happen here.
  const st = fakeStorage();
  F.toggleAcquired("Aurelia", "From Aurelia", st);
  F.toggleAcquired("Bram", "From Bram", st);
  F.renameProgress("Aurelia", "Bram", st);
  assert.deepStrictEqual(F.readProgress(st).Bram, { "From Aurelia": true },
    "the destination's own ticks do not survive a move onto it");
});

test("#518: renaming a character to its own name is a no-op success", () => {
  const st = fakeStorage();
  F.toggleAcquired("Aurelia", "A", st);
  assert.strictEqual(F.renameProgress("Aurelia", "Aurelia", st).ok, true);
  assert.deepStrictEqual(F.readProgress(st).Aurelia, { A: true });
});


test("#773: an item the player described is not on the farming checklist", () => {
  // They typed it in because they have it. Listing it as something to go and
  // get — under "no source recorded", which is true of the catalog and false of
  // them — is the worst place to be wrong about acquisition.
  const snap = { chosen: [
    { slot: "Ring", variant: { variant_id: "Real Ring", minimum_level: 30, location_quest: "Somewhere" } },
    { slot: "Off Hand", variant: { variant_id: "My dagger (yours)", minimum_level: 36, player_authored: true } },
  ] };
  const entries = F.equippedEntries(snap);
  assert.deepStrictEqual(entries.map((e) => e.item), ["Real Ring"],
    "only the catalog item is something to farm");
});

test("reviewed direct-quest blanks retain the exact one-step source in farming and exports", () => {
  const E = require("../web/exporters");
  const lineage = require("../data/seed/compendium/crafting_lineage.json").entries;
  const items = require("../web/data/items.json").items;
  const checked = new Set();
  for (const variant of items) {
    const name = variant.source_item;
    const step = lineage[name];
    if (!step && name !== "Golden Guile") continue;
    const source = step
      ? (step.kind === "legendary-crafted" ? "Legendary" : "Epic") + "-crafted from " + step.from
      : "The Lords of Dust";
    if (step) assert.deepStrictEqual(variant.location_lineage, { kind: step.kind, from: step.from });
    const record = { name, inputs: { ml: 36, priorities: [] }, query: { targets: [] },
      snapshot: { status: "optimal", effective: {}, setsActive: [], chosen: [{ slot: variant.slot, variant }] } };
    const plan = F.farmingPlan(record);
    assert.ok(plan.sources.some(s => s.name === source), name);
    assert.ok(F.farmingMarkdown(plan).includes(source), name);
    for (const format of ["toMarkdown", "toCsv", "toBBCode", "toPrintHtml", "toGearset", "toPortableJSON"]) {
      const value = E[format](record);
      const text = typeof value === "string" ? value : JSON.stringify(value);
      assert.ok(text.replace(/&#39;|&apos;/g, "'").includes(source), name + " " + format);
    }
    checked.add(name);
  }
  assert.equal(checked.size, 181);
});
