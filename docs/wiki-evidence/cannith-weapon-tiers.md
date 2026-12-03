# Cannith Challenge weapon tiers

The December 2 Pacific internal Chrome review covered all 80 individual weapon pages, including the 16 ML4 controls. The [receipt ledger](../../data/seed/compendium/cannith_weapon_tooltips.csv) preserves the exact path, ML, revision, stat, tooltip type and progression for all 100 admitted grants. The weapon Enhancement tooltip applies to attack and damage. The elemental resistances are passive Enhancement bonuses.

The raw text uses a Unicode arrow. The legacy resolver recognizes the ASCII arrow and previously retained the base weapon values. The reviewed shard uses the per-item receipts for these weapon fields. Each admitted final value is checked against the item’s own printed sequence, retaining the existing worn-item resolver, conditional-effect exclusions and crafting slots.

| Minimum level | Weapon enhancement, before → after | Elemental resistance, before → after | Sockets |
|---|---|---|---|
| 4 | 1 → 1 | 11 → 11 | None |
| 8 | 2 → 3 | 18 → 22 | Purple |
| 12 | 3 → 4 | 24 → 29 | Purple |
| 16 | 4 → 5 | 30 → 35 | Purple |
| 20 | 5 → 6 | 36 → 41, except the Earth longbow | Colorless, Purple |

**Open evidence question.** [Epic Elemental Longbow of Earth](https://ddowiki.com/page/Item:Epic_Elemental_Longbow_of_Earth), revision 630026, prints Acid Resistance +36 at base, +35 → +38 at tier 2 and +38 → +41 at tier 3. Its tooltip confirms the Enhancement type. The optimizer retains 36 until the inconsistent progression is resolved. Its independent weapon enhancement reaches +6.

[Peng’s original forum report, post 214](https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/post-426092), concerned Cannith items broadly. The follow-up source audit identified the weapon-tier discrepancy in [#1179](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1179).
