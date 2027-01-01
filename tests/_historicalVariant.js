"use strict";
// Reproduce pre-suspension loadouts in component regressions only. Assert today's
// exact refusal before exercising the original grants. Never alter the live row.
const assert = require("node:assert/strict");
const {pinConflict} = require("../web/model");
module.exports = function historicalVariant(item) {
  assert.ok(item.source_pending?.length, item.variant_id);
  assert.equal(pinConflict(item, {mlCap:36, includeArtifact:true}), "Source verification pending");
  const {source_pending, ...previous} = item;
  return previous;
};
