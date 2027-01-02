// Single-loadout share exporters. Four presentation formats (forum-ready Markdown
// and BBCode, a spreadsheet CSV, a print-friendly HTML fragment) plus a portable
// JSON envelope, all rendered from ONE shared content model — `Projection.project(rec)`
// — so their content never drifts (U4). Each item shows its worn affixes, assigned
// augments (with color + Lunar/Solar cues), and crafting upgrades; every build lists
// its completed set bonuses — with the pieces that composed them, wildcard and
// chosen-membership picks included — and a priority-stat attribution section. The portable JSON
// (U5) carries the proven save-snapshot `core` verbatim plus the resolved view, so it
// can be re-imported later. User-derived text stays escaped/neutralized per format
// (formula-injection for CSV, tag-stripping for BBCode, entity-escaping for MD/HTML).
// Pure, dual-exported for Node tests. Namespaced global `LoadoutExport`.
(function () {
  "use strict";


// #353 — the presence predicate from projection.js (one definition app-wide);
// browser-global-first, require() under node.
const _expIsPresenceType = (typeof Projection !== "undefined" && Projection.isPresenceType)
  ? Projection.isPresenceType
  : (typeof require !== "undefined" ? require("./projection.js").isPresenceType : null);
  // The shared content projection (loaded before exporters.js in the browser;
  // require()'d in Node tests). Sole source of the resolved content model.
  const Proj = (typeof Projection !== "undefined") ? Projection
    : (typeof require !== "undefined" ? require("./projection.js") : null);

  // Affix label + character-constraint helpers now live in projection.js (single
  // definition). Kept here as named delegates so the public API and the Node tests
  // that reference them keep resolving.
  const fmtAffix = Proj.affixLabel;
  const constraintPairs = Proj.constraintPairs;
  const constraintLines = Proj.constraintLines;

  // ---- escapers (one per format, each self-contained) ----

  /** #668 — the ONE roster of character-level notices every export surface renders.
   *
   *  This replaces four hand-enumerated lists. Hand-enumeration was not a style
   *  problem: FIVE notices — dodgeMaxDexNotice, packFilterNotice, setFilterNotice,
   *  setPinNotice, essenceNotice — sat in the projection bag and reached NONE of the
   *  four surfaces, because adding a notice needed four separate edits nobody made.
   *  Two of them (#246 packFilter, setFilter) exist specifically so a recipient does
   *  not read a shared build as a full-roster optimum after a filter narrowed the
   *  pool, and one (#573 dodgeMaxDex) had an evidence doc asserting it rode the
   *  export bag. It did not. A build shared before this fix carried the claim and
   *  dropped the caveat.
   *
   *  `csv` is the CSV row label. Order is the on-page order and is load-bearing;
   *  `noticeRosterCoversProjection` in tests/exporters.test.js fails if a key the
   *  projection bag can populate is missing here, so the SIXTH omission cannot ship.
   *
   *  Values may be a string or an array of lines; `noticeLines` normalizes both, so
   *  a new notice needs one row here and no renderer change at all. */
  const CHARACTER_NOTICES = [
    { key: "sourcePendingNotice", csv: "Source verification pending" },
    { key: "creditNotice", csv: "Declared" },
    { key: "saturationNotice", csv: "Saturated" },
    { key: "outbidNotice", csv: "Outbid" },
    { key: "emptySlotNotice", csv: "Free slots" },
    { key: "absorptionQuarantineNotice", csv: "Excluded" },
    { key: "craftingExcludedNotice", csv: "Scope" },
    { key: "augCeilingNotice", csv: "Scope" },
    { key: "dodgeMaxDexNotice", csv: "Dodge scope" },
    { key: "jumpSoftCapNotice", csv: "Jump soft cap" },
    { key: "softCapNotice", csv: "Soft cap" },
    { key: "mrrCapNotice", csv: "MRR cap" },
    { key: "conditionalNotice", csv: "Conditional effect" },
    { key: "tierRenameNotice", csv: "Renamed on upgrade" },
    { key: "splitMechanicNotice", csv: "Split mechanic" },
    { key: "capSurplusNotice", csv: "Cap surplus" },
    // #747 — beside its mirror above, and exported for the same reason: a
    // recipient reading a shared build cannot otherwise tell how many slots one
    // stat consumed. Distinct CSV label because the two say opposite things —
    // "your cap is wasting gear" versus "you have no cap and this stat took N picks".
    { key: "capOpportunityNotice", csv: "Slots per stat" },
    { key: "blockNotice", csv: "Blocked" },
    { key: "acquisitionFilterNotice", csv: "Acquisition filters" },
    { key: "packFilterNotice", csv: "Content not owned" },
    { key: "setFilterNotice", csv: "Excluded sets" },
    { key: "setPinNotice", csv: "Required sets" },
    // #742/#851 — the two pin disclosures beside the set pins they mirror.
    { key: "augPinNotice", csv: "Pinned augment" },
    { key: "pinnedThroughNotice", csv: "Pinned through filter" },
    { key: "essenceNotice", csv: "Essence crafting" },
    { key: "greenSteelNotice", csv: "Legendary Green Steel" },
  ];

  /** Every line a character notice carries, whether it is stored as one string or
   *  an array of them. Empty array when absent, so callers never branch on shape. */
  function noticeLines(character, key) {
    const v = character && character[key];
    if (Array.isArray(v)) return v.filter(Boolean);
    return v ? [v] : [];
  }

  function mdEsc(s) {
    // Escape HTML (blocks raw <script>/<img>) AND markdown link/emphasis
    // metacharacters, so a name from an imported backup can't inject a live
    // link or formatting into the shared post.
    return String(s == null ? "" : s)
      .replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]))
      .replace(/[\\[\]()!*_`|]/g, "\\$&");
  }

  // Prefix a leading formula trigger so a spreadsheet treats the cell as text,
  // then apply RFC-4180 quoting for commas/quotes/newlines.
  function csvSafe(field) {
    let s = field == null ? "" : String(field);
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    if (/[",\n\r]/.test(s)) s = '"' + s.replace(/"/g, '""') + '"';
    return s;
  }
  function csvRow(cells) { return cells.map(csvSafe).join(","); }

  function htmlEsc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // Escape BBCode metacharacters in user-derived text so a name from an imported
  // backup can't inject forum tags. Brackets are stripped (BBCode has no portable
  // escape for a literal '['), which is safe for item/affix/character names.
  function bbEsc(s) { return String(s == null ? "" : s).replace(/[[\]]/g, ""); }

  // ---- visual-cue vocabulary (U3): emoji + word, one legend per document ----

  // [emoji, word] per cue key. Content is identical across formats; only BBCode
  // additionally wraps a color word in a real [color] tag (see cue()).
  const CUE = {
    color: {
      red: ["🔴", "Red"], yellow: ["🟡", "Yellow"], blue: ["🔵", "Blue"],
      green: ["🟢", "Green"], orange: ["🟠", "Orange"], purple: ["🟣", "Purple"],
      colorless: ["⚪", "Colorless"], clear: ["⚪", "Colorless"],
    },
    moon: { Lunar: ["🌙", "Lunar"], Solar: ["☀️", "Solar"] },
    craft: {
      dino: ["🦴", "Dino Bone"], nc: ["✨", "Nearly Completed"], roll: ["🎲", "Choice"],
      vik: ["⚗️", "Viktranium"], seal: ["🔮", "Sealed"],
      // #194/#687 — one system, one family. The label row opens with the cue
      // word, so the de-stutter below names the system once. `lgsEmpty`
      // deliberately carries no cue (the `vikEmpty` rule: an empty altar is not a
      // craft to go and apply).
      lgs: ["💠", "Legendary Green Steel"],
      // #766 — Slaver's crafting; `slaversEmpty` carries no cue, the `vikEmpty` rule.
      slavers: ["⛓️", "Slaver's crafting"],
      joker: ["🃏", "Wildcard set"], membership: ["🔗", "Set craft"],
      // #193 — without an entry here `craftStr` renders the row bare, so an
      // Essence craft read as an ordinary affix line in every text export while
      // its siblings carried a cue. The legend below lists it for the same reason.
      essence: ["🔧", "Essence Crafting"],
      // #603 — a placed Set Augment used to render bare, because a family with no
      // entry here gets no cue at all. It is the family that needs one most: the
      // augment carries the set, and the host item's own data says nothing about
      // it, so a recipient of a shared build cannot re-derive the placement.
      augmentset: ["🧩", "Set Augment"],
    },
  };
  // BBCode named colors for the augment-color words (real color, per KTD5).
  const BB_COLOR = {
    red: "red", yellow: "olive", blue: "blue", green: "green",
    orange: "orange", purple: "purple", colorless: "gray", clear: "gray",
  };

  function cueParts(kind, key) {
    const map = CUE[kind] || {};
    return map[key] || map[String(key).toLowerCase()] || null;
  }
  // A rendered cue: "🔴 Red" (text formats) or "🔴 [color=red]Red[/color]" (BBCode,
  // color kind only). Cue markup is trusted (never escaped); callers escape the
  // user-derived text around it.
  function cue(kind, key, fmt) {
    const p = cueParts(kind, key);
    if (!p) return "";
    const emoji = p[0], word = p[1];
    if (fmt === "bb" && kind === "color" && BB_COLOR[String(key).toLowerCase()]) {
      return `${emoji} [color=${BB_COLOR[String(key).toLowerCase()]}]${word}[/color]`;
    }
    return `${emoji} ${word}`;
  }

  // The one-time cue legend. `wrap` styles the whole line per format.
  function legendText(fmt) {
    const colors = ["red", "yellow", "blue", "green", "orange", "purple", "colorless"]
      .map((k) => cue("color", k, fmt)).join("  ");
    const moon = ["Lunar", "Solar"].map((k) => cue("moon", k, fmt)).join("  ");
    const craft = ["dino", "nc", "roll", "vik", "seal", "lgs", "slavers", "essence", "joker",
      "membership", "augmentset"]
      .map((k) => cue("craft", k, fmt)).join("  ");
    return `Legend — augment slots: ${colors} · ${moon} · crafting: ${craft}`;
  }

  // ---- per-format content helpers (operate on the resolved view; escape user text) ----

  function affixList(affixes, esc) {
    return (affixes || []).map((a) => esc(fmtAffix(a))).filter(Boolean).join(", ");
  }

  // U5 (R11) — the pieces that composed one set, rendered through projection's
  // SINGLE member label (`Proj.setMemberLabel`) so the Set Bonuses card and all
  // five text formats name a piece identically. A wildcard or chosen-membership
  // pick carries the set in no item data whatsoever, so a format that printed only
  // the set name told a recipient a bonus was active and refused to say what
  // produced it — solve-visible but share-invisible.
  //
  // Only the user-derived item/slot text is escaped; the label's own punctuation is
  // structural and trusted, exactly as cue markup is. Escaping the finished label
  // would turn markdown's "(Trinket)" into a literal "\(Trinket\)".
  function memberList(members, esc) {
    return (members || []).map((m) => Proj.setMemberLabel({
      item: esc(m.item), slot: m.slot == null ? null : esc(m.slot), kind: m.kind,
    })).join(", ");
  }

  // One placed augment: color cue [· Lunar/Solar cue]: name [— granted affixes].
  function augStr(aug, esc, fmt) {
    const head = [];
    const c = cue("color", aug.slotColor || aug.color, fmt);
    if (c) head.push(c);
    if (aug.lunarSolar) { const m = cue("moon", aug.lunarSolar, fmt); if (m) head.push(m); }
    const lead = head.join(" · ");
    const eff = affixList(aug.affixes, esc);
    return `${lead ? lead + ": " : ""}${esc(aug.name)}${eff ? " — " + eff : ""}`;
  }

  // One crafting upgrade: craft-family cue, then the label.
  //
  // #603 — the cue's WORD is dropped when the label already opens with it, so the
  // system is named once instead of twice. Every family used to stutter:
  //
  //   before   💠 Green Steel: Green Steel: Constitution +6 Insight
  //   after    💠 Green Steel: Constitution +6 Insight
  //
  // The emoji is always kept, so the legend still explains every marker in the
  // body. Trimming the LABEL instead is not an option: `toGearset` prints
  // `cr.label` with no cue at all, so it has to stay self-describing on its own.
  //
  // A family whose label does not open with its system name is untouched — `dino`
  // leads with the insert type (`Claw: …`), which the cue does not duplicate.
  function craftStr(cr, esc, fmt) {
    const parts = cueParts("craft", cr.family);
    const label = String(cr.label == null ? "" : cr.label);
    if (!parts) return esc(label);
    const [emoji, word] = parts;
    const opensWithWord = label.toLowerCase().startsWith(word.toLowerCase());
    if (opensWithWord) return `${emoji} ${esc(label)}`;
    return `${cue("craft", cr.family, fmt)}: ${esc(label)}`;
  }

  // One attribution source line: "Type +Value — Source [ (set)] [ via slots]".
  function sourceStr(p, esc) {
    // #353 — the shared predicate; this shape names the field `bonusType`
    // (camelCase) rather than `bonus_type`, so probe it explicitly.
    const isBool = _expIsPresenceType(p.bonusType);
    // #227 — an adjudicated untyped affix has no bonus type; without this every
    // share format printed the literal "null". Matches the label results.js uses,
    // so a shared loadout reads the same as the one on screen.
    const type = isBool ? "feature"
      : p.bonusType == null && p.viaAffix ? "named bonus"
      : esc(p.bonusType == null || p.bonusType === "" ? "untyped" : p.bonusType);
    const val = isBool ? "✓" : "+" + esc(p.value);
    const slots = (p.slots && p.slots.length) ? ` via ${p.slots.map(esc).join(", ")}` : "";
    const tag = p.viaSet ? " (set)" : "";
    // U3 (R8) — a declared credit carries its own label and no slot, so a shared
    // loadout shows which numbers the recipient's own gear produces and which one
    // the sender asserted. The label comes from the solver, so the app and every
    // export format cannot drift apart.
    // #205 — a universal spell-DC enchantment is credited to the ranked school but
    // printed on the item under its own name. Naming it here means a shared build
    // tells the reader what to look for on the item, in every export format.
    const via = p.viaAffix ? ` as ${esc(p.viaAffix)}` : "";
    // U3 (#290/#291) — a cross-added credit names its fully-stacking SOURCE stat
    // ("from Universal Spell Power"), the same wording the app's receipts use.
    // One clause in the one shared sourceStr, so every format carries it.
    const from = p.crossAdd ? ` from ${esc(p.crossAdd)}` : "";
    return `${type} ${val} — ${esc(p.source)}${tag}${slots}${via}${from}`;
  }

  // The cap note for a priority stat, matching results.js: shown only when a cap is
  // set AND the raw contribution sum exceeds the achieved total (i.e. it clamped).
  function capNote(a, esc) {
    const raw = a.sources.reduce((s, p) => s + (p.value || 0), 0);
    return (a.cap != null && raw > a.total) ? ` (capped at ${esc(a.total)} · raw ${esc(raw)})` : "";
  }

  // #245 — the craft-carried disclosure, ONE wording for every export. `it` is a
  // projected loadout entry; empty string when the item earns its slot natively.
  function carriedStr(it, esc2) {
    const parts = it.craftCarried || [];
    if (!parts.length) return "";
    const txt = parts.map((p) => `${esc2(p.stat)} +${esc2(p.value)} (${esc2(p.family)})`).join(", ");
    return `Picked only for its crafts: ${txt}`;
  }

  // #91 (U6/R10) — one utility-effect receipt, ONE shape for every text format:
  // "effect — from item" (the item clause omitted when the credited carrier is
  // unknown, mirroring results.js's receipts). Only user-derived text is escaped.
  function utilityEffectStr(e, esc) {
    return `${esc(e.name)}${e.item ? ` — from ${esc(e.item)}` : ""}`;
  }

  // #262 — the no-drop-source disclosure, ONE wording for every export. The
  // projected entry carries the shared phrase itself (projection.js
  // NO_DROP_SOURCE_WORDING, only-when-set), so every format — and the portable
  // JSON, which inherits the resolved view verbatim — prints the identical
  // sentence or nothing. Trusted constant text, no user-derived parts, so no
  // per-format escaping is needed.
  function noDropStr(it) { return it.noDropSource || ""; }
  // #773 — the player-authored disclosure, same shape and same rule as #262: the
  // projected entry carries the shared phrase itself, so every format prints the
  // identical sentence or nothing. Rendered at each of the four sites below
  // rather than only carried, because carrying is necessary and not sufficient —
  // an item whose numbers the sender typed must not reach a reader unlabelled.
  function authoredStr(it) { return it.playerAuthored || ""; }
  // #681 — the crafted-down disclosure, same shape and same rule as #262: a
  // per-item note rides with the item it qualifies, in EVERY format. Without it an
  // export reads "Legendary Gem of Many Facets (ML 25)", which is the exact
  // contradiction the app card now explains and the export would not.
  function craftedStr(it) { return it.craftedNote || ""; }
  // #866 — where the item comes from, from the ONE model the Loadout card reads
  // (`Proj.itemSource`). Links only where the build stamped a wiki URL and the
  // format has link syntax; CSV and the gearset print the plain names. The URL
  // was vetted to a ddowiki page in projection, and is still escaped for the
  // characters each format's link syntax gives meaning to.
  function itemSourceStr(it, fmt, esc) {
    const s = it && it.source;
    if (!s) return "";
    const roll = it.dropRoll ? ` · Required drop roll: ${esc(it.dropRoll.set)}` : "";
    if (!s.quest || fmt === "plain") return esc(s.text) + roll;
    const link = (name, url) => {
      if (!url) return esc(name);
      if (fmt === "md") return `[${esc(name)}](${url.replace(/[()\s]/g, encodeURIComponent)})`;
      if (fmt === "bb") return `[url=${url.replace(/[\[\]\s]/g, encodeURIComponent)}]${esc(name)}[/url]`;
      if (fmt === "html") return `<a href="${htmlEsc(url)}">${esc(name)}</a>`;
      return esc(name);
    };
    return link(s.quest, s.questUrl)
      + (s.pack ? ` · ${link(s.pack, s.packUrl)}` : "")
      + (s.note ? ` (${esc(s.note)})` : "") + roll;
  }

  // ---- Markdown ----

  function toMarkdown(rec, dataset) {
    const view = Proj.project(rec, dataset);
    let out = `# ${mdEsc(view.character.name)}\n\n`;
    out += `_${view.character.sourcePendingNotice ? "Historical" : "Optimal"} loadout — built with the DDO Loadout Optimizer._\n\n`;
    // U4 (R9) — the qualifier must ride with the claim it qualifies. A shared build
    // asserting an optimal loadout, with a player-typed number folded into its
    // totals and no statement that it was unverified, is exactly the
    // solve-visible-but-share-invisible failure this repo forbids. #239, U6/#249,
    // #245, #339, #110 and #246 are all the same channel and the same reason:
    // carrying a notice through the model is necessary, not sufficient — each
    // renderer has to print it. #668 made that one loop instead of four lists.
    for (const n of CHARACTER_NOTICES)
      for (const line of noticeLines(view.character, n.key)) out += `> ${mdEsc(line)}\n\n`;
    out += view.character.constraints.filter(([k]) => k !== "Character").map(([k, v]) => `**${mdEsc(k)}:** ${mdEsc(v)}`).join("  \n") + "\n\n";
    out += `_${mdEsc(legendText("md"))}_\n\n`;
    out += `## Loadout\n\n`;
    for (const it of view.loadout) {
      out += `- **${mdEsc(it.slot)}** — ${mdEsc(it.item)} (ML ${mdEsc(it.ml == null ? "?" : it.ml)})\n`;
      const src = itemSourceStr(it, "md", mdEsc);
      if (src) out += `  - From: ${src}\n`;
      const aff = affixList(it.affixes, mdEsc);
      if (aff) out += `  - ${aff}\n`;
      for (const aug of it.augments) out += `  - ${augStr(aug, mdEsc, "md")}\n`;
      for (const cr of it.crafting) out += `  - ${craftStr(cr, mdEsc, "md")}\n`;
      const carried = carriedStr(it, mdEsc);
      if (carried) out += `  - ⚒ ${carried}\n`;
      // #262 — the disclosure rides with the item it qualifies, in every format.
      const nd = noDropStr(it);
      if (nd) out += `  - ⚠ ${nd}\n`;
      const pa = authoredStr(it);
      if (pa) out += `  - ✎ ${pa}\n`;
      const cd = craftedStr(it);
      if (cd) out += `  - ⚒ ${mdEsc(cd)}\n`;
    }
    if (view.sets.length) {
      out += `\n## Set bonuses\n\n`;
      for (const s of view.sets) {
        out += `- **${mdEsc(s.set)}**${s.pieces ? ` (${mdEsc(s.pieces)} pieces)` : ""}\n`;
        const aff = affixList(s.affixes, mdEsc);
        if (aff) out += `  - ${aff}\n`;
        const mem = memberList(s.members, mdEsc);
        if (mem) out += `  - Pieces: ${mem}\n`;
      }
    }
    const stats = Object.keys(view.attribution);
    if (stats.length) {
      out += `\n## Stat breakdown\n\n`;
      // #449 (U2, R15/R18) — the achieved/ceiling fraction, in every format.
      // The full statement prints ONCE per document; each stat carries only the
      // short form naming what its denominator is. Carrying the fields on the
      // projection puts them in ZERO exports — the bundle is content, not a
      // renderer — so this site, and the three below it, are what make the
      // fraction shared rather than app-only.
      if (view.character.ceilingStatement) out += `_${mdEsc(view.character.ceilingStatement)}_\n\n`;
      for (const stat of stats) {
        const a = view.attribution[stat];
        out += `- **${mdEsc(stat)}** → +${mdEsc(a.total)}${capNote(a, mdEsc)}\n`;
        if (a.ceiling) out += `  - Ceiling: ${mdEsc(a.ceiling.line)}\n`;
        for (const p of a.sources) out += `  - ${sourceStr(p, mdEsc)}\n`;
      }
    }
    // #91 (U6/R10) — the Utility tier's section. ABSENT report (view.utility
    // missing — a healed pre-feature restore) renders nothing; zero-count prints
    // the canonical zero-state line rather than an empty list (R9).
    if (view.utility) {
      out += `\n## Utility effects (${mdEsc(view.utility.count)})\n\n`;
      out += `_${mdEsc(view.utility.line)}_\n\n`;
      for (const e of view.utility.effects) out += `- ${utilityEffectStr(e, mdEsc)}\n`;
      // #332 — the ranked-but-uncounted disclosure travels with every export, not
      // just the app card: a shared loadout must read the same as the one on screen.
      if (view.utility.excludedLine) out += `\n_${mdEsc(view.utility.excludedLine)}_\n`;
      // #348 (U5/R14) — what the container could not secure, and the price of the
      // top miss. Same single-source contract as every other line here: the
      // sentences come from projection.js, never re-worded per format.
      if ((view.utility.unsecuredLines || []).length) {
        out += `\n**Not secured**\n\n`;
        for (const l of view.utility.unsecuredLines) out += `- ${mdEsc(l)}\n`;
      }
      if (view.utility.priceLine) out += `\n_${mdEsc(view.utility.priceLine)}_\n`;
    }
    return out;
  }

  // ---- BBCode ----

  function toBBCode(rec, dataset) {
    const view = Proj.project(rec, dataset);
    let out = `[b]${bbEsc(view.character.name)}[/b]\n`;
    out += `[i]${view.character.sourcePendingNotice ? "Historical" : "Optimal"} loadout — built with the DDO Loadout Optimizer.[/i]\n\n`;
    for (const n of CHARACTER_NOTICES)
      for (const line of noticeLines(view.character, n.key)) out += `[i]${bbEsc(line)}[/i]\n\n`;
    out += view.character.constraints.filter(([k]) => k !== "Character").map(([k, v]) => `[b]${bbEsc(k)}:[/b] ${bbEsc(v)}`).join(" | ") + "\n\n";
    out += `[i]${legendText("bb")}[/i]\n\n`;
    out += `[b]Loadout[/b]\n[list]\n`;
    for (const it of view.loadout) {
      out += `[*][b]${bbEsc(it.slot)}[/b] — ${bbEsc(it.item)} (ML ${bbEsc(it.ml == null ? "?" : it.ml)})`;
      const aff = affixList(it.affixes, bbEsc);
      if (aff) out += `: ${aff}`;
      for (const aug of it.augments) out += `\n  [*]${augStr(aug, bbEsc, "bb")}`;
      for (const cr of it.crafting) out += `\n  [*]${craftStr(cr, bbEsc, "bb")}`;
      const carried = carriedStr(it, bbEsc);
      if (carried) out += `\n  [*]${carried}`;
      // #262 — the disclosure rides with the item it qualifies, in every format.
      const nd = noDropStr(it);
      if (nd) out += `\n  [*]⚠ ${nd}`;
      const pa = authoredStr(it);
      if (pa) out += `\n  [*]✎ ${pa}`;
      const cd = craftedStr(it);
      if (cd) out += `\n  [*]⚒ ${bbEsc(cd)}`;
      const src = itemSourceStr(it, "bb", bbEsc);
      if (src) out += `\n  [*]From: ${src}`;
      out += `\n`;
    }
    out += `[/list]\n`;
    if (view.sets.length) {
      out += `\n[b]Set bonuses[/b]\n[list]\n`;
      for (const s of view.sets) {
        out += `[*][b]${bbEsc(s.set)}[/b]${s.pieces ? ` (${bbEsc(s.pieces)} pieces)` : ""}`;
        const aff = affixList(s.affixes, bbEsc);
        if (aff) out += `: ${aff}`;
        const mem = memberList(s.members, bbEsc);
        if (mem) out += `\n  [*]Pieces: ${mem}`;
        out += `\n`;
      }
      out += `[/list]\n`;
    }
    const stats = Object.keys(view.attribution);
    if (stats.length) {
      out += `\n[b]Stat breakdown[/b]\n`;
      // #449 (U2) — same two writes as the Markdown site: statement once, short
      // form per stat.
      if (view.character.ceilingStatement) out += `[i]${bbEsc(view.character.ceilingStatement)}[/i]\n`;
      out += `[list]\n`;
      for (const stat of stats) {
        const a = view.attribution[stat];
        out += `[*][b]${bbEsc(stat)}[/b] → +${bbEsc(a.total)}${capNote(a, bbEsc)}`;
        if (a.ceiling) out += `\n  [*]Ceiling: ${bbEsc(a.ceiling.line)}`;
        for (const p of a.sources) out += `\n  [*]${sourceStr(p, bbEsc)}`;
        out += `\n`;
      }
      out += `[/list]\n`;
    }
    // #91 (U6/R10) — same three-state rule as the Markdown section.
    if (view.utility) {
      out += `\n[b]Utility effects (${bbEsc(view.utility.count)})[/b]\n`;
      out += `[i]${bbEsc(view.utility.line)}[/i]\n`;
      if (view.utility.effects.length) {
        out += `[list]\n`;
        for (const e of view.utility.effects) out += `[*]${utilityEffectStr(e, bbEsc)}\n`;
        out += `[/list]\n`;
      }
      if (view.utility.excludedLine) out += `[i]${bbEsc(view.utility.excludedLine)}[/i]\n`;   // #332
      if ((view.utility.unsecuredLines || []).length) {                                        // #348
        out += `[b]Not secured[/b]\n[list]\n`;
        for (const l of view.utility.unsecuredLines) out += `[*]${bbEsc(l)}\n`;
        out += `[/list]\n`;
      }
      if (view.utility.priceLine) out += `[i]${bbEsc(view.utility.priceLine)}[/i]\n`;          // #348
    }
    return out;
  }

  // ---- CSV ----

  function toCsv(rec, dataset) {
    const view = Proj.project(rec, dataset);
    const rows = [];
    for (const [k, v] of view.character.constraints) rows.push(csvRow([k, v]));
    for (const n of CHARACTER_NOTICES)
      for (const line of noticeLines(view.character, n.key)) rows.push(csvRow([n.csv, line]));
    rows.push("");
    rows.push(csvRow(["Legend", legendText("csv")]));
    rows.push("");
    // #866 — `Source` is appended LAST so every existing column keeps its index.
    rows.push(csvRow(["Slot", "Item", "ML", "Affixes", "Augments", "Crafting", "Source"]));
    for (const it of view.loadout) {
      // #245 — the craft-carried note joins the Crafting cell: it is a fact
      // about why the crafts matter, and a new column would break header pins.
      // #262 — the no-drop note joins the same notes cell for the same reason.
      const craftCell = it.crafting.map((cr) => craftStr(cr, (s) => s, "csv"))
        .concat(carriedStr(it, (s) => s) || [])
        .concat(noDropStr(it) || [])
        .concat(authoredStr(it) || [])
        .concat(craftedStr(it) || [])
        .join(" | ");
      rows.push(csvRow([
        it.slot, it.item, it.ml,
        affixListCsv(it.affixes),
        it.augments.map((aug) => augStr(aug, (s) => s, "csv")).join(" | "),
        craftCell,
        itemSourceStr(it, "plain", (s) => s),
      ]));
    }
    if (view.sets.length) {
      rows.push("");
      // "Pieces" is the satisfied TIER THRESHOLD; "From" names the actual items.
      // Distinct columns on purpose — they are different facts and a build can
      // complete a 3-piece tier with two worn items and one wildcard pick.
      rows.push(csvRow(["Set bonus", "Pieces", "Grants", "From"]));
      for (const s of view.sets) {
        rows.push(csvRow([s.set, s.pieces == null ? "" : s.pieces, affixListCsv(s.affixes),
          memberList(s.members, (x) => x)]));
      }
    }
    const stats = Object.keys(view.attribution);
    if (stats.length) {
      rows.push("");
      rows.push(csvRow(["Stat", "Total", "Capped", "Sources"]));
      for (const stat of stats) {
        const a = view.attribution[stat];
        const raw = a.sources.reduce((s, p) => s + (p.value || 0), 0);
        const capped = (a.cap != null && raw > a.total) ? `capped at ${a.total} (raw ${raw})` : "";
        rows.push(csvRow([stat, a.total, capped, a.sources.map((p) => sourceStr(p, (s) => s)).join(" | ")]));
      }
    }
    // #449 (U2, R15/R18) — the achieved/ceiling fraction. Its OWN section, in the
    // Utility section's shape (banner row, header row, one row per entry), rather
    // than two more columns on the stat table: the same reason #245/#262 folded
    // their per-item notes into an existing cell — a new column breaks every
    // consumer pinned to the four-column stat header. Emitted only for stats that
    // carry a row, so a pre-#449 restore prints no section at all.
    const withCeiling = Object.keys(view.attribution).filter((s) => view.attribution[s].ceiling);
    if (withCeiling.length) {
      rows.push("");
      rows.push(csvRow(["Ceiling basis", view.character.ceilingStatement]));
      rows.push(csvRow(["Stat", "Achieved / ceiling", "Ceiling note"]));
      for (const stat of withCeiling) {
        const c = view.attribution[stat].ceiling;
        rows.push(csvRow([stat, c.fraction, c.short]));
      }
    }
    // #91 (U6/R10) — the Utility section: the canonical line, then one row per
    // receipt. ABSENT report emits nothing; zero-count emits the line alone.
    if (view.utility) {
      rows.push("");
      rows.push(csvRow(["Utility effects", view.utility.line]));
      if (view.utility.effects.length) {
        rows.push(csvRow(["Utility effect", "From"]));
        for (const e of view.utility.effects) rows.push(csvRow([e.name, e.item == null ? "" : e.item]));
      }
      if (view.utility.excludedLine) rows.push(csvRow(["Utility exclusion", view.utility.excludedLine]));   // #332
      for (const l of (view.utility.unsecuredLines || [])) rows.push(csvRow(["Utility not secured", l]));   // #348
      if (view.utility.priceLine) rows.push(csvRow(["Utility price", view.utility.priceLine]));             // #348
    }
    return rows.join("\n");
  }
  // csvSafe quotes the whole cell, so affix separators inside a cell are literal.
  function affixListCsv(affixes) { return (affixes || []).map(fmtAffix).filter(Boolean).join("; "); }

  // ---- print-friendly HTML fragment ----

  function toPrintHtml(rec, dataset) {
    const view = Proj.project(rec, dataset);
    let h = `<h1>${htmlEsc(view.character.name)}</h1>`;
    h += `<p class="pc">${view.character.constraints.filter(([k]) => k !== "Character").map(([k, v]) => `<strong>${htmlEsc(k)}:</strong> ${htmlEsc(v)}`).join(" &middot; ")}</p>`;
    for (const n of CHARACTER_NOTICES)
      for (const line of noticeLines(view.character, n.key))
        h += `<p class="declared-note"><em>${htmlEsc(line)}</em></p>`;
    h += `<p class="legend">${htmlEsc(legendText("md"))}</p>`;
    h += `<table><thead><tr><th>Slot</th><th>Item</th><th>ML</th><th>Affixes</th><th>Augments</th><th>Crafting</th></tr></thead><tbody>`;
    for (const it of view.loadout) {
      const carried = carriedStr(it, htmlEsc);
      const nd = noDropStr(it);
      // #245 + #262 — both per-item notes join the Crafting cell (same reason as
      // the CSV: it is the per-item notes column, and a new column breaks pins).
      const craftCell = it.crafting.map((cr) => craftStr(cr, htmlEsc, "md"))
        .concat(carried ? [`⚒ ${carried}`] : [])
        .concat(nd ? [`⚠ ${nd}`] : [])
        .concat(authoredStr(it) ? [`✎ ${htmlEsc(authoredStr(it))}`] : [])
        .concat(craftedStr(it) ? [`⚒ ${htmlEsc(craftedStr(it))}`] : [])
        .join("<br>");
      const src = itemSourceStr(it, "html", htmlEsc);
      h += `<tr><td>${htmlEsc(it.slot)}</td><td>${htmlEsc(it.item)}`
        + (src ? `<br><small class="src">From: ${src}</small>` : "")
        + `</td><td>${htmlEsc(it.ml)}</td>`
        + `<td>${affixList(it.affixes, htmlEsc)}</td>`
        + `<td>${it.augments.map((aug) => augStr(aug, htmlEsc, "md")).join("<br>")}</td>`
        + `<td>${craftCell}</td></tr>`;
    }
    h += `</tbody></table>`;
    if (view.sets.length) {
      h += `<h2>Set bonuses</h2><ul>`;
      for (const s of view.sets) {
        const aff = affixList(s.affixes, htmlEsc);
        const mem = memberList(s.members, htmlEsc);
        h += `<li><strong>${htmlEsc(s.set)}</strong>${s.pieces ? ` (${htmlEsc(s.pieces)} pieces)` : ""}${aff ? ` — ${aff}` : ""}`
          + `${mem ? `<div class="set-via">Pieces: ${mem}</div>` : ""}</li>`;
      }
      h += `</ul>`;
    }
    const stats = Object.keys(view.attribution);
    if (stats.length) {
      h += `<h2>Stat breakdown</h2>`;
      // #449 (U2) — same two writes as the Markdown site: statement once, short
      // form per stat.
      if (view.character.ceilingStatement) h += `<p class="declared-note"><em>${htmlEsc(view.character.ceilingStatement)}</em></p>`;
      h += `<ul>`;
      for (const stat of stats) {
        const a = view.attribution[stat];
        h += `<li><strong>${htmlEsc(stat)}</strong> → +${htmlEsc(a.total)}${capNote(a, htmlEsc)}<ul>`;
        if (a.ceiling) h += `<li>Ceiling: ${htmlEsc(a.ceiling.line)}</li>`;
        for (const p of a.sources) h += `<li>${sourceStr(p, htmlEsc)}</li>`;
        h += `</ul></li>`;
      }
      h += `</ul>`;
    }
    // #91 (U6/R10) — the Utility section, styled like the other sections.
    if (view.utility) {
      h += `<h2>Utility effects (${htmlEsc(view.utility.count)})</h2>`;
      h += `<p class="declared-note"><em>${htmlEsc(view.utility.line)}</em></p>`;
      if (view.utility.effects.length) {
        h += `<ul>`;
        for (const e of view.utility.effects) h += `<li>${utilityEffectStr(e, htmlEsc)}</li>`;
        h += `</ul>`;
      }
      if ((view.utility.unsecuredLines || []).length) {   // #348
        h += `<p class="declared-note"><strong>Not secured:</strong></p><ul>`;
        for (const l of view.utility.unsecuredLines) h += `<li>${htmlEsc(l)}</li>`;
        h += `</ul>`;
      }
      if (view.utility.priceLine) {                       // #348
        h += `<p class="declared-note"><em>${htmlEsc(view.utility.priceLine)}</em></p>`;
      }
      if (view.utility.excludedLine) {   // #332
        h += `<p class="declared-note"><em>${htmlEsc(view.utility.excludedLine)}</em></p>`;
      }
    }
    return h;
  }

  // ---- portable JSON (U5) ----

  // A versioned, re-importable envelope: the opaque `core` is the verbatim saved
  // record (the shape backup.js already round-trips), and `resolved` is the shared
  // content projection for later compare/diff. `format` carries the identifier so a
  // future import reader can tell a portable loadout from a plain backup file.
  // #91 (U6/R10) — the Utility tier rides as `resolved.utility` ({count, effects,
  // line}, plus #332's {excluded, excludedLine}: the ranked procs the count leaves
  // out and the one sentence naming them, plus #348's {ordered, unsecuredLines,
  // priceLine}: the container's order, what it could not secure and why, and the
  // priced top miss — all inherited from Proj.project, so the envelope needs no
  // per-field wiring) and verbatim in `core`'s snapshot
  // (`utilityReport`); a report-less snapshot carries neither, never a zero.
  // #449 (U2, R18) — the achieved/ceiling fraction rides as
  // `resolved.attribution[stat].ceiling`, inherited from Proj.project so the
  // envelope needs no per-field wiring. The denominator is named
  // `ceilingUpperBound`, not `ceiling`: Σ best sums each bonus-type bucket's best
  // source independently, those sources may compete for one slot, and a
  // third-party consumer of `ddo-loadout/v1` must not read the number as an
  // attainable target (KTD2). `format`/`schema_version` are UNCHANGED — the
  // envelope's contract is additive-optional (`utility`, `ordered`, `noDropSource`
  // all arrived the same way), and a reader written against v1 keeps parsing every
  // field it knew. A bump would falsely signal that the old shape no longer holds.
  // WRITE-ONCE: `core` aliases the live record and `resolved` shares its affix arrays
  // by reference. The only caller stringifies immediately (safe). The future
  // import/compare effort MUST deep-clone (or treat the envelope as read-only) before
  // retaining or mutating it, or it would edit the user's saved build in place.
  function toPortableJSON(rec, nowIso, dataset) {
    return {
      format: "ddo-loadout/v1",
      schema_version: 1,
      exported_at: nowIso || (typeof Date !== "undefined" ? new Date().toISOString() : null),
      app_build_id: (rec && rec.stampedBuildId) || null,
      core: rec,
      resolved: Proj.project(rec, dataset),
    };
  }

  // ---- #849: "Report a problem" ------------------------------------------------
  // Every player report that closed as not-reproduced (#679) or forked into two
  // issues for one report (#699/#700) lacked the same thing: the solve inputs.
  // Every report that carried an export was diagnosed from the file alone (#645).
  // The envelope above already IS that file, so a report is the envelope plus a
  // `report` block naming what the envelope's `app_build_id` does not: that field
  // is the DATASET build (persist.js `stampedBuildId`), and a triager needs the
  // footer BUILD too, because the two move independently. Additive-optional on
  // the ddo-loadout/v1 contract (like `utility` and `ordered` before it): the
  // format and schema_version are unchanged, so a report file still imports.
  // WRITE-ONCE like toPortableJSON — `core` aliases the live record; stringify at
  // once. `Object.assign` onto a fresh object never touches the envelope's own.
  const REPORT_ISSUE_URL = "https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/new";
  // The issue-form file the URL opens. Its field ids (`build`, `dataset`) are
  // what the query string below prefills; tests/exporters.test.js asserts the
  // file exists and carries those ids, so a rename on either side goes red.
  const REPORT_TEMPLATE = "player-report.yml";
  // The report is a FILE, never a paste. Measured in the browser on build
  // 09202026.16 with ONE ranked priority: the minified envelope is 55,977
  // characters (`core` 39 KB, of which the chosen items' affix lists are 32 KB;
  // `resolved` 16 KB) and pretty-printed 104,245 — past GitHub's 65,536-character
  // issue-body cap before a second priority is added. GitHub attaches `.json`
  // directly (docs: "Data and tabular files (.csv, .tsv, .log, .json, .jsonc)",
  // 25 MB), so the form takes the file and the page never touches the clipboard.

  function toReportJSON(rec, ctx) {
    const c = ctx || {};
    const inputs = (rec && rec.inputs) || {};
    const owned = inputs.pool === "owned";
    return Object.assign(toPortableJSON(rec, c.nowIso, c.dataset), {
      report: {
        app_build: c.appBuild || null,
        dataset_build: (rec && rec.stampedBuildId) || null,
        user_agent: c.userAgent || null,
        // Named so the player (and the triager) can see at a glance whether the
        // file carries a Trove inventory — the one thing in it the page did not
        // already show them, and the thing the issue form tells them they may
        // strip. A count, not the names: the names ride in `core.inputs`.
        owned_pool: owned,
        owned_names_count: owned && Array.isArray(inputs.ownedNames) ? inputs.ownedNames.length : 0,
      },
    });
  }

  /** The new-issue URL for a report: the form template plus its `build` and
   *  `dataset` fields prefilled by id. The export itself never rides here — a URL
   *  cannot carry it and the form's own textarea is where it goes. */
  function reportIssueUrl(ctx) {
    const c = ctx || {};
    const q = [["template", REPORT_TEMPLATE]];
    if (c.appBuild) { q.push(["title", `Loadout report: build ${c.appBuild}`]); q.push(["build", String(c.appBuild)]); }
    if (c.datasetBuild) q.push(["dataset", String(c.datasetBuild)]);
    return `${REPORT_ISSUE_URL}?${q.map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&")}`;
  }

  // ---- DDOBuilderV2 .gearset (U1-U3) ----

  // App slot -> DDOBuilderV2 file-grammar label, in the order the file emits them.
  // `Ring` appears twice because DDOBuilder names the two ring slots separately;
  // the two chosen Ring rows are consumed in solver order. Slots absent from this
  // table (Quiver, Rune Arm) have no file-grammar label and go to the record block.
  // `Main Hand` MUST render as `Weapon` — the parser tests `Hand:` before
  // `Weapon:`, so emitting the app's own label would file a weapon under Gloves.
  const GEARSET_SLOTS = [
    ["Goggles", "Eye"], ["Helmet", "Head"], ["Necklace", "Neck"], ["Trinket", "Trinket"],
    ["Armor", "Body"], ["Cloak", "Back"], ["Bracers", "Wrist"], ["Belt", "Waist"],
    ["Ring", "Finger1"], ["Boots", "Feet"], ["Gloves", "Hand"], ["Ring", "Finger2"],
    ["Main Hand", "Weapon"], ["Off Hand", "Offhand"],
  ];

  // Collapse any user-derived text to a single physical line. The record block
  // prefixes every line to read as commentary; a value carrying a newline would
  // otherwise split into an unprefixed second line. Today that line still sits
  // below the terminator and is inert, but the invariant is what keeps it inert
  // if the record block ever moves.
  //
  // Deliberately does NOT trim. An item name is compared by DDOBuilder with ==
  // against a catalog built from the same Gear Planner source ours is, so any
  // whitespace a name carries is carried on BOTH sides — trimming ours would turn
  // a match into a miss, which is the exact failure the verbatim-name rule exists
  // to prevent. Trimming also flattened the record block's indentation.
  function gsInline(s) { return String(s == null ? "" : s).replace(/[\r\n]+/g, " "); }

  // One placed augment as a brace entry: bonus type, stat, value, lowercased.
  // DDOBuilder splits on whitespace and requires EVERY token to appear in the
  // candidate augment's description text, placing one augment per entry — so a
  // multi-affix gem gets ONE entry built from its first affix, whose tokens all
  // appear in that gem's single combined description.
  function gearsetAug(aug) {
    const a = (aug.affixes || [])[0];
    if (!a || a.value == null) return "";
    const name = a.name != null ? a.name : a.stat;
    const type = a.type != null ? a.type : a.bonus_type;
    if (!name || !type) return "";
    return `{${String(type).toLowerCase()} ${String(name).toLowerCase()} ${a.value}}`;
  }

  // The importable half plus the record half, split by a single blank line —
  // DDOBuilder's file parser stops at the first empty line, so everything below
  // is invisible to it and fully visible to a reader.
  function toGearset(rec, dataset) {
    const view = Proj.project(rec, dataset);
    const inputs = (rec && rec.inputs) || {};

    // Group chosen items by app slot so the two Ring rows can be consumed in order.
    const bySlot = new Map();
    for (const it of view.loadout) {
      if (!bySlot.has(it.slot)) bySlot.set(it.slot, []);
      bySlot.get(it.slot).push(it);
    }
    const gear = [];
    const placed = new Set();
    for (const [appSlot, label] of GEARSET_SLOTS) {
      const row = (bySlot.get(appSlot) || []).shift();
      if (!row) continue;                       // slot left empty -> no line at all
      placed.add(row);
      const augs = (row.augments || []).map(gearsetAug).filter(Boolean).join("");
      gear.push(`${label}:${gsInline(row.item)}${augs}`);
    }
    const unmapped = view.loadout.filter((it) => !placed.has(it));

    // ---- the record block: commentary only, never parsed ----
    const rl = [];
    // Right-trim only, so intentional leading indentation survives.
    const say = (s) => rl.push(`# ${gsInline(s)}`.replace(/\s+$/, ""));
    say(`${view.character.name} — DDO Loadout Optimizer`);
    say("Everything below this point is ignored by DDOBuilderV2's importer.");
    if (view.character.sourcePendingNotice) say(view.character.sourcePendingNotice);
    rl.push("#");
    say("Solve inputs");
    const ml = inputs.ml == null ? null : inputs.ml;
    if (ml != null) say(`  ML ${ml}${inputs.mlFloor == null ? "" : ` (floor ${inputs.mlFloor})`}`);
    for (const [k, v] of view.character.constraints) {
      if (k === "Character" || k === "ML" || k === "Priorities") continue;
      say(`  ${k}: ${v}`);
    }
    for (const [slot, c] of Object.entries(inputs.slotConstraints || {})) {
      if (!c || !c.type) continue;
      const what = c.type === "empty" ? "locked empty"
        : c.type === "pin" ? `pinned to ${[].concat(c.variant || c.variantIds || c.pinnedVariantIds || []).join(", ")}`
          : c.type;
      say(`  ${slot} — ${what}`);
    }

    const priorities = (inputs.priorities || []);
    if (priorities.length) {
      rl.push("#");
      say("Ranked priorities and achieved values");
      priorities.forEach((stat, i) => {
        // #91 (U6) — the Utility sentinel has no attribution entry; its achieved
        // value is the effect count, read from the projected block. A report-less
        // snapshot (healed pre-feature restore) falls through to "-": unknown,
        // never a fabricated zero.
        if (stat === Proj.UTILITY_SENTINEL && view.utility) {
          say(`  ${i + 1}. ${stat}  ${view.utility.count}`);
          return;
        }
        const a = view.attribution[stat] || {};
        const bounds = [];
        if ((inputs.targetFloors || {})[stat] != null) bounds.push(`min ${inputs.targetFloors[stat]}`);
        if ((inputs.targetCaps || {})[stat] != null) bounds.push(`max ${inputs.targetCaps[stat]}`);
        const cap = (a.cap != null && a.total != null) ? ` (capped at ${a.cap})` : "";
        say(`  ${i + 1}. ${stat}  ${a.total == null ? "-" : a.total}${cap}${bounds.length ? ` [${bounds.join(", ")}]` : ""}`);
      });
    }

    // #345 (U1, R5) — the outbid disclosure reaches THIS export too. It is the
    // sixth writer, and the one #332 missed: a recipient reading a priority
    // sitting at 0 with a source in their own gear otherwise has no way to learn
    // that a higher-ranked priority took the slot rather than the data lacking it.
    for (const line of view.character.outbidNotice || []) {
      rl.push("#");
      say("Priorities a higher-ranked one outbid (informational)");
      say(`  ${line}`);
    }

    const augLines = [];
    const craftLines = [];
    const noDropLines = [];
    const sourceLines = [];
    const chargeLines = [];
    for (const it of view.loadout) {
      // #1432 — item-local charge disclosures belong below the import split.
      for (const a of it.affixes || []) {
        if (a.activation && Proj.chargeDetail(a)) chargeLines.push(`  ${it.slot} (${it.item}) — ${fmtAffix(a)}`);
      }
      for (const aug of it.augments || []) {
        const eff = affixList(aug.affixes, (s) => s);
        augLines.push(`  ${it.slot} (${it.item}) — ${aug.name}${eff ? `: ${eff}` : ""}`);
      }
      for (const cr of it.crafting || []) craftLines.push(`  ${it.slot} (${it.item}) — ${cr.label}`);
      // #262 — the projected entry carries the shared wording itself; the line
      // below the split is where a gearset can say it (the importable half must
      // stay a pure gear list).
      if (it.noDropSource) noDropLines.push(`  ${it.slot} (${it.item}) — ${it.noDropSource}`);
      // #773 — an item the sender described joins the same commentary block. The
      // importable half stays a pure gear list, so this is where a gearset can
      // say it at all, and it must: the recipient is importing numbers that never
      // came from the wiki.
      if (it.playerAuthored) noDropLines.push(`  ${it.slot} (${it.item}) — ${it.playerAuthored}`);
      // #866 — the commentary half is where a gearset can name a source at all.
      const src = itemSourceStr(it, "plain", (s) => s);
      if (src) sourceLines.push(`  ${it.slot} (${it.item}) — ${src}`);
    }
    // Augments are listed here as well as on the gear lines: DDOBuilder matches an
    // augment by scanning its own description text, and our affix vocabulary does
    // not always agree with that prose, so a placement can silently no-op. This
    // listing is what makes an unplaced augment recoverable by hand.
    if (augLines.length) {
      rl.push("#");
      say("Augments (also emitted above; re-enter by hand if one did not import)");
      augLines.forEach(say);
    }
    // Crafting NEVER appears above the split. As a brace entry it would consume a
    // real augment slot and produce a build that differs from the solved one while
    // reporting success.
    if (craftLines.length) {
      rl.push("#");
      say("Crafting (not importable — apply these by hand)");
      craftLines.forEach(say);
    }
    // #262 — commentary only, one physical line per item via say/gsInline. The
    // heading deliberately does not repeat the phrase: the per-item line IS the
    // one shared wording, printed exactly once per flagged item.
    if (noDropLines.length) {
      rl.push("#");
      say("Drop-source disclosure (per the DDO wiki)");
      noDropLines.forEach(say);
    }
    if (chargeLines.length) {
      rl.push("#");
      say("Charges per item");
      chargeLines.forEach(say);
    }
    // #866 — where each item comes from, as the Loadout card words it.
    if (sourceLines.length) {
      rl.push("#");
      say("Where each item comes from (per the DDO wiki)");
      sourceLines.forEach(say);
    }
    if (unmapped.length) {
      rl.push("#");
      say("Not importable — no DDOBuilderV2 file-grammar slot label");
      for (const it of unmapped) say(`  ${it.slot} (${it.item})`);
    }
    // #91 (U6/R10) — the Utility tier, commentary only, under the same
    // not-importable split as crafting: DDOBuilder has no grammar for an on/off
    // proc, so the recipient learns the effects here and applies nothing. The
    // canonical line leads; zero-count is that line alone; a report-less
    // snapshot (view.utility absent) emits no section at all.
    if (view.utility) {
      rl.push("#");
      say("Utility effects (not importable — informational)");
      say(`  ${view.utility.line}`);
      for (const e of view.utility.effects) {
        say(`  ${utilityEffectStr(e, (s) => s)}`);
      }
      // #332 — the ranked-but-uncounted disclosure reaches THIS export too. It is the
      // sixth surface, and the easiest to forget: the other five are text/JSON shares,
      // this one is a .gearset download (wired at web/wizard.js). "Never solve-visible
      // but share-invisible" counts it.
      if (view.utility.excludedLine) say(`  ${view.utility.excludedLine}`);
      for (const l of (view.utility.unsecuredLines || [])) say(`  not secured: ${l}`);   // #348
      if (view.utility.priceLine) say(`  ${view.utility.priceLine}`);                    // #348
    }
    if (view.sets.length) {
      rl.push("#");
      say("Set bonuses active");
      for (const s of view.sets) {
        const eff = affixList(s.affixes, (s2) => s2);
        say(`  ${s.set}${s.pieces ? ` (${s.pieces} pieces)` : ""}${eff ? `: ${eff}` : ""}`);
        // Indented under its set. A wildcard piece is unimportable by definition —
        // DDOBuilder has no grammar for a runtime set pick — so naming it here is
        // the only way the recipient learns to reproduce the set by hand.
        const mem = memberList(s.members, (s2) => s2);
        if (mem) say(`    Pieces: ${mem}`);
      }
    }
    return `${gear.join("\n")}\n\n${rl.join("\n")}\n`;
  }

  // ---- back-compat: the active set-bonus summary in the old string-affix shape ----

  function setBonusDetail(rec) {
    return Proj.satisfiedSetDetail((rec && rec.snapshot) || {}).map((s) => ({
      set: s.set, pieces: s.pieces, affixes: (s.affixes || []).map(fmtAffix).filter(Boolean),
    }));
  }

  const api = {
    toMarkdown, toCsv, toPrintHtml, toBBCode, toPortableJSON, toGearset,
    toReportJSON, reportIssueUrl, REPORT_ISSUE_URL, REPORT_TEMPLATE,
    setBonusDetail, csvSafe, csvRow, htmlEsc, bbEsc, mdEsc,
    constraintPairs, constraintLines, fmtAffix, cue, legendText,
    // #668 — exported so the coverage guard can compare the roster against the
    // projection bag structurally, rather than grepping this file for call sites.
    CHARACTER_NOTICES, noticeLines,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") window.LoadoutExport = api;
})();
