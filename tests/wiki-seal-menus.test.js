"use strict";
const assert = require("assert");
const { test } = require("./_harness");
const { solveEnv } = require("./parity/capture_golden");
const { buildModel } = require("../web/model");
const { solveLexicographic } = require("../web/solver");
const Store = require("../web/persist");

test("Wiki seal menus reach every family and both Fire offhands", async () => {
  const { dataset, highs } = await solveEnv();
  for (const [name, family, stat] of [
    ["Brimstone, the Heart of the Dracolich", "Fire", "Legendary Dust"],
    ["Palisade, the Ward of Karliath", "Fire", "Legendary Ash"],
    ["Clank, the Echo of Despair", "Mist", "Legendary Vacuum"],
    ["The Hydra's Heart", "Gloom", "Charisma"],
    ["Bauble of Draconic Resistance", "Undeath", "Charisma"],
  ]) {
    const host = dataset.items.find(v => v.variant_id === name);
    assert(host.seal_slots.some(s => s.seal_type === family));
    const query = { targets: [stat], mlCap: 36, includeArtifact: !!host.artifact, craftingRung: "everything" };
    const solve = async q => solveLexicographic(buildModel([host], q, [], [], [], dataset.seal), highs);
    const result = await solve(query);
    assert.strictEqual(result.status, "optimal", name);
    assert.strictEqual(result.sealPlaced.length, 1, name);
    const [choice] = result.sealPlaced;
    assert.strictEqual(choice.stat, stat);
    const key = dataset.seal.find(o => o.seal_type === family && o.stat === stat &&
      o.bonus_type === choice.bonus_type && o.value === choice.value).block_key;
    const blocked = { ...query, blocklist: [key] };
    const storage = new Map();
    const adapter = {getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v)};
    const saved = Store.serializeCharacter(name, {}, {query: blocked, result}, "11292026.28");
    assert(Store.saveCharacter(saved, adapter).ok);
    const reopened = Store.loadCharacter(name, adapter);
    assert.deepStrictEqual(reopened.snapshot.sealPlaced, saved.snapshot.sealPlaced);
    const next = await solve(reopened.query);
    assert.deepStrictEqual(reopened.query.blocklist, [key]);
    assert(next.sealPlaced.every(o => o.stat !== stat || o.bonus_type !== choice.bonus_type));
  }
});
