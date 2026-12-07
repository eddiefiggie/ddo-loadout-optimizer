# Acquisition filters in the Gear Pool

The filters use positive item and recipe evidence. The retained gear metadata has a single quest field and can omit alternative turn-ins. Gear joins the exact Wiki variant to its emitted source and checks the source against the reviewed raid or seasonal program. A known alternative acquisition or crafting lineage prevents that join. The catalog can still omit an undocumented alternative. Unreviewed records stay eligible. An augment with multiple acquisition routes is excluded only when every recorded route belongs to a selected category. An unknown route keeps it eligible.

| Reviewed scope | Evidence |
|---|---|
| Raid drop sites | The coordinator verified all 42 exact titles in the [DDO Wiki raid category](https://ddowiki.com/page/Category:Raids) on November 28. Replacing the 16-title recipe-derived roster increases the built raid census from 393 to 794: 396 additional gear records and five augments. No previously classified record drops out. The emitted gear sources include 39 category titles; The Shroud, The Codex and the Shroud, and The Lord of Blades have no exact gear-source match. No spelling alias is assumed. |
| Terror of the Demon Lords end-chest items | [Live raid and item-page harvest](lamannia-preview-demon-lords-raid.md), matched against the exact item’s harvested quest and emitted source. [Raid page](https://ddowiki.com/page/Terror_of_the_Demon_Lords) |
| Named originals and Cauldron of Cadence set augment recipes | [Wiki table and recipe transcription](augment-sets.md). The original item and its raid must match. The 21 set augment recipes require raid ingredients. [Wiki table](https://ddowiki.com/page/Augment_Slot/Set_Augment) |
| Den of Vipers seal hosts and altar options | The item page must identify the raid and the host must carry a Gloom or Mist slot. Both menus require an altar inside the raid. [Retained Wiki observations](sealed-in-gloom-mist.md) · [Augmentation Altar](https://ddowiki.com/page/Augmentation_Altar) |
| Raid-dependent craft choices | The Nov 28 Wiki review confirmed the [Ritual Table](https://ddowiki.com/page/Ritual_Table) is accessible after completing Threats Old and New. Fire and Undeath choices require this table. Gloom and Mist require the Den of Vipers altar. The [Wicked Woeful accessory recipes](https://ddowiki.com/page/Viktranium_Experiment_crafting) require 50 raid-only Legendary Bleak Mementos. Ordinary Woeful and Wicked Miserable recipes remain eligible. Legendary Cataclysmic weapons and shields require 25 Mementos; the join checks the item page's crafting source, slot and minimum level as well as the exact Legendary Cataclysmic output family. |
| Explicit seasonal gear sources | Exact item revision and source agreement for Treasure of Crystal Cove, Anniversary Party, Mimic Hunt, Snowpeaks Festival and Festivult. Night Revels can also be established by the retained `item_ml_corrections.json` item-page reading of Joe Candymaker and the Night Revels recipe. Generic Special event items require an individual ruling. The Admiral of Bling qualifies through its [own Crystal Cove hat recipe](no-drop-source.md). |
| Night Revels Spectral Great Axe, Great Crossbow and Warhammer at ML32 and ML36 | [Six exact item pages reviewed for the catalog supplement](u81-4-u82-unstated-changes.md) · [Night Revels](https://ddowiki.com/page/The_Night_Revels) |
| Named augment drops and event recipes | [Item-page locations harvest](augment-locations.md). Each listed raid must match a reviewed raid title. Event sources use the existing Wiki source taxonomy or the item's explicit festival recipe. The six Festive ability diamonds are deliberately available under the event filter. [Example item](https://ddowiki.com/page/Item:Diamond_of_Festive_Constitution_%2B2) |

Each filter also applies in owned mode. A conflicting pin is ineligible for this solve. The wizard retains the pin so turning the filter off restores it. Other block, ownership and equip rules still apply. Crafted options without a reviewed acquisition restriction stay available.

### Independent catalog source coverage audit (November 28)

The independent 657-variant catalog audit recorded acquisition labels for comparison. The audit is a coverage check, not a character-loadout policy. The built catalog has 139 Night Revels, 234 Crystal Cove, 115 Anniversary Party, 21 Mimic Hunt, four Snowpeaks, one Festivult, 108 Timeline Fragment Exchange and eight non-Festive augment records in these groups. The event filter covers these 630 records plus two of the 24 generic Special event records. The six Festive ability diamonds fall outside that audit and remain explicit exceptions.

* The coordinator checked the November 2 revision of the [Night Revels reward tables](https://ddowiki.com/page/The_Night_Revels) on November 28. The family, level and emitted source identify all 139 outputs. Higher tiers consume the preceding event reward and event-earned ingredients. An item shard with an empty quest field previously missed 125 outputs. The three previously missed rubies (Ghostbane, Endless Night and Vampire Slayer) each have a Joe Candymaker recipe plus a legacy Mabar festival drop. A regular or unclassified third route still keeps an augment eligible.
* The 108 exchange variants match twelve families at nine levels. Their individual Wiki item source is Timeline Fragment Exchange. Time Flies awards the fragments during the anniversary event, and the exchange on Anniversary Island sells these exact level variants. The publisher identifies both the time-limited access and the full menu. [DDO Time Flies guide](https://www.ddo.com/guides/ddo-time-flies) · [Wiki exchange](https://ddowiki.com/page/Timeline_Fragment_Exchange)
* Mimic Hunt is a former event. The filter identifies its 21 rewards by their recorded exclusive origin. It does not promise current vendor availability. The generic Special event label alone is insufficient. The Admiral of Bling has a Crystal Cove hat recipe and the uncraftable Green Steel Greatclub is explicitly a Festivult reward. For Green Steel Light Hammer the retained ruling establishes a seasonal route without resolving alternative crafting. The other 21 generic entries have retired or unavailable-source rulings. [Item-level review](no-drop-source.md)
* Eon, the Poisoned Reign (one-off Year of the Dragon), Rod of Teleport (Anniversary Card Collection) and Snowball (former Risia Ice Games) each have a historical source label. Their current routes remain unresolved here. These three and the 22 generic entries above stay eligible under this filter.

All 24 generated fixed upgrade states require their base item. Resolving the explicit `upgraded_from.item` reference adds 24 raid-restricted states to the 794 independently classified records (818 catalog records total). The build contains no active crafted-twin pairs or duplicate source-item IDs. Separate items with a crafting predecessor retain their own acquisition rulings.

### Night Revels item-source coverage (.16)

Joe Candymaker's [reward table, revision 727404](https://ddowiki.com/?oldid=727404),
verified in Chrome, establishes the event label for 132 retained item names
(141 planner rows, including nine pairs of Spectral Longbows). The seven
ML4–28 Cloaks now take their label from the same metadata as the other tiers.
Bottled Fear keeps its separate item-page correction. The ML32/36 Spectral
Great Axes, Great Crossbows and Warhammers remain six separate supplement
records. Together these paths still yield 139 event-labeled catalog entries.

The 14 tiered families start at ML4, with upgrades every four levels through
36. The two Astral Projectors are separately listed direct rewards. The
[Pumpkin Head](https://ddowiki.com/?oldid=726247) and
[Skull Head](https://ddowiki.com/?oldid=720702) item pages confirm both
ML5 rewards. The retained Wraps titles resolve to the event items at
[ML20](https://ddowiki.com/?oldid=722806), [ML28](https://ddowiki.com/?oldid=722811),
[ML32](https://ddowiki.com/?oldid=722810) and [ML36](https://ddowiki.com/?oldid=722740).
Only event labels are transcribed here. The table's ML28/36 Spectral Longbow
columns do not establish reliable ingredient quantities.

### Residual acquisition and minimum levels (.17)

The eight remaining minimum-level fields use the catalog's existing ML1
convention for the [no-minimum-level category members](no-minimum-level-census.tsv).
The [Bottled Fear item](https://ddowiki.com/?oldid=720460) confirms Joe
Candymaker and ML5. Its event source is now in the item metadata.

The 28 individual blade pages listed by exact name and revision in
`reviewed_empty_blade_locations` have empty Location fields. Flame Blade and
Thorn Blade describe spell creation. Mindcleaver and Shadowblade describe
manifestations that dissipate on unequip. This receipt owns only the empty
direct-quest field and supplies no no-drop ruling or class restriction.

Three Location fields directly identify an Epic crafting predecessor:
[Diabolist's Ring](https://ddowiki.com/?oldid=708307),
[Infested Chainmail](https://ddowiki.com/?oldid=731015) and
[Sir Squilliam IV, Esq.](https://ddowiki.com/?oldid=659345). The Squilliam
predecessor is III. The source revisions in the lineage shard apply to
Location only. All three resolve against existing catalog identities.
[Sun Flask](https://ddowiki.com/?oldid=727162) has event, store and Daily Dice
routes. Its quest field remains pending since a single event label would
misrepresent its acquisition.

### Dinosaur Bone Runearm — December 1, 2026 (#1135)

Jeronimo reported a second spelling in the wizard’s pin picker. Direct inspection of the [item](https://ddowiki.com/page/Item:Dinosaur_Bone_Runearm) lists the Mountain Keeper and end chests in [Skeletons in the Closet](https://ddowiki.com/page/Skeletons_in_the_Closet), an endgame raid. The native ML31 item already carries the raid route, charge tier, imbue, spell, two augment sockets and four typed insert slots. The space-separated crafting layout had produced a second item with no location. The pool now uses the native identity. Existing selections and inventory imports accept the former spelling. [Jeronimo’s forum post #426](https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/post-465260)

The ten other synthetic blanks comprise six accessories, Helmet, Cloak, Armor and Weapon. The accessory and named armor-slot identities already suppress exact-name native records; generic Armor and Weapon represent multiple bodies. The retained item metadata lists The Isle of Dread for the six accessories. For Cloak (651328) and Helmet (629497) it lists Skeletons in the Closet. The metadata parser reads the quest parameter alone. Follow-up #1137 checked both complete Location fields on December 1. The [Cloak, revision 651328](https://ddowiki.com/?oldid=651328) and [Helmet, revision 629497](https://ddowiki.com/?oldid=629497) each list only Mountain Keeper and end chests within Skeletons in the Closet. Both blank bodies now carry that quest into farming and the standard raid classifier.

### Dinosaur Bone Armor and Warblade recipes (#1256)

Elwedta reported these armor results in [forum post 446](https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/post-466503). Both chests in [Skeletons in the Closet, revision 716006](https://ddowiki.com/?oldid=716006) supply the nonweapon Dinosaur blanks. The ML31 armor family has six matching item receipts: [Docent](https://ddowiki.com/?oldid=675443), [Mail](https://ddowiki.com/?oldid=629508), [Outfit](https://ddowiki.com/?oldid=629513), [Robe](https://ddowiki.com/?oldid=629519), [Plate Armor](https://ddowiki.com/?oldid=629532) and [Scale Plate](https://ddowiki.com/?oldid=629533). The synthetic armor host keeps its existing ID and crafting layout.

The six ML33 armor recipes require the original armor, 120 Barrier Fragments and a Sigil of the Warblade. The sword recipe also requires the sigil. The exact item revisions are recorded in WARBLADE_SIGIL_RECIPES. The [sigil](https://ddowiki.com/?oldid=708124) comes exclusively from the warded chest in [Threats Old and New](https://ddowiki.com/?oldid=716267). The item records preserve the Ritual Table as their crafting station.
