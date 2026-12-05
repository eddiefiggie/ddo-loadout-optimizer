# Item acquisition sources

The project's item-page harvest stores a revision and ordered list of quest or acquisition labels per item in [wiki_item_meta.json](../../data/seed/compendium/wiki_item_meta.json). The harvest reads the item's location template through [wiki_item_meta.py](../../src/wiki_item_meta.py). Each revision can be inspected at `https://ddowiki.com/?oldid=<revid>`.

On build 12052026.1, 7,986 raw roster entries covering 7,836 distinct names had nonempty quest lists identical to the revisioned Wiki lists, including order. The metadata overlay already used the Wiki values. For this cohort the residual roster now carries only the owner marker `quest_source: wiki`. Both the production overlay and the catalog loader used without overlays read the actual list from the Wiki shard. The comparison script reports missing or changed Wiki values against the prior Wiki receipt. A returning raw value, unreadable Wiki list or conflicting Gear Planner ruling raises an error.

Twelve raw lists are outside this cohort. Ten Sharn grouping labels and the Fire Touch Heavy Mace tutorial name differ from their ruled Wiki locations. Sir Squilliam IV has an older crafting label alongside independently reviewed acquisition lineage. Another 224 rows did not have a raw quest field. These distinct cases remain under their existing rules.

This removes redundant source data. It does not retire an item identity, assign a new acquisition source to any item or change a quest selector. The raw roster still supplies ordering, row multiplicity and keys for partially sourced fields. Its 8,222 rows include 144 identical duplicate pairs and six dual-slot pairs; the excluded Leaves of the Forest index has no item infobox.
