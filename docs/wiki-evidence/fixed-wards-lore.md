# Fixed wards and spell lore, December 2, 2026

The 172 receipts in `fixed_wards_lore.csv` restore 174 fixed placements. Each row identifies the observed source revision, exact linked item, ML, category, slot, raw position, and number of catalog copies. Petrifying War Bow and Legendary Petrifying War Bow each have two copies. On the reviewed .8 base, this layer alone rebuilt the entire ordered dataset byte-for-byte. The ML24 legacy Epic Cavalry Plate remains upstream because its raw Medium armor category differs from its independently sourced Heavy armor category.

Ordinary and Improved Demonic Shield, Stone Prison, Legendary Stone Prison, Boon of Undeath, Psychic Ward and Wind Through The Trees retain named presence. Hallowed is an Enhancement bonus to maximum HD turned. Cold Lore receipts print Ice Lore. The existing normalization supplies the canonical target.

## Corrected fixed grants

The separate `fixed_ghostly_void.csv` identifies the individual item revisions checked in Chrome for the 18 Enhanced Ghostly carriers (#1168). Each prints Enhanced Ghostly. The ordinary and enhanced tiers already supply one +5 Enhancement bonus each to Hide and Move Silently. The optimizer tracks tier presence and those two skill bonuses. Numerical incorporeality remains outside its model.

For #1169, the three item rows in [the Insightful Void Lore category](https://ddowiki.com/index.php?oldid=660731) explicitly cover Negative Energy and Poison. The wizard's Negative preset uses Void Lore and its Poison preset uses Poison Lore. Drow Priestess' Mantle (ML11), Legendary Drow Priestess' Mantle (ML35) and Orcus' Reign (ML35) supply 8%, 14% and 15% respectively to both targets. Each uses the existing Insight stacking rule independently on each target. Other Void Lore carriers require their own receipts.
