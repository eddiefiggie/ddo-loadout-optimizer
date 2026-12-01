// Character persistence store (U2). Saves named characters to localStorage:
// their inputs plus a denormalized snapshot of the solved loadout, so a saved
// build reloads instantly and standalone. Pure logic + a thin storage wrapper,
// dual-exported for Node tests. Namespaced global `CharacterStore` to avoid the
// single-global-scope collision trap (every web/*.js shares one scope).
(function () {
  "use strict";

  const STORE_KEY = "ddo.characters.v1";

  // #346 — the ladder's normalizer, over the cross-runtime bridge the rest of
  // web/*.js uses (model.js loads first in the browser; node resolves the
  // require). Persistence must sanitize at the write boundary too: a hand-edited
  // backup can carry anything, and a bad rung stored back into localStorage
  // would outlive the session that produced it.
  const _rungOf = (typeof normalizeRung !== "undefined")
    ? normalizeRung
    // eslint-disable-next-line global-require
    : require("./model.js").normalizeRung;
  const _rungExcludesNiche = (typeof rungExcludesNicheCrafting !== "undefined")
    ? rungExcludesNicheCrafting
    // eslint-disable-next-line global-require
    : require("./model.js").rungExcludesNicheCrafting;

  // Panel-consumed subset of the solver result (plan KTD1). `status` is required
  // — renderResults short-circuits to the empty state when it isn't "optimal".
  // `program` (the whole MILP, cyclic + non-JSON) and `model`/`highs` are dropped
  // by omission.
  const RESULT_KEEP = [
    "status", "chosen", "effective", "perTarget", "breakdown", "setsActive",
    "computeScale", "capped", "augmentsPlaced", "dinoPlaced", "ncPlaced",
    "rollPlaced", "vikPlaced", "sealPlaced", "jokerPlaced",
    // #687 — the ONE Legendary Green Steel placement key. `tfPlaced` / `gsPlaced`
    // are NOT on this list: a save never writes them again. They are read-only
    // legacy keys that `migrateResult` folds into `lgsPlaced` on load, stamping
    // the item class each old key implied (tf -> weapon, gs -> accessory).
    "lgsPlaced", "slaversPlaced", "essPlaced", "essenceReport", "greenSteelReport", "membershipPlaced", "setAugmentsPlaced",
    // #539 — what the player's set pins did. Kept for the same reason blockReport
    // is: `program` is dropped on save and KTD6 forbids re-solving on load, so a
    // restored build could not otherwise say whether a pin landed, was suppressed,
    // or conflicted. Plain JSON by construction (see classifySetPins).
    "setPinReport",
    // #742/#851 — what the player's augment pins and filter-crossing pins did,
    // kept for the same reason setPinReport is: a restored build must still say
    // which pin was not placed, or was kept through a filter, and why.
    "augPinReport", "pinnedThrough",
    // U4/U5 — the declared-credit disclosure. Two allowlists, not one: the INPUT
    // list below carries the declaration, this one carries what it DID. Without
    // it the credit still solves correctly on load while the honesty line R9
    // requires goes quiet, because `program` is dropped and KTD6 forbids
    // re-solving a restored character. Plain JSON by construction (see
    // buildCreditReport) precisely so it can live here.
    "creditReport",
    // #199/#574 — the wiki-sourced intrinsic ceilings. `ceilingChip` reads
    // `build.intrinsicCaps` to say WHICH cap bound, and its own comment calls that
    // "the whole point of surfacing intrinsic caps at all". Dropped on save, the chip
    // silently degraded to the generic "raw exceeds the cap" wording on a restored or
    // shared build — the specific claim replaced by a vaguer one, with no sign.
    "intrinsicCaps",
    // #888 — the soft caps (Doublestrike/Doubleshot past 200%). The soft-cap notice
    // reads `build.softCaps` to explain a credited total below its parts; dropped on
    // save, a restored build would show the lower number with no reason.
    "softCaps",
    // #345 (U1/R5) — the outbid disclosure. Its own comment in projection.js says it
    // "reads the solver-stamped set, so a shared build discloses the outbid targets
    // without the recipient re-solving" — which is exactly what omitting it here
    // prevented. `outbidTargets` has a recompute fallback, but that needs `model`,
    // and `model` is dropped, so a restored or shared build disclosed nothing.
    "outbidReport",
    // The excluded-sets report. Added WITH the field rather than after somebody notices
    // the notice went quiet — which is the whole point of the guard in persist.test.js.
    "setFilter",
    // #246 — the content-ownership filter's report. Same failure as the two below,
    // shipped again on 2026-08-29: the notice rendered on a fresh solve and went
    // silent on reload, so a restored build presented a content-FILTERED optimum as
    // if it were a full-roster one. That is the disclosure this field exists to make.
    "packFilter", "acquisitionFilters", "acquisitionPinConflicts",
    // #239 U1 — the saturation disclosure, for the same reason as creditReport
    // directly above: it is computed from `program.zByBucket`, `program` is
    // dropped by omission, and a restored character is never re-solved. Without
    // it the notice would render on a fresh solve and vanish on load.
    "saturationReport",
    // #449 U1 — the achieved/ceiling census behind each ranked card's fraction,
    // for the same reason as `saturationReport` directly above: it is computed in
    // one pass over `program.zByBucket`, `program` is dropped by omission, and a
    // restored character is never re-solved. Without it every priority card loses
    // its fraction on load while still showing its headline number.
    // It deliberately OVERLAPS `saturationReport` — same pass, two projections
    // (raw + gated for the notice, cap-clamped + ungated for the display) — and
    // `saturationReport` is kept because saves written before this field exist.
    // Do not dedupe them.
    "ceilingReport",
    // #239 — same reason: computed from `model.worn`, and `model` is dropped.
    "emptySlots",
    // U6/#249 — the compound-absorption quarantine, read off `model.worn` for the
    // same reason as `emptySlots` directly above. A restored character must
    // disclose the exclusion without re-solving, or a saved build quietly stops
    // saying that an affix was withheld from it.
    "absorptionQuarantine",
    // #110 (U7) — the blocklist attribution, computed off the pre-dominance pool
    // at model-build time. Same restore-without-re-solve contract as the rest.
    "blockReport",
    // #88 U8 (KTD5/R13/R30) — what the OVERRIDES did, on the same two-allowlist
    // split declared credits established: `overrides` on the INPUT list below
    // carries the declaration, this one carries what applied and contributed.
    // Without it a restored character solves correctly and goes silent about the
    // player-asserted types it used, because `program` is dropped by omission and
    // KTD6 forbids re-solving on load. It is also what R30 compares against to
    // decide a displayed result is stale.
    "overrideReport",
    // #91 (U5, KTD6/R14) — the Utility tier's receipts (count + per-effect
    // credited carrier) and the stage-locked count. Computed from `program`
    // (dropped by omission) at solve time; without these a restored character
    // with the tier ranked could only render the report-absent state, never
    // its actual effects, because KTD6 forbids re-solving on load.
    "utilityReport", "utilityCount",
    // #348 (U3/U5) — the ordered secured/unsecured split and the priced top miss.
    // Same restore-without-re-solving contract as utilityReport: a character saved
    // before #348 simply lacks the key, and every consumer treats it as optional.
    "utilityOrdered",
  ];

  /** #687 — fold a saved result's two legacy Legendary Green Steel placement
   *  lists into the one the solver now emits. Pre-#687 saves carry `tfPlaced`
   *  (the weapon pool, under the old `thunder_forged` name) and `gsPlaced` (the
   *  accessory pool); each placement gains the `item_class` its key implied and
   *  both fold into `lgsPlaced`, weapon first, in saved order. A result that
   *  already carries `lgsPlaced` is returned untouched — the legacy keys are
   *  never merged INTO a modern list, or a save round-tripped through an older
   *  build would double its placements. Pure: returns a new object, never
   *  mutates the stored record. Idempotent by construction. */
  const _LEGACY_LGS = [["tfPlaced", "weapon"], ["gsPlaced", "accessory"]];
  function migrateResult(result) {
    if (!result || typeof result !== "object") return result;
    const hasLegacy = _LEGACY_LGS.some(([k]) => Array.isArray(result[k]));
    if (!hasLegacy) return result;
    const out = Object.assign({}, result);
    if (!Array.isArray(out.lgsPlaced)) {
      const merged = [];
      for (const [k, cls] of _LEGACY_LGS) {
        for (const p of (Array.isArray(result[k]) ? result[k] : [])) {
          merged.push(Object.assign({}, p, { item_class: p && p.item_class ? p.item_class : cls }));
        }
      }
      out.lgsPlaced = merged;
    }
    for (const [k] of _LEGACY_LGS) delete out[k];
    return out;
  }

  function migrateRecord(rec) {
    if (!rec || typeof rec !== "object") return rec;
    const imports = typeof window !== "undefined" && window.TroveImport ||
      (typeof require === "function" && require("./import.js"));
    const out = { ...rec };
    // Only live selection references migrate. Historical snapshots keep the
    // actual item and placements recorded when that build was solved.
    for (const key of ["inputs", "query"]) {
      const original = rec[key];
      if (!original || !imports) continue;
      const fields = { ...original };
      const canonical = imports.canonicalItemId;
      for (const field of ["ownedNames", "blocklist"]) {
        if (Array.isArray(fields[field]) && fields[field].some(id => canonical(id) !== id)) {
          fields[field] = [...new Set(fields[field].map(canonical))];
        }
      }
      if (fields.slotConstraints) {
        fields.slotConstraints = { ...fields.slotConstraints };
        for (const [slot, pin] of Object.entries(fields.slotConstraints)) {
          if (!pin || pin.type !== "pin") continue;
          const updated = { ...pin };
          if (pin.variant_id) updated.variant_id = canonical(pin.variant_id);
          if (Array.isArray(pin.variant_ids)) updated.variant_ids = pin.variant_ids.map(canonical);
          fields.slotConstraints[slot] = updated;
        }
      }
      if (Array.isArray(fields.overrides)) fields.overrides = fields.overrides.map(o =>
        o && o.variant_id ? { ...o, variant_id: canonical(o.variant_id) } : o);
      out[key] = fields;
    }
    if (rec.result) out.result = migrateResult(rec.result);
    return out;
  }

  function stripResult(result) {
    const out = {};
    if (!result) return out;
    for (const k of RESULT_KEEP) {
      if (result[k] !== undefined) out[k] = result[k];
    }
    return out;
  }

  // The saved-character input allowlist — the single source of truth for which
  // input fields persist. backup.js imports this so an import round-trip can
  // never silently strip a field the save path keeps (the two lists cannot drift).
  const INPUT_KEYS = [
    // #339 — augCeiling is the mlFloor precedent: a plain nullable scalar, no
    // save marker, no healing. Absent on a pre-feature save -> loads unrestricted.
    "characterName", "ml", "mlFloor", "mlFloorManual", "augCeiling", "race", "alignment", "armor", "oath",
    // #428 U4 (KTD1) — the step the player was on when they saved, so a build
    // saved mid-flow reopens mid-flow. It is a saved INPUT rather than a new
    // top-level record field precisely so backup.js — which sources THIS list —
    // inherits it with no second edit; `overrides` set that precedent in #421.
    // Written verbatim and validated on READ (wizard.js savedStep): a record
    // from a future build may name a step this one does not have, and the reader
    // is the only place that knows the current step list.
    "step",
    // #359 — the owned-augment opt-in. Absent on a pre-feature save, which
    // reads as false: a character saved before this shipped reloads solving
    // exactly what it solved before.
    "ownedAugments",
    "style", "weaponTypes", "offHand", "offHandWeapons", "twoWeaponFighting",
    // #346 — the crafting/augment ladder. `excludeCraftingSystems` stays on the
    // allowlist as a READ-ONLY legacy key: saves written before the ladder carry
    // it, and the wizard's load path derives the rung from it (a total mapping —
    // absent/false -> top rung, true -> no-niche-crafting). pickInputs no longer
    // writes it, so it ages out of the corpus on the next save of each character.
    "includeArtifact", "craftingRung", "excludeCraftingSystems", "blocklist", "ownedSetAugments", "pool", "ownedNames", "priorities", "slotConstraints",
    // #539 — the set pins. A plain string array, like `blocklist`: a saved
    // build that was solved under a pin must come back holding it, or a reload
    // silently drops a constraint the player set.
    "pinnedSets",
    // #742 — the augment pins. A plain string array like `pinnedSets` and
    // `blocklist`, and ABSENT means none: a character saved before augment pinning
    // shipped reloads solving exactly what it solved before, the same contract
    // `ownedPacks` and `augCeiling` set.
    "pinnedAugments",
    // #773 — the player's own items. An array of ENTRY objects (name, slot, type,
    // ml, augment colours, affixes), never the minted catalog-shaped records: the
    // entry is what the player typed and the record is derived from it on every
    // load, so a build saved today re-mints against tomorrow's normalizer instead
    // of carrying a frozen copy of an old one. Absent on a pre-feature save, which
    // reads as none — the same contract `pinnedAugments` and `augCeiling` set.
    "customItems",
    // Sets whose gear is kept out of the search. A plain string array like `blocklist`
    // and `pinnedSets`: a build solved with an exclusion must come back holding it, or
    // a reload silently widens the pool the player narrowed.
    "excludedSets",
    // #246 — the content the player owns, as a plain string array of adventure-pack
    // names. Character-independent and stable, so it belongs with the saved profile
    // rather than being re-entered per solve. ABSENT means "not answered", which
    // reads as no filter — a build saved before this shipped reloads solving exactly
    // what it solved before, the same contract `ownedAugments` and `augCeiling` set.
    "ownedPacks", "excludeRaidGear", "excludeEventGear",
    "targetCaps", "targetFloors",
    // U2/U5 — declared stat credits, keyed `stat||bonusType`. Plain JSON, so it
    // needs no special serialization the way the two Sets above do.
    "declaredCredits",
    // The other half of the same picker: bonus types the player told the solver
    // not to use for a stat, keyed the same `stat||bonusType`. On the allowlist
    // for the same reason its sibling is — a saved build that lost its skips would
    // silently solve over gear the player excluded, and read as if it had not.
    "excludedTypes",
    // #91 (U4/KTD8) — the Utility-tier save marker. Every save this code writes
    // is by definition post-feature, so pickInputs stamps it `true` uncondition-
    // ally; a save that LACKS it is pre-feature and the wizard's load path heals
    // it by appending the tier. It must live on THIS allowlist: a marker outside
    // it would be silently stripped on save, every record would read pre-feature,
    // and a player's removal of the tier would resurrect on every load. backup.js
    // imports this list, so the export/import round-trip carries it for free.
    "utility_tier_aware",
    // #348 (U7, R11/R12, KTD3/KTD4) — the container's contents+order, and the
    // SECOND-generation marker. Three generations must be distinguishable
    // (pre-tier / tier-but-pre-container / post-container) and #91's marker only
    // separates the first, so this is a new key rather than a reused one.
    //
    // `utilityContainer` is nullable ON PURPOSE: `null` means "follow the current
    // default roster and order", an array means the player curated it. Both must
    // survive the round-trip distinguishably — collapsing null to [] would freeze
    // every untouched container at today's roster, and collapsing [] to null would
    // silently refill a container the player deliberately emptied.
    "utilityContainer", "utility_container_aware",
    // #745 — priority groups as linked rows: the stat names linked to the row
    // above them. Additive and optional — absent on every save before this
    // shipped, read as "no groups". A group that vanished on reload would be
    // the side-car's promise broken, so it is on the allowlist like its sibling.
    "priorityLinks",
    // #88 U5 (R20/R22/KTD5) — the player's bonus-type overrides. Each entry
    // records the type its target affix carried when it was written, which is
    // what makes drift detectable rather than silently absorbed. Absent on a
    // pre-feature save and on any save by a player who declared none, which the
    // wizard's load path reads as an empty list — the augCeiling precedent.
    // backup.js sources this list, so the export/import round-trip inherits the
    // key with no second edit.
    "overrides",
  ];

  function _overrideLimit() {
    var O = (typeof window !== "undefined" && window.Overrides) ? window.Overrides : null;
    if (!O && typeof require !== "undefined") { try { O = require("./overrides.js"); } catch (e) { /* absent */ } }
    return (O && O.OVERRIDE_LIMIT) || 200;
  }

  function pickInputs(state, name) {
    const s = state || {};
    const src = Object.assign({}, s, { characterName: String(name) });
    const inputs = {};
    for (const k of INPUT_KEYS) {
      if (k === "ownedNames") {
        // ownedNames is a Set at runtime; JSON can't hold a Set, so store an
        // array and let the loader rebuild the Set.
        inputs.ownedNames = s.ownedNames instanceof Set ? Array.from(s.ownedNames)
          : (Array.isArray(s.ownedNames) ? s.ownedNames : null);
      } else if (k === "ownedSetAugments") {
        // U6 — same Set-as-array precedent as ownedNames: stored as an array, the
        // loader rebuilds the Set. Absent/other -> [] (default: none owned).
        inputs.ownedSetAugments = s.ownedSetAugments instanceof Set ? Array.from(s.ownedSetAugments)
          : (Array.isArray(s.ownedSetAugments) ? s.ownedSetAugments : []);
      } else if (k === "utility_container_aware") {
        // #348 (U7, KTD4) — same contract as its #91 predecessor: always `true`,
        // never read from state. The marker means "this record was written by
        // container-aware code", which is a property of the CODE doing the saving,
        // not of the character.
        inputs.utility_container_aware = true;
      } else if (k === "utilityContainer") {
        // Preserve the null/array distinction exactly; anything else is treated as
        // untouched rather than guessed at.
        inputs.utilityContainer = Array.isArray(s.utilityContainer) ? s.utilityContainer.slice() : null;
      } else if (k === "priorityLinks") {
        // #745 — a copied, string-only array; anything else reads as no groups.
        inputs.priorityLinks = Array.isArray(s.priorityLinks)
          ? s.priorityLinks.filter((x) => typeof x === "string" && x) : [];
      } else if (k === "utility_tier_aware") {
        // #91 (U4/KTD8) — always `true`, never read from state: the marker means
        // "this record was written by tier-aware code", which is a property of
        // the CODE doing the saving, not of the character. Reading it from state
        // (where nothing sets it) would store `undefined`, JSON would drop the
        // key, and every save would masquerade as pre-feature — re-appending a
        // tier the player deliberately removed, on every single load.
        inputs.utility_tier_aware = true;
      } else if (k === "overrides") {
        // #88 U5 — sanitized at the save boundary, like blocklist's elements are
        // at the load boundary: a hand-edited backup can carry a non-array, and
        // storing it verbatim would put a value no reader can use into the store.
        // Entries are COPIED rather than referenced, so a later edit to live state
        // cannot reach back into a record already written.
        // review #9 — the same ceiling the load boundary applies, read from the
        // module that declares it. Capping only on load would be undone by the
        // next save: the over-long list would round-trip back into the store.
        inputs.overrides = Array.isArray(s.overrides)
          ? s.overrides.filter((o) => o && typeof o === "object")
              .slice(0, _overrideLimit()).map((o) => Object.assign({}, o))
          : [];
      } else if (k === "twoWeaponFighting") {
        // plan 003 U1 — always a boolean. A pre-U1 state has no field, and storing
        // `undefined` would drop the key from the JSON entirely, leaving the loader
        // unable to tell "saved as undeclared" from "saved before the feature".
        inputs.twoWeaponFighting = !!s.twoWeaponFighting;
      } else if (k === "craftingRung") {
        // #346 (U3) — always written, always one of the four rungs, because the
        // loader must be able to tell "saved at the top rung" from "saved before
        // the ladder existed". Storing `undefined` would drop the key and make a
        // post-ladder save indistinguishable from a legacy one, sending it down
        // the boolean-derivation path forever.
        inputs.craftingRung = _rungOf(s.craftingRung);
      } else if (k === "excludeCraftingSystems") {
        // #346 (U3) — the legacy key is DERIVED from the rung, not read from
        // state. Writing it back is a downgrade bridge: this app deploys
        // continuously to Pages with best-effort cache-busting, so a player can
        // hand-export a backup from the new build and re-import it into an older
        // one still sitting in their browser cache. That build reads no
        // `craftingRung`, and without this key it would silently restore a
        // restricted character as fully unrestricted.
        //
        // Deriving rather than storing is what makes this safe: the value is a
        // function of the rung, so the two can never contradict each other, and
        // every reader already prefers a stored rung over the boolean. It
        // degrades to the closest legal older state — any restrictive rung
        // becomes the old "don't build around niche crafting" — instead of to
        // nothing. Drop it once older builds can no longer be in circulation.
        inputs.excludeCraftingSystems = _rungExcludesNiche(_rungOf(s.craftingRung));
      } else {
        inputs[k] = src[k];
      }
    }
    return inputs;
  }

  // Build a saved-character record from the live wizard state + its last solve.
  // `chosen[]` already holds full item objects (keyed on source_item/variant_id),
  // so the snapshot renders standalone without the live catalog.
  function serializeCharacter(name, state, lastRun, buildId) {
    const run = lastRun || {};
    return {
      name: String(name),
      savedAt: new Date().toISOString(),
      inputs: pickInputs(state, name),
      query: run.query || null,
      snapshot: stripResult(run.result),
      stampedBuildId: buildId || null,
    };
  }

  // ---- storage wrapper ---------------------------------------------------
  function resolveStorage(storage) {
    if (storage) return storage;
    if (typeof localStorage !== "undefined") return localStorage;
    if (typeof globalThis !== "undefined" && globalThis.localStorage) return globalThis.localStorage;
    return null;
  }

  function readAll(storage, strict = false) {
    // Display readers can tolerate a broken store; an import must not overwrite
    // bytes it could not read. Only a missing key is an empty store in that path.
    const empty = () => Object.create(null);
    const failed = () => strict ? null : empty();
    try {
      const st = resolveStorage(storage);
      if (!st) return failed();
      const raw = st.getItem(STORE_KEY);
      if (raw === null) return empty();
      const parsed = JSON.parse(raw);
      return (parsed && typeof parsed === "object" && (!strict || !Array.isArray(parsed)))
        ? Object.assign(empty(), parsed) : failed();
    } catch (e) {
      return failed();
    }
  }

  function writeAll(obj, storage) {
    const st = resolveStorage(storage);
    if (!st) return { ok: false, error: "no-storage" };
    try {
      st.setItem(STORE_KEY, JSON.stringify(obj));
      return { ok: true };
    } catch (e) {
      const quota = e && (e.name === "QuotaExceededError" || e.code === 22);
      return { ok: false, error: quota ? "quota" : "write" };
    }
  }

  function saveCharacter(record, storage) {
    const all = readAll(storage);
    all[record.name] = record;
    return writeAll(all, storage);
  }

  // Lightweight list for the picker: name + stamp + savedAt, not the full snapshot.
  function listCharacters(storage) {
    const all = readAll(storage);
    return Object.keys(all).map((name) => ({
      name,
      stampedBuildId: all[name] ? all[name].stampedBuildId : null,
      savedAt: all[name] ? all[name].savedAt : null,
    }));
  }

  function loadCharacter(name, storage) {
    const all = readAll(storage);
    // #687 — migrated on READ, never rewritten in place: the stored record stays
    // as the older build wrote it until the next save, so a downgrade still finds
    // the keys it knows.
    return Object.prototype.hasOwnProperty.call(all, name) ? migrateRecord(all[name]) : null;
  }

  // Full name -> record map, for backup export/import.
  function allCharacters(storage) {
    const all = readAll(storage);
    const out = {};
    for (const k of Object.keys(all)) out[k] = migrateRecord(all[k]);
    return out;
  }

  function saveMany(records, storage) {
    const all = readAll(storage, true);
    if (!all) return { ok: false, error: "read" };
    for (const name of Object.keys(records || {})) all[name] = records[name];
    return writeAll(all, storage);
  }

  function deleteCharacter(name, storage) {
    const all = readAll(storage);
    delete all[name];
    return writeAll(all, storage);
  }

  /** plan 2026-08-25-001 U6 — the Farming List, resolved at CALL time.
   *  `farming.js` loads AFTER this file in the browser, so a load-time binding
   *  would be null there and correct only in Node. Same shape as `_overrideLimit`
   *  above, and the reason this coordinator can live in the module that owns
   *  builds rather than being pushed up to the UI, where a second delete path
   *  could bypass it. */
  function _farming() {
    var F = (typeof window !== "undefined" && window.FarmingList) ? window.FarmingList : null;
    if (!F && typeof require !== "undefined") { try { F = require("./farming.js"); } catch (e) { /* absent */ } }
    return F;
  }

  /** What deleting this build takes with it, WITHOUT deleting anything.
   *
   *  Read before the delete so a confirmation can name the loss while it is still
   *  a question. Reading after would report zero, which is a confirmation that
   *  cannot be wrong and cannot be useful.
   *
   *  VERSIONS ARE NOT COUNTED, and this is a correction to the plan rather than an
   *  omission. Version snapshots are ONE GLOBAL LIST: `versions.js` holds no
   *  character reference, `listVersions(storage)` takes no scope, and
   *  `stampedBuildId` is the DATASET build id used for staleness, not an owner. A
   *  version's only tie to a character is the display name of a `named` snapshot,
   *  as prose — and `auto` snapshots, the ones that accumulate, carry nothing at
   *  all. Deleting versions by matching that prose would be inferring a
   *  relationship the data does not record. They are untouched, so nothing is
   *  orphaned by this delete: they were never owned. */
  function deletionImpact(name, storage) {
    const key = String(name == null ? "" : name);
    const F = _farming();
    const progress = F ? F.loadProgress(key, storage) : {};
    return { name: key, farming: Object.keys(progress || {}).length };
  }

  /** Delete a build and everything that belongs to it.
   *
   *  ONE authority. `deleteCharacter` stays the primitive; every call site uses
   *  this, so a second path cannot quietly skip the cleanup and leave farming
   *  progress keyed to a build that no longer exists.
   *
   *  A PARTIAL cascade is worse than none: the player would be left with exactly
   *  the orphan this exists to remove and no build to reach it from. So the build
   *  is removed LAST, and a failure to clear its dependents aborts before the
   *  build goes. */
  function deleteBuildAndDependents(name, storage) {
    const key = String(name == null ? "" : name);
    const impact = deletionImpact(key, storage);
    const F = _farming();
    if (F && impact.farming) {
      const cleared = F.clearProgress(key, storage);
      if (cleared && cleared.ok === false) {
        return { ok: false, full: !!cleared.full, impact, stage: "farming" };
      }
    }
    return Object.assign(deleteCharacter(key, storage), { impact, stage: "build" });
  }

  /** plan 2026-08-25-002 U2 (#518) — rename a build, and everything filed under
   *  its name.
   *
   *  The app has no stable build id: this store keys by name, and so does every
   *  other store that references a build. The name IS the identity, which is why
   *  a rename is a transaction across two storage keys rather than an edit to a
   *  field.
   *
   *  THE TRAP: `pickInputs` writes the name INTO the record as well as using it
   *  as the store key. Moving only the key leaves a record whose inputs still
   *  name the old build — loading it restores the old name into state, and the
   *  next autosave re-creates exactly the build the rename removed. Both are
   *  rewritten here, and `tests/persist.test.js` pins the round-trip rather than
   *  the key, because a key-only rename passes every other test.
   *
   *  Nothing else about the record moves. A rename is not a save: `savedAt`,
   *  `snapshot`, `query` and `stampedBuildId` are carried verbatim, or a build
   *  that has not been re-solved would re-stamp itself current and silence its
   *  own staleness warning.
   *
   *  ORDER AND ROLLBACK. Progress moves first, so a failure there changes
   *  nothing at all. If the build write then fails, the progress move is undone
   *  — and that rollback is not futile despite writing to the storage that just
   *  refused: the write that failed is the one that grew the store by holding
   *  both build keys at once, while the rollback restores a same-sized entry to
   *  a key that already existed. A rollback that fails in turn still reports
   *  failure, leaving progress under a name with no build — which is the state
   *  "Your data" already marks and can delete, and is strictly better than
   *  reporting a success that did not happen.
   *
   *  Refusals are named rather than merged into one falsy result, because the
   *  rail has to tell the player which one happened. */
  function renameBuild(from, to, storage) {
    const oldKey = String(from == null ? "" : from);
    const newKey = String(to == null ? "" : to).trim();
    if (!newKey) return { ok: false, reason: "empty" };
    const all = readAll(storage);
    if (!Object.prototype.hasOwnProperty.call(all, oldKey)) return { ok: false, reason: "missing" };
    // Trimming to the build's own name is a no-op, not a self-collision: the
    // record at that key IS this build.
    if (newKey === oldKey) return { ok: true, unchanged: true, from: oldKey, to: newKey };
    if (Object.prototype.hasOwnProperty.call(all, newKey)) {
      return { ok: false, reason: "collision", from: oldKey, to: newKey };
    }

    const F = _farming();
    const moved = F ? F.renameProgress(oldKey, newKey, storage) : { ok: true, missing: true };
    if (moved && moved.ok === false) {
      return { ok: false, reason: "write", stage: "farming", from: oldKey, to: newKey };
    }

    const rec = Object.assign({}, all[oldKey]);
    rec.name = newKey;
    rec.inputs = Object.assign({}, rec.inputs || {}, { characterName: newKey });
    const next = Object.assign(Object.create(null), all);
    next[newKey] = rec;
    delete next[oldKey];
    const res = writeAll(next, storage);
    if (!res.ok) {
      // Whether the rollback landed is the difference between "nothing was
      // changed" and a lie. Reported rather than assumed: a rollback that fails
      // leaves progress under a name with no build, and the player has to be
      // told where it went.
      const back = (F && moved && !moved.missing) ? F.renameProgress(newKey, oldKey, storage) : { ok: true };
      return { ok: false, reason: res.error || "write", stage: "build",
        rolledBack: !!(back && back.ok !== false), from: oldKey, to: newKey };
    }
    return { ok: true, from: oldKey, to: newKey };
  }

  const api = {
    STORE_KEY, INPUT_KEYS, stripResult, migrateResult, migrateRecord, pickInputs, serializeCharacter,
    saveCharacter, listCharacters, loadCharacter, deleteCharacter,
    deletionImpact, deleteBuildAndDependents, renameBuild,
    allCharacters, saveMany,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") window.CharacterStore = api;
})();
