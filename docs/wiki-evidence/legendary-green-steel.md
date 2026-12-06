# Legendary Green Steel — hosts, tiers, and the aspect bonus that is out of scope

**Status: MODELLED (#194), tier-per-altar. The matched-tier aspect bonus is a
standing non-goal and is disclosed per result, not modelled.**

No ddowiki harvest was run for this. Every value here is structural — read from
the gear-planner dump the pipeline already treats as the single source of truth
for item affixes and crafting menus — or is the standing ruling #653 recorded from
its read of the `Legendary Green Steel items` page. What that read established and
what it did not is kept apart below, because the second half is the one a future
harvest would settle.

## The hosts are declared, not inferred

`data/seed/compendium/raw/gearplanner_items.json` carries 48 `Legendary Green
Steel *` records at ML 26. Each names its crafting menus in its own `crafting[]`:

| host class | count | `crafting[]` | marker stamped |
|---|---|---|---|
| accessory blank (Belt, Boots, Bracers, Cloak, Gloves, Goggles, Helm, Necklace) | 8 | `T1 (Equipment)`, `T2 (Equipment)`, `T3 (Equipment)` | `legendary_green_steel_tiers` (`item_class: accessory`) |
| weapon blank | 40 | `T1 (Weapon)`, `T2 (Weapon)`, `T3 (Weapon)` | `legendary_green_steel_tiers` (`item_class: weapon`) |

That is the same structural link `essence_slots` uses for the Gem of Many Facets:
the item says which menus it has. `src/planner_items.py` reads the label and
nothing else — no name match, no ML heuristic. The 47 heroic `Green Steel *`
blanks (ML 11–12) declare no tier label and receive no marker; heroic Green Steel
upgrades at the non-Legendary altars and has no menu in the catalog.

**Superseded 2026-09-04 (#687):** the weapon half no longer carries the legacy
`thunder_forged` key. Both blank classes now live in ONE container,
`legendary_green_steel`, keyed by `(item_class, tier)`, with one host marker
(`legendary_green_steel_tiers`, each slot naming its class), one solver loop, one
family key (`lgs`) and one persisted result key (`lgsPlaced`; saves carrying the
old `tfPlaced` / `gsPlaced` migrate on load). #653's finding stands unchanged:
the `T*(Weapon)` menus are Legendary Green Steel weapon recipes (every option
records a Legendary Altar as its station) and Thunder-Forged has no menu in the
catalog at all. The 42 `Thunder-Forged Alloy *` weapons declare no tier label
and cannot be stamped; `expects_stations` is the guard, whatever the pool is
called.

## One effect per altar

From #653's read of the page's own navigation ("Tier 1/2/3 Augment recipes
(Equipment / Weapon bonus effects)") and the station each option records: the
three menus are the three Legendary Altars — Invasion (T1), Subjugation (T2),
Devastation (T3) — and a blank takes **one** effect at **each**. The accessory
pool was modelled as a single pick over all three tiers until #194; that
under-credited every host by two effects. Both halves are now per-tier
single-pick, the shape the weapon half always had.

The pools themselves, read from `gearplanner_crafting.json`:

| pool | options | multi-affix | bonus types by tier |
|---|---|---|---|
| accessory (`legendary_green_steel`, `item_class: accessory`) | 81 | 24 | T1 Enhancement / Competence / Profane / Resistance / Untyped, T2 Insight, T3 Quality / Competence |
| weapon (`legendary_green_steel`, `item_class: weapon`) | 35 | 1 | T1 Enhancement / Equipment, T2 Insight / Quality, T3 Exceptional |

18 accessory options are the ability-skills umbrellas (`Charisma Skills +22
Competence`, …). They expand inside the option, never across the record list,
through the same `spell_focus` pass the Nearly Complete Skill menus use, and the
option is renamed to its engraved label (`Competence Charisma Skills`).

## Not modelled: the matched-tier aspect bonus

Green Steel's combinatorial half — the extra bonus a **matched** combination of
tier choices unlocks (the Dominion / Opposition / Ethereal / Material aspects,
and the dual- and triple-shard effects) — is not in the pools and is not
modelled. `AGENTS.md` lists the exhaustive Green Steel combinatorial space as a
non-goal: only the endgame-relevant subset ships, with niche configurations
disclosed as out of scope per result. That disclosure is the `LEGENDARY GREEN
STEEL` notice, which fires whenever a blank is equipped and states that a build
which also matches its aspects may be worth more than shown.

**What a future harvest would have to establish before this could change:** the
per-aspect effects with their bonus types and magnitudes, and the exact matching
rule (which tier choices count as "matched"). Nothing on disk states either, and
the pools carry no aspect option, so there is no value to infer from. Do not add
one by analogy.

## What is asserted at build time

- `tests/test_planner_items.py` — 8 + 40 hosts, all ML 26, all named `Legendary
  Green Steel *`, three tiers each; heroic blanks unmarked; a Thunder-Forged
  Alloy weapon unmarked.
- `tests/test_container_registry.py` — both containers reachable, 8 / 40 hosts,
  the accessory pool's expansion pass left its stamp.
- `build_dataset.py` — fails when either pool has options and no verified host.

## Wiki-owned ordinary weapon options (.32)

Each detailed table lists 36 weapon recipes. At a single altar, several recipes
grant identical ordinary effects. The picker preserves 25 choices per altar:
six spell powers, six damage triggers, six abilities, one MRR, five absorptions
and one healing amplification. Positive damage carries Good Aligned on the same
choice. The tier-three dual-focus bonus is a separate recipe condition.
[System](https://ddowiki.com/?oldid=668146) · [Tier 1](https://ddowiki.com/?oldid=698273) · [Tier 2](https://ddowiki.com/?oldid=698095) · [Tier 3](https://ddowiki.com/?oldid=697644)

The detailed recipes specify +12 Enhancement, +6 Insight and +2 Exceptional
ability bonuses. The individual ML26 weapon augment tooltips corroborate the
first two tiers where the overview differs. [Air CHA tier 1](https://ddowiki.com/?oldid=737374) · [Water STR tier 1](https://ddowiki.com/?oldid=737405) · [Air CHA tier 2](https://ddowiki.com/?oldid=737410) · [Water STR tier 2](https://ddowiki.com/?oldid=737441)

The 81 equipment choices and item declarations for the 40 weapon blanks still
depend on planner data. Conditional weapon damage retains its existing presence
representation. Option order, names, station and exclusion keys remain stable.

## Equipment Guards and Positive Autoheal (.36)

Each named Guard supplies presence. The equipment augment deals damage of its
own type on a chance when hit. The individual augment tooltips give 10d6, 14d6
and 15d6 at tiers one through three. Proc probability is unspecified. The
recipe carries the individual revision link for its element and tier.
[Earth tier one](https://ddowiki.com/?oldid=737271) ·
[Negative tier two](https://ddowiki.com/?oldid=737319) ·
[Earth tier three](https://ddowiki.com/?oldid=737349)

Positive Opposition pairs Undying (128/64/32 unconsciousness range) with
16/8/4 positive healing every ten seconds. Tier one specifies Enhancement.
The other two augment names and expanded tooltips disagree on type. The
optimizer retains the highest single healing amount across these three recipes.
Old priorities resolve to Positive Autoheal on the next solve. Old exclusions
retain the recorded recipe keys.
[Tier one](https://ddowiki.com/?oldid=737293) ·
[Tier two](https://ddowiki.com/?oldid=737329) ·
[Tier three](https://ddowiki.com/?oldid=737365)

## Material Dominion equipment recipe ownership (.37)

The equipment column of each tier table pairs Material Dominion with six foci.
Air, Earth, Fire, Water, Negative and Positive produce the electric, acid, fire,
cold, evil and good Guards respectively. Each individual augment revision
listed in the source module establishes the trigger, damage type and dice.
The three tier tables establish the altar sequence (Invasion, Subjugation,
Devastation). [Tier one](https://ddowiki.com/?oldid=698273) ·
[Tier two](https://ddowiki.com/?oldid=698095) · [Tier three](https://ddowiki.com/?oldid=697644)

Tier-three Good Guard retains the .36 station label, Subjugation, as legacy
metadata. This conflicts with the tier table’s Devastation altar. The retained
individual effect receipt does not resolve that station discrepancy.

The picker retains its pre-normalization order and stable tier/name
keys as application compatibility metadata. Its recipe records identify the
altar and effect. They do not contain an ingredient shopping list or an
individual insert ML. The retained receipts do not establish exact ingredient
quantities for these 18 recipes. The remaining equipment menus supply 21
choices per altar, 63 in total. The 75 Wiki weapon choices are separate.

## Tier-two and tier-three Opposition transfers (.38)

The six equipment Ethereal Opposition focus rows collapse into three saves:
Air and Fire give Reflex, Earth and Negative give Fortitude, and Water and
Positive give Will. Tier two grants +7 Insight and tier three +2 Quality.
Material Opposition gives resistance to electricity (Air), acid (Earth),
fire (Fire), or cold (Water). Tier two grants +25 Insight and tier three
+17 Competence. These are points. The two altars are Subjugation and
Devastation. The source module retains the existing picker order.
[Tier two, revision 698095](https://ddowiki.com/?oldid=698095) ·
[Tier three, revision 697644](https://ddowiki.com/?oldid=697644)

Fourteen single-stat Opposition options transfer. The retained summary gives first-tier magnitudes
but does not explicitly name the save or resistance bonus types. All 18
intensity options also stay planner-backed pending exact percentage-unit,
bonus-type and channel corroboration against the current flat-unit records
(including the Negative focus's Void channel). The same three tier tables independently support 18 Escalation choices. Material
pairs False Life (28/28/14 Profane/Insight/Quality) with Dexterity, Constitution,
or Strength skills. Ethereal pairs Wizardry (151/151/75, same types) with Charisma,
Wisdom or Intelligence skills. Skill bonuses are 22/11/6 Competence/Insight/Quality,
with UMD 6/3/1. The existing skill expansion retains Spellcraft for Intelligence.
The first two Negative Material Opposition recipes give blindness immunity with
+4 Insight against disease and fear immunity with +4 Insight against poison.
Tier-three Negative resistance and the three periodic-healing recipes remain
planner-backed. In total 34 choices transfer, leaving 29 across three raw menus.
[Tier one, revision 698273](https://ddowiki.com/?oldid=698273)

## Remaining confirmed equipment choices (.39)

On November 29, 2026 the coordinator inspected the public tier tables and their
linked equipment augment pages in internal Chrome. The numbers below identify
the observed revisions. Opening historical revisions separately required login.
The station is Invasion, Subjugation or Devastation for tiers 1, 2 and 3 respectively.
The inserts list ML26. The host retains its existing level requirement.

| Equipment focus | Critical damage channel | Tier 1 revision | Tier 2 revision | Tier 3 revision |
|---|---|---:|---:|---:|
| Air | Electric | 737264 | 737300 | 737336 |
| Earth | Acid | 737270 | 737306 | 737342 |
| Fire | Fire | 737276 | 737312 | 737348 |
| Water | Cold | 737294 | 737330 | 737366 |
| Negative | Negative Energy and Poison (one Void Intensity priority) | 737282 | 737318 | 737354 |
| Positive | Positive | 737288 | 737324 | 737360 |

The 18 recipes grant 20% Enhancement, 10% Insight or 5% Quality spell critical
damage. On .38 a pinned belt scored 35 across the three tiers and printed the
three amounts without percent signs (#1077). The wizard already assigns both
Negative and Poison to Void Intensity. The corrected unit preserves their shared
score and the stable recipe identities.

Tier-one +13 Resistance saves are Reflex (Air 737268, Fire 737280), Fortitude
(Earth 737274, Negative 737286) and Will (Water 737298, Positive 737292).
Tier-one +50 Enhancement resistances are Electric 737269, Acid 737275,
Fire 737281 and Cold 737299. Positive Opposition 737293 grants +128 Enhancement
unconsciousness range and 16 positive autohealing every ten seconds. Its old
exclusion key and display detail are retained. The two higher-tier Autoheal
type disputes and tier-three Negative resistance type dispute remain open.

[Current Tier 1 table and linked item pages](https://ddowiki.com/page/Legendary_Green_Steel_items/Tier_1) ·
[Current Tier 2 table](https://ddowiki.com/page/Legendary_Green_Steel_items/Tier_2) ·
[Current Tier 3 table](https://ddowiki.com/page/Legendary_Green_Steel_items/Tier_3)

## Inactive Active-slot vocabulary

The [Active table, revision 696751](https://ddowiki.com/?oldid=696751) confirms all 40 names and charge counts. Thirty-eight rows can be retired while preserving their historical registry spellings. The registry reconstructs these strings only. It supplies no active slot, cast, acquisition, rank priority or solver option. The Battering Spellcraft and Lifeshielding Sigils each have three charges in both sources. Their existing registry labels separately say Rank 2. Three charges and a recharge of three do not establish the rank. Both raw rows remain pending an explicit rank receipt.

A native pinned Legendary Green Steel Belt at ML34 scores Positive Autoheal 8 at tier two and 4 at tier three. Undying supplies +64 Insight and +32 Quality unconsciousness range, respectively. The [tier two](https://ddowiki.com/?oldid=698095) and [tier three](https://ddowiki.com/?oldid=697644) tables label the healing Insightful and Quality, but the expanded individual tooltips cited above say Enhancement. The current solver puts the three periodic healing grants into the same bucket. [Prior investigation #1073](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1073)

The tier-three Deathblock choice currently grants Deathblock presence and +25 Enhancement Negative Resistance. On the same pinned belt with an independent +30 Enhancement Negative Resistance, the native result is 30. The tier table calls the +25 Competence, which would yield 55 under different-type stacking. The existing evidence ledger flags a source dispute. A direct expanded tooltip for the named equipment augment is needed to adjudicate it. All three equipment choices remain under their existing owner.

## Blank eligibility and exported tier order

The December 6 direct Chrome observation of the [blank table, revision 668146](https://ddowiki.com/?oldid=668146) identified 40 weapon and eight accessory item paths, all ML26. The local receipt table pairs each observed domain with the item metadata type and wearable slot. The two catalog positions for Legendary Green Steel Longbow share one receipt. The three exported labels follow the printed tier order. Players can insert the augments in any order. The weapon Active slot and equipment Fangs belong to the broader system and are outside these three declarations.
