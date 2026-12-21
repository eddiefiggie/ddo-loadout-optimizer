# DDO Wiki field capture snapshot — December 20, 2026 PT

This evidence-only branch is not a release and does not change the optimizer, build stamp, workflows, gameplay scoring, or live catalog. Keeping source capture separate lets the next items be recorded while the deployed build is still being verified.

- **129 exact source fields** across 124 item identities in `bound-129-fields.jsonl`: item title, minimum level, slot/type, item revision, retained source line, UTF-8 digest and exact occurrence positions. The retained line and the migration receipt's source line were compared as UTF-8 bytes. On manual abilities, separately observed tooltip fields are listed separately; no type, activation, or number is extrapolated. This matches the source field, not the entire HTML page.
- **7,770 retained text lines** across 1,931 source packets for 1,379 matching item/revision identities were indexed from the five named sources in `capture-summary.json`. This is re-indexed evidence, not 1,379 newly migrated items. Another 105 source packets did not pass exact identity checks and were excluded.
- **642 of the projected 959 remaining fixed effects** have a same-item, same-revision retained source location after the queued 30 + 31 + 30 + optional 129 have all shipped; 317 have no matching packet in this index. No effect is marked migrated simply because a line exists for its item.
- **21 literal-field leads** are separated in `literal-field-match-leads.jsonl`. They still need field, context and owner review before they qualify. In particular, a label that matches a raw value but contradicts a more specific tooltip is not approval to migrate it. The other 621 same-revision leads did not pass this strict literal screen.

The optional 129-effect candidate and its predecessor each produced an identical full 9,232-record catalog (SHA-256 `81ca61a8fe06fe9818779ce91cd9b0223b486a6fb9ef513ee5f27e31591d99cc`). This snapshot is distinct from the production counter. No new browser requests were necessary for bulk indexing.

## Follow-up captures

The 317 placements are the **original worklist from five indexed tables**, not the number still unread. Use the [page-first queue](projected-page-capture-queue.jsonl) together with these receipts to avoid re-reading captured fields. None of the follow-up files changes live coverage.

| Evidence | What was recorded |
| --- | --- |
| [Reviewed literal leads](reviewed-field-leads.jsonl) and [archived tooltip conflicts](archived-tooltip-conflicts-and-shared-lines.jsonl) | Source text and interpretation are separate. Four headings disagree with their tooltip type. Two pairs of raw rows share one source line per pair; both identifiers remain intact. |
| [Bloody War Bow and level 12 Jeweled Cloak](bloody-war-bow-and-jeweled-cloak-12.jsonl) and [level 23/25 Jeweled Cloaks](jeweled-cloak-levels-23-and-25.jsonl) | Eleven target fields at the pinned revisions, with conditional acquisition and recharge wording preserved where visible. |
| [Recovered direct captures](recovered-direct-capture-fields.jsonl) | Eight existing fields found in earlier Wiki receipts outside the five-table index. The three absorption fields explicitly leave stacking type unknown. Leaves of the Forest stays a separate structural index witness. |
| [Cranium Cracker](cranium-cracker-current-revisions.jsonl) and [Legendary Cloak of Night](legendary-cloak-of-night-current-revisions.jsonl) | Eight exact fields at current revisions whose pins differ. Capture is complete for those fields; importing them requires a safe revision reconciliation. |
| [Vestments and Prison Break](recovered-vestments-and-prison-break.jsonl), [Karissa goggles](recovered-karissa-goggles-diversion.jsonl), and [seven earlier fields](recovered-seven-older-source-fields.jsonl) | Archived literal headings or lines and separate summaries where available. Unstated qualifiers and conflicts remain held. |
| [Apprentice and Necromantic robes](apprentices-and-necromantic-robes.jsonl), [Arcane Goggles and Righteous Bracers](recovered-arcane-goggles-and-righteous-bracers.jsonl), and [Fanged Gloves and Faedark Faerielights](fanged-gloves-and-faedark-faerielights.jsonl) | Captured fields and revision-specific receipts. Apprentice revision drift is recorded separately. |
| [Guardian’s Cloak and Kobold Admiral’s Uniform](guardians-cloak-and-kobold-admirals-uniform.jsonl) | Four direct Axeblock and Spearblock fields. No stacking rule inferred. |
| [Archived direct observation summaries](archived-direct-observation-summaries.jsonl) | Nine observations for follow-up, not verbatim source fields or byte matches. |
| [Prison Break levels 15 and 16](prison-break-levels-15-and-16.jsonl) | Two pinned Sundering fields and separate on-hit and passive tooltip lines. Unstated passive bonus type remains held. |
| [Arkat’s Cord and Axe of the Unseen Blow](arkats-cord-and-axe-of-the-unseen-blow.jsonl) | Four pinned fields. Vitality’s chain-end reward condition remains part of the source text. |
| [Calitomes’ Sash and Chieftain’s Spear](calitomes-sash-and-chieftains-spear.jsonl) | Two pinned sash fields and two current spear fields. The spear’s revision differs from the catalog pin and remains held. |
