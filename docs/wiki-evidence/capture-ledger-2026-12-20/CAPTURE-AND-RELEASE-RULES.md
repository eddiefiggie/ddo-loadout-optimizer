# Catalog-first operating rules

## Record the source before implementing it

- Record the exact DDO Wiki field for the exact item, variant and revision. Preserve field order and every printed qualifier. Compare the recorded UTF-8 field byte for byte with the direct source capture; do not claim that the entire page was copied.
- Never infer missing values, types, activation, recipients, stacking or other mechanics. Keep the heading and tooltip separate when they disagree. Record the conflict or revision mismatch and move on to unrelated items.
- Reuse and verify existing revision-bound captures first. Group remaining visits by item page and variant to capture several explicit fields per visit, without exceeding access limits.
- Record verified evidence as it becomes available. Evidence-only records do not require optimizer changes, a production deploy, or a broad optimizer test run.

## Apply the right verification to the work

- Source-only releases require exact item/field Wiki verification and a byte-identical generated public catalog. Use the trusted focused release path when it qualifies; don't add a duplicate broad optimizer suite. Retain the normal independent review and verified deploy controls.
- If the served catalog bytes or scope change, do not classify the work as source-only. Keep unrelated optimizer behavior changes out of catalog migration. The narrow deployment-condition repair is separate and follows its normal gate.
- Report recorded evidence, queued migration and verified production separately. Count a deployment only when the deploy job ran successfully and the exact public build was independently verified.
