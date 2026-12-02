# Armor Class in the named armor tables

The coordinator observed 605 rows in shared Chrome on December 2 UTC (December 1 Pacific). The AC column links to Armor Class. The table revisions identify the containing pages and the fingerprint receipts identify the rendered item rows at observation time. [Light armor, 412487](https://ddowiki.com/?oldid=412487) · [Medium armor, 412492](https://ddowiki.com/?oldid=412492) · [Heavy armor, 535846](https://ddowiki.com/?oldid=535846)

The independent SHA-256 receipts cover 63 groups. Within each armor type, group by the uppercase first character of the linked item path suffix. Serialize the exact escaped suffix, printed ML and decimal AC separated by vertical bars. Sort these strings lexicographically, join with newlines without a final newline, and hash the UTF-8 bytes. Each group of tuples reconstructed from catalog data must reproduce both the independently recorded count and full digest before it can supply a value.

All 605 printed rows reproduce the 63 fingerprints. The four groups requiring individual rows (Light C, Medium C, Medium L and Heavy C) contained 89 existing AC fields and seven printed zeroes. The pipeline restores 598 existing fields: 237 light, 178 medium and 183 heavy. The seven zeroes are retained only in the receipt.

Two items change armor weight in the pre-existing metadata overlay. Epic Cavalry Plate (legacy, level 24) appears in the medium table and emits as heavy. Restored Elfcraft Breastplate appears in the light table and emits as medium. Both match the exact item path, minimum level and printed AC. The affix lookup uses that identity across the three supported armor weights and leaves the separate weight metadata intact.
