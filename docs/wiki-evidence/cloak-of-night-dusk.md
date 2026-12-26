# Cloak of Night • fixed Dusk receipts

Audit on December 26, 2026 for [#911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911), against signed main `a0738f402da5957b9d24e1ffe95d21879d157a7c`. These are retained individual item-page observations from the project's `items-20261018` harvest. No fresh page read is claimed.

| Exact Wiki item | Minimum level | Typed affix index | Raw row / affix index | Recorded grant |
| --- | ---: | ---: | --- | --- |
| [Cloak of Night (level 8), r722704](https://ddowiki.com/index.php?title=Item:Cloak_of_Night_%28level_8%29&oldid=722704) | 8 | 0 | 951 / 1 | Dusk, Bool, 1 |
| [Cloak of Night (level 12), r722705](https://ddowiki.com/index.php?title=Item:Cloak_of_Night_%28level_12%29&oldid=722705) | 12 | 0 | 948 / 1 | Dusk, Bool, 1 |

Both exact names appear in [item metadata](../../data/seed/compendium/wiki_item_meta.json) and [typed enchantments](../../data/seed/compendium/wiki_item_affixes.json) at matching revisions. Each metadata row says Cloak, Back items, The Night Revels. Each typed record contains exactly one Dusk presence and no unread flag. The [harvest mapper](../../src/wiki_enchantments.py) reads top-level enchantments, skips nested options and flags qualifying text on mapped calls. The [template audit](enchantment-template-defaults.md) records Concealment as a presence.

Indices above are zero-based. The typed index identifies the retained Wiki tuple. The raw index preserves export order after Invisibility Guard. Neither index establishes a printed line number. Invisibility Guard stays with the fallback on both variants. ML12 Deathblock remains under its [separate roster](defensive-effect-rosters.md). No other level or upgrade inherits these observations.

The [Dusk enchantment](https://ddowiki.com/page/Dusk_%28enchantment%29) is a worn effect. The [retained effect description](utility-worn-toggles.md) and [Miss chance ruling](ghost-touch-family.md) establish its existing 10% concealment treatment independently. These transfers supply only the Boolean presence. They add no magnitude, type or stacking rule.

## Evidence boundary

Of 370 residual placements across 337 items at the base, five matched a retained same-name item tuple by effect name, type and value after comparing the value as text. The other three remain held. [The Turmoil Within ML25](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-7668644810) has two Acid Resistance labels that conflict with the tooltips. [Legendary Wind Howler Bracers](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1301) has a separate qualifying damage discrepancy.

The comparison is a shortlist only. All 37 False Life placements remain unchanged. For the six Giant's Fist variants (raw 2803–2808), obtain independent rendered Dazing and Sundering tooltips at each level, including stacking type, recipient, trigger and DC bonus. For First Light (2594–2599), verify the absorption type and scope independently of the percentage label. A rank or label alone cannot establish those fields.
