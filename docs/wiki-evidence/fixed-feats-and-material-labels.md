# Fixed item feats and material enchantments

Build 12032026.6 transfers 187 existing Boolean placements. The two CSVs record the Wiki path, printed label, catalog identity, ML, slot, position and copy count. Material rows record the rendered category revision or direct item revision. The category observations were restricted to fixed top-level enchantments. A material field or a damage-reduction bypass alone supplies no receipt.

The 32 feat item pages cover 38 copies. Kindred Pendant and Legendary Kindred Pendant print “Augment Summoning” with a tooltip granting the feat. Legendary Drow Captain’s Mask uses revision 730994. Elusive Target and First Blood retain their named presence.

The 147 material tuples cover 149 copies. All 16 Silver entries print “Silver , Alchemical” and restore the existing Silver Boolean. Divine Vengeance (645969) lists Cold Iron before the nested alignment and class branches. The four dagger receipts come directly from their item pages. Light and Darkness separately prints Mithral and Adamantine. Shadowstrike and Epic Shadowstrike each have two catalog copies.

Two verified Mithral labels remain in fallback. Epic Cavalry Plate (legacy) (level 24), revision 708443, appears in the Medium armor table and assembles as Heavy armor. Restored Elfcraft Breastplate, revision 708256, appears in the Light armor table and assembles as Medium armor. Removing their fallback rows lost those two grants during the parity check. Their identities and game behavior are retained pending separate review.

The ordered dataset matches build 12032026.5 byte for byte (SHA-256 c129d31597f3efd4e16ed411e62004f234bc49164bb52b091f67b15345128c2e). The serving fallback census moves from 3,509 to 3,322.
