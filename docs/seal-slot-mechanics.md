# Seal-Slot Crafting Mechanics — wiki-confirmed

**Date:** 2026-07-26 · **Authority:** the DDO Wiki (sourced via Claude-in-Chrome; plain `fetch` returns empty for ddowiki.com). Historical evidence (retained in Git before commit 1200d2b): `data/seed/compendium/raw/seal_mechanics.json`.

This is the source-of-truth for how the optimizer models the "Sealed in X" enchantments. It originally backed the Wiki-sourced pool in `data/seed/seal.json` under the project's strict-provenance contract.

## The mechanic

Each **"Sealed in X"** enchantment is a `Unique_enchantment` that carries a **single-pick choice-slot**. The wiki text is uniform across the family:

> "…It can have its power unsealed at the [table], **adding one effect. Attempting to add another will remove the original.**"

So the solver treats a seal slot as a gated **select-one**: the host may unseal exactly **one** option from its seal type's pool, mutually exclusive, feeding the same `(stat, bonus_type)` buckets as every other source (so bonus-type stacking holds). This is the identical primitive behind Nearly Complete and Viktranium slots — no new solver mechanic.

## The family (four members; Amber excluded)

| Seal | Gear domain | Unsealed at |
|---|---|---|
| Sealed in Undeath | clothing / jewelry | Ritual Table |
| Sealed in Fire | weapons | Ritual Table |
| Sealed in Gloom | equipment / accessories | Augmentation Altar |
| Sealed in Mist | weapons | Augmentation Altar |

The pool is keyed by **seal type** (each seal is one flat pool over its gear domain). **`Sealed in Amber` is not a member** — it is Ravenloft "The Vampire Hunters" quest content, not a stat-choice seal, and is deliberately excluded from `SEAL_TYPES`.

## The Sealed in Undeath pool (enumerated)

From the Ritual Table "Sealed in Undeath clothing / jewelry upgrades" section — unseal **one** of:

- an ability score (Strength / Constitution / Dexterity / Intelligence / Wisdom / Charisma) at **+15** (Enhancement),
- the same at **+7 Insightful**, or
- the same at **+3 Quality**.

18 options total. The bonus types were verified against `src.affix_parser.parse_line`: a bare `{{Stat|X|15}}` renders untyped → Enhancement; `|Insightful` and `|Quality` render those types. The Fire pool was harvested 2026-08-11 (`docs/wiki-evidence/sealed-in-fire.md`: six unique-enchantment procs, presence) and the Gloom / Mist pools 2026-08-15 (`docs/wiki-evidence/sealed-in-gloom-mist.md`: Gloom is Undeath-shaped — 18 ability options at the Augmentation Altar, bonus types wiki-stated in the tooltip layer; Mist is the same six procs as Fire). **All four pools are enumerated and solver-live.**

## Host sourcing and the reachability gap

Which items carry a seal comes from the **gear-planner dataset** (ddowiki-derived), not a per-item wiki crawl. Two representations must both be read: Undeath / Mist / Gloom appear in an item's `crafting[]` array; Fire / Amber appear in `affixes[]` as `{type:"Bool"}` markers.

The 9 Sealed-in-Undeath hosts are **Threats Old and New** raid jewelry/clothing (the Undying Age "Reflections" gear); they carry `quests: ["Threats Old and New"]`, which the planner import's `QUEST_MAP` did not cover, so they were skipped and appear in no wiki batch. The `undyingage` QUEST_MAP key closes that gap. See `data/seed/compendium/raw/seal_mechanics.json` for the host cross-check (no delta observed vs the gear-planner).

## Current production source (build 11292026.28)

On November 29, 2026 the coordinator inspected both station menus and all four enchantment pages in internal Chrome. The [Ritual Table](https://ddowiki.com/?oldid=640738) is available after Threats Old and New. Fire and Undeath cost 20 Barrier Fragments per selection. At the [Augmentation Altar](https://ddowiki.com/?oldid=683831) in Den of Vipers, Gloom and Mist cost 20 Hydra Scales. Choosing a replacement leaves the seal available for later changes.

The directly expanded tooltips confirm Enhancement +15, Insight +7 and Quality +3 for each ability on both ability menus. Each proc menu grants one conditional effect. The six effects are [Affirmation](https://ddowiki.com/?oldid=673232), [Ash](https://ddowiki.com/?oldid=673233), [Dust](https://ddowiki.com/?oldid=673234), [Ooze](https://ddowiki.com/?oldid=718250), [Salt](https://ddowiki.com/?oldid=673243) and [Vacuum](https://ddowiki.com/?oldid=718251). Vacuum applies to attacks by the weapon itself. Holding it offhand does not apply Vacuum to thrown attacks. The optimizer represents proc presence without adding persistent numerical stats.

The four menus now come from these station receipts. Option order and saved exclusion keys are preserved. Host markers remain a separate upstream item dependency. Current host counts are [Undeath: 9](https://ddowiki.com/?oldid=601291), [Fire: 64](https://ddowiki.com/?oldid=601290), [Gloom: 4](https://ddowiki.com/?oldid=626548) and [Mist: 18](https://ddowiki.com/?oldid=626547). Fire includes both ML33 offhands, [Brimstone](https://ddowiki.com/?oldid=691096) and [Palisade](https://ddowiki.com/?oldid=633870).

## Not applicable (recorded, not deferred)

- **Demogorgon raid upgrade** — the Terror of Demogorgon raid documents no seal/ritual/upgrade slot; its crafting is Catalyst (item-creation, sourced as named gear).
- **Essence Crafting** (the Cannith rename) — a universal craft-your-own system whose generic Enhancement affixes rarely beat named best-in-slot.
