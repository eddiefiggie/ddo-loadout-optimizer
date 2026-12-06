# Eight corrected Night Revels catalog minimum levels

On December 6 at 08:32 UTC, individual page checks confirmed the eight levels already exposed in the served dataset. Each structural row now resolves its fields from independent Wiki metadata and its URL from the individual page receipt.

| Catalog path | Previous raw ML | Printed and served ML | Individual receipt |
|---|---:|---:|---|
| `/page/Item:Bottled_Fear` | 1 | 5 | [revision 720460](https://ddowiki.com/?oldid=720460) |
| `/page/Item:Cloak_of_Night_(level_12)` | 1 | 12 | [revision 738689](https://ddowiki.com/?oldid=738689) |
| `/page/Item:Cloak_of_Night_(level_16)` | 1 | 16 | [revision 738685](https://ddowiki.com/?oldid=738685) |
| `/page/Item:Cloak_of_Night_(level_4)` | 1 | 4 | [revision 738686](https://ddowiki.com/?oldid=738686) |
| `/page/Item:Cloak_of_Night_(level_8)` | 1 | 8 | [revision 738688](https://ddowiki.com/?oldid=738688) |
| `/page/Item:Epic_Cloak_of_Night_(level_20)` | 1 | 20 | [revision 738687](https://ddowiki.com/?oldid=738687) |
| `/page/Item:Epic_Cloak_of_Night_(level_24)` | 1 | 24 | [revision 738690](https://ddowiki.com/?oldid=738690) |
| `/page/Item:Epic_Cloak_of_Night_(level_28)` | 1 | 28 | [revision 738691](https://ddowiki.com/?oldid=738691) |

The sole release dataset difference is the coverage counter `metadata.planner_coverage.harvest_meta.ml.changed`, from 8 to 0. It counts corrections still needed when the overlay runs. The serialized items and every other metadata field retain their exact bytes. The original roster SHA-256 is `6a747bef441f4ab8e3f9b3b87056cd768961bd22e271f5c9b41632cf51649a82`, and the corrected digest is `3e47f48401b17db470dc8abd4437f2606b90f79ea6a71bda1c40c6502520cd5c`. The regression check reverses only these eight changes at their exact positions and reproduces the original digest.

For the two December 6 redirected links already transferred, the historical requested URL is the export spelling. The individually observed canonical destination, current revision and typed metadata revision are bound to the source marker in `individual_url_checks.csv`. This applies only to the two enumerated paths.

## Final three structural records

The December 6 08:38 UTC individual-page check supports two exact equipment-category exceptions. Epic Cavalry Plate (legacy) (level 24) prints Heavy Armor, requires Medium Armor Proficiency, lists Mithral, and belongs to Medium armor. Restored Elfcraft Breastplate (ML23) prints Medium Armor, requires Light Armor Proficiency, lists Mithral, and belongs to Light armor. The restored input roster uses each page's equipment category. The metadata overlay continues to export each item's base armor type. [Epic Cavalry Plate revision 708443](https://ddowiki.com/?oldid=708443), [Restored Elfcraft Breastplate revision 708256](https://ddowiki.com/?oldid=708256)

Leaves of the Forest is an excluded family index. Its six item links lead to the level 15, 16, 17, 22, 23 and 24 variants. The index has no item infobox. The historical roster's ML1, Armor slot and Medium armor category are compatibility fields for this single excluded position. The generated dataset contains the individual variants and omits the index. [Leaves of the Forest revision 714483](https://ddowiki.com/?oldid=714483)
