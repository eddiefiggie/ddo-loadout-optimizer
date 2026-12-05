# Item acquisition sources

The project's item-page harvest stores a revision and ordered list of quest or acquisition labels per item in [wiki_item_meta.json](../../data/seed/compendium/wiki_item_meta.json). The harvest reads the item's location template through [wiki_item_meta.py](../../src/wiki_item_meta.py). Each revision can be inspected at `https://ddowiki.com/?oldid=<revid>`.

On build 12052026.1, 7,986 raw roster entries covering 7,836 distinct names had nonempty quest lists identical to the revisioned Wiki lists, including order. The metadata overlay already used the Wiki values. For this cohort the residual roster now carries only the owner marker `quest_source: wiki`. Both the production overlay and the catalog loader used without overlays read the actual list from the Wiki shard. The comparison script reports missing or changed Wiki values against the prior Wiki receipt. A returning raw value, unreadable Wiki list or conflicting Gear Planner ruling raises an error.

Twelve raw lists are outside this cohort. Ten Sharn grouping labels and the Fire Touch Heavy Mace tutorial name differ from their ruled Wiki locations. Sir Squilliam IV has an older crafting label alongside independently reviewed acquisition lineage. Another 224 rows did not have a raw quest field. These distinct cases remain under their existing rules.

This removes redundant source data. It does not retire an item identity, assign a new acquisition source to any item or change a quest selector. The raw roster still supplies ordering, row multiplicity and keys for partially sourced fields. Its 8,222 rows include 144 identical duplicate pairs and six dual-slot pairs; the excluded Leaves of the Forest index has no item infobox.

## Structural ownership and holds

8,205 roster records now obtain ML, native type and native slot together from the existing item-page metadata receipt. Another 1,393 physical URL fields (1,386 distinct roster keys) are supplied by the exact, revisioned category links in `fixed_category_memberships.csv`. The match requires the decoded item title, ML, type and slot. Identical duplicate rows retain their positions. No raw affix, eligibility rule, alias or alternate slot is reconstructed from the item name.

The following 17 rows retain the three raw structural fields:

* Bottled Fear (raw ML1, Wiki ML5); Cloak of Night levels 4, 8, 12 and 16 and Epic Cloak of Night levels 20, 24 and 28 (raw ML1, Wiki ML equal to each named level).
* Chains and Legendary Chains (Belt/waist versus Necklace/neck); Five Rings and Legendary Five Rings (Trinket versus Ring/finger); Shackles and Legendary Shackles (Boots/feet versus Bracers/wrist). The other copy of each item matches the infobox. Keep the alternate-slot evidence and both copies.
* Epic Cavalry Plate (legacy) (level 24), raw medium versus Wiki heavy armor; Restored Elfcraft Breastplate, raw light versus Wiki medium armor.
* Leaves of the Forest, the excluded family index.

The twelve original acquisition lists retained are Band of Diani ir'Wynarn, Brand of Kalok Shash, Fire Touch Heavy Mace, Gauntlet of the Iron Council, Ir'Kesslan's Most Prescient Lens, Key of Rhukaan Draal, Radiant Ring of Taer Valaestas, Sigil of Regalport, Sigil of the Triumvirate, Sir Squilliam IV, Esq., Stolen Signet of ir'Wynarn and The Zarash'ak Ward.

The structural overlay previously used Wiki values for the merged dataset. This change also supplies those fields from the Wiki for consumers that formerly read the raw structure, including the dual-slot prepass. The 1,393 URL fields had an active Gear Planner source in the served catalog. The raw roster still supplies its row identities, order, copies, 6,829 other URLs and residual payloads.

The revisioned [List of artifacts](https://ddowiki.com/?oldid=704408) matches all 101 catalog flags by exact item path and ML, including the six synthetic Dinosaur Bone accessory identities. The existing [artifact evidence](minor-artifact-capacity.md) records the actual roster. A catalog row marked for this owner must be listed; a filigree slot count by itself does not establish artifact status.

## Item revision links and quest pack ownership

A further 2,251 roster rows resolve their literal href from existing receipt CSVs by decoded title, native ML, type, slot and the same item revision as the metadata harvest. The independent item URL now supplies the served link. Another 3,525 rows resolve their raw catalog pack metadata from their Wiki-owned ordered quest list and the existing quest-to-pack mapping. Every listed quest must identify the same nonempty pack and carry a source explanation. The farming display already resolved packs separately. Neither migration establishes independent catalog ordering.

4,578 URLs remain, including 14 different-revision matches and ten lacking a matching item revision. The remaining 325 pack fields comprise ten matching through a held quest list, 285 differing labels, 26 incomplete mappings and four items without a direct quest. The structural and acquisition exceptions above remain intact.

### Independent roster refresh design

Capture a dated, paginated Wiki index by equipment category without seeding it from the local roster. Retain the category page, revision, continuation coverage, rendered item link, canonical page ID/title, redirect chain and item revision. Resolve identity from the item infobox with native ML, slot and type. Store observed equipment variants and alternate slots explicitly. Record exclusions such as family index pages and selectable variants separately.

Compare the discovered item population with the published catalog only after harvesting. Report both differences and hold unresolved identities. A single Wiki item can correspond to several published rows. Preserve established row order and repeat positions in a separately identified compatibility layer until there is independent support for changing them. Smoke-test discovery with the raw roster inaccessible and with a Wiki-only fixture absent from the old catalog. Require an incomplete paginated capture or ambiguous identity to fail before replacing a snapshot. Gate any cutover on stable IDs, links, saved selections, and complete ordered output parity.

### Offline index capture and compatibility comparison

Use the internal Chrome session for all acquisition. Start with a reviewed JSON array of literal, first-page equipment category URLs observed on the Wiki. Keep the category scope independent of catalog rows. In the category's rendered article run `scripts/browser/capture_equipment_index.js`, then export `captureEquipmentCategory()`. Follow the literal returned next link in normal Chrome. Install the snippet again after navigation. Preserve every segment including its literal URL, category ID, revision, visible total and member links. Recheck the first page at the end of a capture window for changes. A Wiki category revision alone does not freeze membership as linked items change. If a challenge, ambiguous pager, approximate total, redirect, missing item identity, or inconsistent count prevents certification, retain the capture as incomplete and keep the previous snapshot.

Open each distinct Item link from the captured member list in Chrome and export `captureEquipmentIdentity()`. Assemble a JSON object with `schema: 1`, a `pages` array and an `identities` object keyed by the observed member title. Item fields are canonical URL, title, page ID and item revision. Non-item members remain in the coverage count and are reported as exclusions. Redirected titles require a separate reviewed mapping before v1 will accept them. Preserve source captures with their UTC observation times. This index proves membership in its declared scope only. Infobox ML, slot and native type still require separate receipts.

Run `python scripts/equipment_index.py scope.json capture.json` offline. Write stdout to a temporary file, check the exit status, and compare/review it before replacing any prior index. To compare historical positions, pass `--compatibility published.json`, an ordered array of objects with the actual published ID and a reviewed Wiki page ID (or null). It reports each position, including alternate slots or repeats, and Wiki-only IDs separately. This comparison cannot add a discovery row. Neither command participates in the production dataset build.

### Socket extraction from rendered category tables

The MediaWiki member list supplies item links only. For sockets, use the equipment **table** in the same category article. First verify the header and the full item row visually. Match the literal item anchor to the index and confirm displayed type, slot where printed, and ML. In that row inspect the explicit socket column or the fixed top-level enchantment list. Record the exact socket label or icon's descriptive title, in visual order, once per distinct slot. Preserve repeated colors. Where one slot is represented by both an icon and text or repeated tooltip anchors, record the enclosing slot line once. Retain the category revision, row item href and printed labels with the observation. Record explicitly conditional, upgradeable, selectable, or pre-filled slots separately. An omitted column, empty cell, decorative icon, or missing label gives unknown socket count. Use the individual rendered item page if necessary. Only rows with explicit, unconditional and complete slot evidence may pass a later host migration.
