# Maximum charge tier

On December 1, 2026 the coordinator read the rendered [Rune Arms category](https://ddowiki.com/page/Category:Rune_Arms) in internal Chrome. The [category revision 622595](https://ddowiki.com/index.php?title=Category:Rune_Arms&oldid=622595) identifies the category source. Its transcluded item data can change independently. The CSV in data/seed/compendium/rune_arm_charge_tiers.csv preserves the 128 explicit tier observations by linked item path and displayed minimum level. Acid Rune Arm also had an individual check at revision 682877, ML5 and tier III.

126 rows match the existing path, minimum level and tier. The last CSV column records the prior affix position for deterministic ordering. It comes from the catalog. Two Astral Projector rows show unknown minimum level; the historical Coronach row has no printed tier. These three retain their planner fields. Current Coronach is a distinct page with an explicit tier III.

Exact .3 and .4 builds produced identical ordered items.json bytes, SHA-256 c5e4de41cddf35ba671c3c1c01290a99b99f14f706405de6ae46aa8f199042c8, including 9,232 gear records.
