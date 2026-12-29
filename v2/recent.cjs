const fs = require("node:fs"),
  path = require("node:path");
function readRecent(userData, appData) {
  // Produk 2.0 menyimpan preferensi terpisah dari folder proyek.
  for (const dir of [
    userData,
    path.join(appData, "TJ ID Studio"),
    path.join(appData, "tj-id-studio"),
  ]) {
    try {
      const entry = JSON.parse(
        fs.readFileSync(path.join(dir, "last.json"), "utf8"),
      );
      if (
        entry.summary?.name &&
        typeof entry.root === "string" &&
        path.isAbsolute(entry.root)
      )
        return entry;
    } catch (e) {
      if (e.code !== "ENOENT" && !(e instanceof SyntaxError)) throw e;
    }
  }
}
module.exports = { readRecent };
