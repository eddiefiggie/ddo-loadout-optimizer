// Farming list (#501). Turns a solved loadout into the question the optimizer
// leaves unanswered: *where do I actually go to get this?* The app names
// thirteen items and the crafts to apply to them, then leaves the player to
// look each one up by hand.
//
// Pure logic, dual-exported for Node tests. Namespaced global `FarmingList` to
// avoid the single-global-scope collision trap (every web/*.js shares one scope).
(function () {
  "use strict";

  const PROGRESS_KEY = "ddo.farming.v1";

  const _Proj = (typeof Projection !== "undefined") ? Projection
    // eslint-disable-next-line global-require
    : (typeof require !== "undefined" ? require("./projection.js") : null);

  // What the dataset records about where a thing comes from, and — just as
  // importantly — what it does not.
  //
  //   * GEAR carries `location_quest`, a single free-text string naming a quest,
  //     a raid, an NPC vendor, a crafting station, a seasonal event, the DDO
  //     Store, or occasionally something that is not a place at all
  //     ("Advance to level 15"). 7,836 of 8,047 gear variants have one; 211 do
  //     not. Those 211 are a visible group here, never a silent omission.
  //
  //   * AUGMENTS carry no `location_quest` — gear-planner records no acquisition
  //     data for any of them. The DDO wiki does, in the `locations` field of each
  //     augment's own page, and the build stamps that harvest as
  //     `augment_locations` on the 390 named augments that have a page. The 675
  //     acquirable ones are vendor / Mysterious Remnant / random-chest stock by
  //     the wiki's own rarity ruling (#359), and 82 named Epic Solar/Lunar gems
  //     have no wiki page at all. Those three cases are stated as three different
  //     facts in the hunting list below, never collapsed into one.
  //
  //   * ADVENTURE PACK is still not upstream in gear-planner, and #495 supplies it
  //     from a curated, wiki-sourced mapping the build stamps onto each variant as
  //     `location_pack` / `location_kind`. Pack-first grouping is now live — it is
  //     the first question a player asks, do I even own this? — with sibling
  //     top-level groups for the sources that are not pack content.
  //
  //     Coverage is partial ON PURPOSE and the remainder is disclosed, not guessed:
  //     70% of sourced variants resolve to a named pack and 92% to a classified
  //     kind, while 33 of 533 source values (public zones, non-locations, crafting
  //     ingredients) carry no wiki signal and render under "Source unknown".
  //     Nothing here guesses a pack from a quest name — "Gianthold Tor" belongs to
  //     "Ruins of Gianthold" and no string operation gets there.
  const NO_SOURCE = null;

  /** Every equipped item, with its recorded source and how many copies the build
   *  wears. Copies matter: a build wearing two of the same ring needs two, and a
   *  farming list that says "1" has told the player to stop too early. */
  function equippedEntries(snapshot) {
    const out = new Map();
    for (const c of (snapshot && snapshot.chosen) || []) {
      const v = c.variant || {};
      const id = v.variant_id;
      if (!id) continue;
      // #773 — an item the player described is one they already hold: they typed
      // it in BECAUSE they have it. Listing it here would put the thing they
      // crafted on a checklist of things to go and get, under "no source
      // recorded" — which is true of the catalog and false of them. This is the
      // same judgement the owned-pool disclosure makes when it declines to
      // report a described item as "pinned, not owned".
      if (v.player_authored === true) continue;
      const roll = (snapshot.jokerPlaced || []).find(j => j.host === id && j.origin === "drop");
      const outcomes = (snapshot.rollPlaced || []).filter(r => r.item === id && (r.origin === "drop" || r.affixes && r.name));
      const details = outcomes.map(r => _Proj.craftLabel(r, "roll"));
      if (roll) details.unshift(`required drop roll: ${roll.set}`);
      const displayId = roll ? (v.source_item || id) + (id.endsWith("::twin") ? " (second copy)" : "") : id;
      const prev = out.get(id);
      if (prev) { prev.copies += 1; prev.slots.push(c.slot); continue; }
      out.set(id, {
        item: [displayId, ...details].join(" — "),
        slots: [c.slot],
        copies: 1,
        ml: v.minimum_level ?? v.ml ?? null,
        ...(v.no_drop_source && v.historical_source ? { historicalSource: _Proj.itemSource(v).text } : {}),
        source: v.acquisition_source || v.location_quest || NO_SOURCE,
        // #495 — the curated, wiki-sourced join. `pack` is null when the mapping
        // could not source one; `kind` says WHY, so the view can group a vendor
        // apart from a quest instead of filing both under one heading.
        pack: v.location_pack || NO_SOURCE,
        kind: v.location_kind || "unknown",
        // #285 — the wiki-recorded predecessor for an item that is CRAFTED rather
        // than dropped. One step only: a Legendary points at its Epic, which has its
        // own entry. The chain is followed by reading each item, never collapsed here.
        lineage: v.location_lineage || NO_SOURCE,
        wikiUrl: v.wiki_url || null,
        // The wiki pages for the source and its adventure pack, stamped by the build
        // (src/wiki_links.py) only for titles confirmed to exist. Absent means "no
        // page to link", and the name renders as plain text.
        sourceUrl: v.location_url || null,
        packUrl: v.location_pack_url || null,
        // #262 — an item the wiki records no live source for. It is still a
        // solver candidate, and a farming list that silently lists it as
        // something to go and get would be the worst possible place to omit that.
        noDropSource: !!v.no_drop_source,
      });
    }
    return [...out.values()];
  }

  /** The augments and craft steps the build prescribes, per host item. Read
   *  through `Proj.project` — the ONE content model every export renders from —
   *  so a craft is described here in the same words the Share tab prints. */
  function prescriptions(rec) {
    const augments = [], crafts = [];
    if (!_Proj || typeof _Proj.project !== "function") return { augments, crafts };
    const view = _Proj.project({ name: rec.name, inputs: rec.inputs || {}, snapshot: rec.snapshot || {} });
    for (const row of (view.loadout) || []) {
      for (const a of row.augments || []) {
        augments.push({ host: row.item, name: a.name || a.item || a.variant_id || "?", color: a.color || null });
      }
      for (const c of row.crafting || []) {
        if (c.origin === "drop") continue; // already specified on the item to acquire
        crafts.push({ host: row.item, label: c.label || String(c.family || ""), family: c.family || null });
      }
    }
    return { augments, crafts };
  }

  /** How the wiki says an augment is obtained, as one of three distinct facts.
   *
   *    named     — the wiki's own `locations` lines, each place linked;
   *    common    — acquirable (#359): vendor, Mysterious Remnant or random chest
   *                loot, per the wiki's rarity ruling, with nothing to farm;
   *    no-page   — a named augment the wiki has no page for (82 Epic Solar/Lunar
   *                gems). Saying "common" or "unknown source" for these would each
   *                be a different wrong claim.
   *    unknown   — no record reached this list at all (a saved build from before
   *                the build stamped the fields, or a lookup the caller omitted).
   */
  function huntStatus(rec) {
    if (!rec) return "unknown";
    if (rec.acquirable) return "common";
    if (rec.augment_locations && rec.augment_locations.length) return "named";
    return "no-page";
  }

  /** The augment hunting list: every distinct augment the build slots, with where
   *  the wiki says to get it, plus the places that yield more than one of them.
   *
   *  `augmentsById` maps a variant_id to its dataset record; the snapshot does not
   *  carry the location fields, so the caller supplies the lookup. Without it every
   *  augment is `unknown`, which the panel says rather than implying no source. */
  function huntingList(augments, augmentsById) {
    const lookup = (id) => {
      if (!augmentsById) return null;
      if (typeof augmentsById.get === "function") return augmentsById.get(id) || null;
      return augmentsById[id] || null;
    };
    const byName = new Map();
    for (const a of augments || []) {
      const prev = byName.get(a.name);
      if (prev) { prev.copies += 1; if (!prev.hosts.includes(a.host)) prev.hosts.push(a.host); continue; }
      const rec = lookup(a.name);
      byName.set(a.name, {
        name: a.name,
        color: a.color || null,
        hosts: [a.host],
        copies: 1,
        status: huntStatus(rec),
        url: (rec && rec.augment_page_url) || null,
        locations: ((rec && rec.augment_locations) || []).map((l) => ({
          place: l.place, url: l.place_url || null, how: l.how || "", detail: l.detail || "",
        })),
      });
    }
    const ORDER = { named: 0, "no-page": 1, unknown: 2, common: 3 };
    const items = [...byName.values()].sort((x, y) =>
      ORDER[x.status] - ORDER[y.status] || x.name.localeCompare(y.name));
    // A place that drops several of YOUR augments is one run instead of several —
    // the same ordering promise the gear sources make. Only named augments have
    // places; a place counts each augment once however many lines name it.
    const places = new Map();
    for (const it of items) {
      for (const l of it.locations) {
        if (!places.has(l.place)) places.set(l.place, { place: l.place, url: l.url, augments: [] });
        const p = places.get(l.place);
        if (!p.augments.includes(it.name)) p.augments.push(it.name);
      }
    }
    const runs = [...places.values()]
      .filter((p) => p.augments.length > 1)
      .sort((x, y) => y.augments.length - x.augments.length || x.place.localeCompare(y.place));
    return { items, runs };
  }

  /** The plan.
   *
   *  `sources` are ordered by how many of YOUR items each one yields, biggest
   *  first — that ordering is the whole point of grouping. "These three items
   *  all drop in Gianthold Tor" turns thirteen lookups into one run, and it is
   *  the only thing this list can tell a player that the Loadout tab cannot. */
  function farmingPlan(rec, opts) {
    const o = opts || {};
    const snapshot = (rec && rec.snapshot) || {};
    const entries = equippedEntries(snapshot);
    const bySource = new Map();
    const unsourced = [];
    const retired = [];
    for (const e of entries) {
      if (e.historicalSource) { retired.push(e); continue; }
      // #285 — an item with a recorded predecessor is NOT unsourced. It was landing in
      // the no-source group, which told a player nothing about an item whose
      // acquisition the wiki documents perfectly well. It groups by its lineage
      // instead, so "crafted from X" is what they read.
      if (!e.source && e.lineage) {
        const label = e.lineage.kind === "legendary-crafted"
          ? `Legendary-crafted from ${e.lineage.from}`
          : `Epic-crafted from ${e.lineage.from}`;
        if (!bySource.has(label)) bySource.set(label, []);
        bySource.get(label).push(e);
        continue;
      }
      if (!e.source) { unsourced.push(e); continue; }
      if (!bySource.has(e.source)) bySource.set(e.source, []);
      bySource.get(e.source).push(e);
    }
    const sources = [...bySource.entries()]
      .map(([name, items]) => ({
        name,
        // Explicitly null rather than absent: the farming view renders the gap
        // as a stated fact, and an absent key would let it render as nothing.
        // #495 supplies it where the wiki stated one; it stays null otherwise, and
        // `kind` distinguishes "we could not source a pack" from "this is not the
        // sort of thing that has one" (a vendor, a crafting station, an event).
        adventurePack: (items[0] && items[0].pack) || NO_SOURCE,
        // Every item in a source group shares its `location_quest`, so the first
        // item's links are the group's. Null when the wiki page was not confirmed.
        url: (items[0] && items[0].sourceUrl) || null,
        packUrl: (items[0] && items[0].packUrl) || null,
        kind: (items[0] && items[0].kind) || "unknown",
        items: items.slice().sort((a, b) => a.item.localeCompare(b.item)),
        itemCount: items.reduce((n, i) => n + i.copies, 0),
      }))
      .sort((a, b) => b.itemCount - a.itemCount || a.name.localeCompare(b.name));
    unsourced.sort((a, b) => a.item.localeCompare(b.item));

    // #495 — the pack-first grouping this list was shaped for. A player's first
    // question about a farming target is "do I even own this?", and that is answered
    // by the adventure pack, not by the quest name. Sources that are not pack content
    // become SIBLING top-level groups rather than being forced under a pack heading
    // they do not have — a vendor, a crafting station, a seasonal event and the DDO
    // Store are each a different answer to "how do I get this", and flattening them
    // into one "other" bucket would lose the distinction the mapping just made.
    //
    // `sources` above is kept unchanged beside this. It is what the ordering promise
    // is about ("these three items all drop in Gianthold Tor"), several renderers
    // already read it, and a grouping is an additional lens on the same list rather
    // than a replacement for it.
    const KIND_GROUP = {
      vendor: "Vendors", event: "Seasonal Events", crafting: "Crafting",
      store: "DDO Store", unknown: "Source unknown",
    };
    const byGroup = new Map();
    for (const src of sources) {
      // A pack-quest with no sourced pack is NOT filed under a pack we invented; it
      // falls to Source unknown with everything else the mapping could not place.
      const label = (src.kind === "pack-quest" && src.adventurePack)
        ? src.adventurePack
        : (KIND_GROUP[src.kind] || KIND_GROUP.unknown);
      const isPack = label === src.adventurePack;
      if (!byGroup.has(label)) byGroup.set(label, { name: label, isPack, sources: [], itemCount: 0 });
      const g = byGroup.get(label);
      g.sources.push(src);
      g.itemCount += src.itemCount;
    }
    // Packs first, then the sibling groups, each by how much of YOUR build it yields.
    const groups = [...byGroup.values()].sort((a, b) =>
      (b.isPack ? 1 : 0) - (a.isPack ? 1 : 0)
      || b.itemCount - a.itemCount
      || a.name.localeCompare(b.name));

    const { augments, crafts: rawCrafts } = prescriptions(rec || {});
    // Each crafting step links to its system's wiki page where one was confirmed
    // (metadata.wiki_crafting_urls); a family with no page stays plain text.
    const craftUrls = o.craftUrls || {};
    const crafts = rawCrafts.map((c) => Object.assign({}, c, { url: craftUrls[c.family] || null }));
    const hunt = huntingList(augments, o.augmentsById);
    return {
      sources,
      groups,
      unsourced,
      retired,
      augments,
      crafts,
      hunt,
      counts: {
        items: entries.reduce((n, e) => n + e.copies, 0),
        distinctItems: entries.length,
        sources: sources.length,
        groups: groups.length,
        unsourced: unsourced.length,
        augments: augments.length,
        distinctAugments: hunt.items.length,
        crafts: crafts.length,
      },
    };
  }

  // ---- progress ------------------------------------------------------------
  //
  // Ticked-off items, per character. Keyed by character name because the list is
  // about one character's gearing; a second character farming the same item has
  // not got it just because the first did.

  function resolveStorage(storage) {
    if (storage) return storage;
    if (typeof localStorage !== "undefined") return localStorage;
    if (typeof globalThis !== "undefined" && globalThis.localStorage) return globalThis.localStorage;
    return null;
  }

  function readProgress(storage, strict = false) {
    // Import merges must preserve bytes they cannot read, rather than treating
    // a read failure as an empty progress map and replacing the store.
    const failed = () => strict ? null : {};
    try {
      const st = resolveStorage(storage);
      if (!st) return failed();
      const raw = st.getItem(PROGRESS_KEY);
      if (raw === null) return {};
      const parsed = JSON.parse(raw);
      return (parsed && typeof parsed === "object" && !Array.isArray(parsed)) ? parsed : failed();
    } catch (e) { return failed(); }
  }

  /** plan 2026-08-25-001 U8 — install a whole progress map, for a backup restore.
   *  Sanitized here rather than trusted from the file, for the same reason
   *  `clearProgress` lives here: this module owns the shape. */
  function writeProgress(all, storage) {
    const st = resolveStorage(storage);
    if (!st) return { ok: false };
    const clean = {};
    const src = (all && typeof all === "object") ? all : {};
    for (const key of Object.keys(src)) {
      const one = src[key];
      if (!one || typeof one !== "object") continue;
      const acquired = {};
      for (const item of Object.keys(one)) if (one[item]) acquired[item] = true;
      clean[key] = acquired;
    }
    try { st.setItem(PROGRESS_KEY, JSON.stringify(clean)); return { ok: true }; }
    catch (e) { return { ok: false }; }
  }

  /** Merge an imported progress map into the store WITHOUT dropping local keys.
   *
   *  `writeProgress` replaces, which is right for a first restore and wrong for a
   *  restore onto a browser that has been used since the export — it deletes every
   *  tick recorded in between. Keys are character names, so an incoming key wins
   *  for that build (it is the same build) while every other local key survives,
   *  matching the by-name merge the character store already performs. */
  function mergeProgress(incoming, storage) {
    const existing = readProgress(storage, true);
    if (!existing) return { ok: false, error: "read" };
    const st = resolveStorage(storage);
    const merged = Object.assign({}, existing);
    const src = (incoming && typeof incoming === "object") ? incoming : {};
    for (const key of Object.keys(src)) {
      const one = src[key];
      if (!one || typeof one !== "object") continue;
      const acquired = {};
      for (const item of Object.keys(one)) if (one[item]) acquired[item] = true;
      merged[key] = acquired;
    }
    try { st.setItem(PROGRESS_KEY, JSON.stringify(merged)); return { ok: true }; }
    catch (e) { return { ok: false }; }
  }

  /** plan 2026-08-25-001 U6 — drop one character's progress entirely.
   *
   *  Lives HERE rather than in the delete coordinator so the storage key and its
   *  shape stay owned by one module: a caller that reached in and rewrote the
   *  blob would be a second writer of a format only this file documents.
   *
   *  Returns the same `{ ok }` shape `toggleAcquired` does, because the caller has
   *  to be able to tell a cleared build from a failed write — a cascade that
   *  reports success on a failed clear leaves exactly the orphan it exists to
   *  remove.
   *
   *  Keyed by NAME, like every other read here. #518 settled that the name IS the
   *  identity rather than introducing a build id, so this keying is the design
   *  and not a hazard waiting on a fix: a rename moves the build and its progress
   *  together through `renameProgress` above, so there is no longer a state where
   *  a renamed build leaves its ticks behind for this function to miss. */
  function clearProgress(character, storage) {
    const key = String(character || "");
    const st = resolveStorage(storage);
    if (!st) return { ok: false };
    const all = readProgress(storage);
    if (!Object.prototype.hasOwnProperty.call(all, key)) return { ok: true, missing: true };
    delete all[key];
    try {
      st.setItem(PROGRESS_KEY, JSON.stringify(all));
      return { ok: true };
    } catch (e) {
      return { ok: false };
    }
  }

  /** plan 2026-08-25-002 U1 (#518) — move one character's progress to a new name.
   *
   *  Lives HERE for the same reason `clearProgress` above does: this module owns
   *  the storage key and its shape, so the rename coordinator in `persist.js`
   *  never writes the blob itself.
   *
   *  An ABSENT source entry is a success with nothing to do. A build with no
   *  ticks is renamed like any other, and reporting failure for the commonest
   *  case would abort the whole rename over a character who had simply never
   *  ticked anything. `missing` distinguishes it for a caller that cares.
   *
   *  An OCCUPIED destination is replaced, not merged — and that is not this
   *  function's judgement call to make. `renameBuild` refuses a collision before
   *  it ever calls here, so the only way to reach a replace is a caller that
   *  skipped the refusal. Merging would silently invent a build's ticks out of
   *  two builds' work; replacing at least matches what the caller asked for.
   *
   *  Returns the `{ ok }` shape its siblings do, because a rename that reports
   *  success on a failed write leaves the coordinator committing a build move
   *  whose progress never followed. */
  function renameProgress(from, to, storage) {
    const oldKey = String(from || "");
    const newKey = String(to || "");
    const st = resolveStorage(storage);
    if (!st) return { ok: false };
    if (oldKey === newKey) return { ok: true };
    const all = readProgress(storage);
    if (!Object.prototype.hasOwnProperty.call(all, oldKey)) return { ok: true, missing: true };
    all[newKey] = all[oldKey];
    delete all[oldKey];
    try {
      st.setItem(PROGRESS_KEY, JSON.stringify(all));
      return { ok: true };
    } catch (e) {
      return { ok: false };
    }
  }

  /** The acquired set for one character, as a plain object of `item -> true`. */
  function loadProgress(character, storage) {
    const all = readProgress(storage);
    const one = all[String(character || "")];
    return (one && typeof one === "object") ? one : {};
  }

  /** Toggle one item. Returns the character's new acquired map, and whether the
   *  write landed — a failed write must not leave a ticked box on screen
   *  claiming a state that was never stored. */
  function toggleAcquired(character, item, storage) {
    const key = String(character || "");
    const all = readProgress(storage);
    const one = Object.assign({}, all[key] || {});
    if (one[item]) delete one[item]; else one[item] = true;
    all[key] = one;
    const st = resolveStorage(storage);
    if (!st) return { ok: false, acquired: one };
    try {
      st.setItem(PROGRESS_KEY, JSON.stringify(all));
      return { ok: true, acquired: one };
    } catch (e) {
      return { ok: false, acquired: loadProgress(key, storage) };
    }
  }

  // ---- text export ---------------------------------------------------------

  /** What to say for an augment with no `locations` lines, per status. ONE wording
   *  shared by the panel and the Markdown, so the two cannot drift apart. `named`
   *  has nothing to add: its locations are the statement. */
  const HUNT_STATUS_WORDING = {
    common: "Common augment — bought from augment vendors or for Mysterious Remnants, and found in random chests; no specific place to farm.",
    "no-page": "The DDO wiki has no page for this augment, so no source is recorded.",
    unknown: "This augment is not in the loaded dataset, so no source can be shown for it.",
  };

  /** The list as plain Markdown, for a forum post or a second monitor. Carries
   *  the same disclosures the on-screen list does: a farming list that drops the
   *  "no known source" flag or the unknown-pack caveat on its way out would let
   *  a player go hunting for something the wiki records no source for. */
  function farmingMarkdown(plan, opts) {
    const o = opts || {};
    const lines = [];
    // A name with a confirmed wiki page becomes a Markdown link; one without stays
    // plain text. `]` and `)` are escaped so a name containing them cannot break
    // the link it sits in.
    const mdEsc = (t) => String(t).replace(/([\[\]])/g, "\\$1");
    // Only an http(s) URL becomes a link, matching the panel's `safeUrl`: a crafted
    // or synthesized record could carry something else, and a Markdown link to it
    // would be pasted into a forum as though it were a page.
    const link = (text, url) => (/^https?:\/\//i.test(String(url || ""))
      ? `[${mdEsc(text)}](${String(url).replace(/\)/g, "%29")})` : String(text));
    lines.push(`# Farming list${o.character ? ` — ${o.character}` : ""}`);
    lines.push("");
    lines.push(`${plan.counts.items} items across ${plan.counts.sources} source${plan.counts.sources === 1 ? "" : "s"}.`);
    lines.push("");
    // #495 — the caveat now names the REMAINDER rather than the whole. Sources the
    // curated mapping could not place render under "Source unknown"; saying so is
    // the disclosure, and claiming full pack coverage would be the failure.
    lines.push("> Sources are grouped by adventure pack where the DDO wiki states one. Anything it does not is listed under Source unknown rather than guessed at.");
    lines.push("");
    for (const s of plan.sources) {
      lines.push(`## ${link(s.name, s.url)}`);
      if (s.adventurePack) lines.push(`Adventure pack: ${link(s.adventurePack, s.packUrl)}`);
      for (const i of s.items) {
        lines.push(`- ${link(i.item, i.wikiUrl)}${i.copies > 1 ? ` ×${i.copies}` : ""} — ${i.slots.join(", ")}${i.ml != null ? ` (ML ${i.ml})` : ""}`
          // The ONE shared wording (projection.js), never a per-surface respelling.
          // It matters more on THIS surface than anywhere else in the app: this is
          // the list that sends a player out to hunt for the thing.
          + (i.noDropSource ? ` — **${(_Proj && _Proj.NO_DROP_SOURCE_WORDING) || ""}**` : ""));
      }
      lines.push("");
    }
    if (plan.retired?.length) {
      lines.push("## No longer drops", "");
      for (const i of plan.retired) {
        lines.push(`- ${link(i.item, i.wikiUrl)} — ${mdEsc(i.historicalSource)}`);
      }
      lines.push("");
    }
    if (plan.unsourced.length) {
      lines.push("## Source not recorded");
      lines.push("");
      lines.push("The dataset has no location for these. That is a gap in the data, not a claim that they cannot be found.");
      for (const i of plan.unsourced) {
        lines.push(`- ${link(i.item, i.wikiUrl)}${i.copies > 1 ? ` ×${i.copies}` : ""} — ${i.slots.join(", ")}`);
      }
      lines.push("");
    }
    const hunt = plan.hunt || { items: [], runs: [] };
    if (hunt.items.length) {
      lines.push("## Augment hunting list");
      lines.push("");
      lines.push("Where the DDO wiki says each augment comes from.");
      if (hunt.runs.length) {
        lines.push("");
        lines.push("Places that drop more than one of your augments:");
        for (const r of hunt.runs) lines.push(`- ${link(r.place, r.url)} — ${r.augments.length}: ${r.augments.join(", ")}`);
      }
      lines.push("");
      for (const a of hunt.items) {
        lines.push(`- ${link(a.name, a.url)}${a.copies > 1 ? ` ×${a.copies}` : ""} → ${a.hosts.join(", ")}`);
        for (const l of a.locations) {
          lines.push(`  - ${link(l.place, l.url)} (${l.how})${l.detail ? ` — ${l.detail}` : ""}`);
        }
        const said = HUNT_STATUS_WORDING[a.status];
        if (said) lines.push(`  - ${said}`);
      }
      lines.push("");
    }
    if (plan.crafts.length) {
      lines.push("## Crafting steps");
      lines.push("");
      for (const c of plan.crafts) lines.push(`- ${c.host}: ${link(c.label, c.url)}`);
      lines.push("");
    }
    return lines.join("\n");
  }

  const api = {
    PROGRESS_KEY, farmingPlan, equippedEntries, prescriptions, huntingList, HUNT_STATUS_WORDING,
    clearProgress, renameProgress,
    writeProgress, mergeProgress,
    loadProgress, toggleAcquired, readProgress, farmingMarkdown,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") window.FarmingList = api;
})();
