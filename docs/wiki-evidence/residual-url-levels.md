# Review the eight remaining catalog minimum levels

The December 6 individual-page checks at 08:32 UTC and the existing Wiki metadata agree with the served minimum levels. The discrepancy is in the structural catalog before the metadata overlay. Reproduce it by selecting records with an explicit `url` in `data/seed/compendium/raw/gearplanner_items.json`, then joining their `name` to `items[].source_item` in `web/data/items.json`. Both served fields, `ml` and `minimum_level`, already equal the printed level.

| Catalog path | Raw ML | Printed and served ML | Individual receipt |
|---|---:|---:|---|
| `/page/Item:Bottled_Fear` | 1 | 5 | [revision 720460](https://ddowiki.com/?oldid=720460) |
| `/page/Item:Cloak_of_Night_(level_12)` | 1 | 12 | [revision 738689](https://ddowiki.com/?oldid=738689) |
| `/page/Item:Cloak_of_Night_(level_16)` | 1 | 16 | [revision 738685](https://ddowiki.com/?oldid=738685) |
| `/page/Item:Cloak_of_Night_(level_4)` | 1 | 4 | [revision 738686](https://ddowiki.com/?oldid=738686) |
| `/page/Item:Cloak_of_Night_(level_8)` | 1 | 8 | [revision 738688](https://ddowiki.com/?oldid=738688) |
| `/page/Item:Epic_Cloak_of_Night_(level_20)` | 1 | 20 | [revision 738687](https://ddowiki.com/?oldid=738687) |
| `/page/Item:Epic_Cloak_of_Night_(level_24)` | 1 | 24 | [revision 738690](https://ddowiki.com/?oldid=738690) |
| `/page/Item:Epic_Cloak_of_Night_(level_28)` | 1 | 28 | [revision 738691](https://ddowiki.com/?oldid=738691) |

Review the eight structural levels separately before transferring the remaining links. A correction should document the eight expected differences in the structural roster and verify byte equality of the served dataset. No change to player eligibility is required.

For the two December 6 redirected links already transferred, the historical requested URL is the export spelling. The individually observed canonical destination, current revision and typed metadata revision are bound to the source marker in `individual_url_checks.csv`. This applies only to the two enumerated paths.
