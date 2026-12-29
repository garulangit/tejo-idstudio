const { test } = require("node:test"),
  assert = require("node:assert/strict"),
  fs = require("node:fs"),
  path = require("node:path"),
  os = require("node:os");
const { readRecent } = require("../../recent.cjs");
test("Baca proyek terakhir 2.0 sekali, pertahankan file lama dan utamakan pilihan baru", (t) => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), "tejo-"));
  t.after(() => fs.rmSync(base, { recursive: true, force: true }));
  const old = path.join(base, "TJ ID Studio"),
    current = path.join(base, "Tejo Card Studio");
  for (const d of [old, current]) fs.mkdirSync(d);
  const write = (dir, name) =>
    fs.writeFileSync(
      path.join(dir, "last.json"),
      JSON.stringify({
        root: path.join(base, name),
        summary: { name, sim: true },
      }),
    );
  write(old, "TJ-01");
  const original = fs.readFileSync(path.join(old, "last.json"));
  assert.equal(readRecent(current, base).root, path.join(base, "TJ-01"));
  write(current, "TJ-02");
  assert.equal(readRecent(current, base).root, path.join(base, "TJ-02"));
  assert.deepEqual(fs.readFileSync(path.join(old, "last.json")), original);
});
