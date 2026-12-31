const assert = require("node:assert/strict");
const fs = require("node:fs");

module.exports = async ({ page, click, key, see, shot, timings }) => {
  const baseline = process.argv.includes("--baseline");
  await page.getByLabel("Nama proyek").fill("Uji Live View");
  await page.getByRole("checkbox", { name: /latihan/i }).check();
  await click(/Buat proyek dan pilih folder/i);
  await click("Impor master");
  await click(/Proses semua valid.*600/);
  await see("600 tersimpan");
  await click("Kembali ke kru");
  await click("Foto");
  if (baseline) await shot("sebelum-uji");
  else {
    await click("Uji simulator");
    await page.locator(".device output").waitFor();
    const metrics = await page.locator(".device output").innerText();
    assert.match(metrics, /\d+[.,]\d fps/);
    assert.match(metrics, /\d+[.,]\d KB/);
    assert.match(metrics, /SIMULATOR/);
    assert(
      !timings.some(([op]) => ["select", "capture", "connect"].includes(op)),
    );
    await shot("diagnostik");
    console.log("::notice::Panel " + metrics.replaceAll("\n", " "));
  }
  await page.locator("#search").fill("000001");
  await key("Enter");
  await page.getByAltText("Live View", { exact: true }).waitFor();
  // Hitung gambar yang selesai dimuat, bukan tick, panggilan IPC atau repaint.
  async function measure(label) {
    const { frames, ms } = await page.evaluate(async () => {
      const hits = [];
      const record = (event) => {
        if (
          event.target.matches?.('img[alt="Live View"]') &&
          event.target.naturalWidth > 0
        )
          hits.push(performance.now());
      };
      document.addEventListener("load", record, true);
      await new Promise((resolve) => setTimeout(resolve, 4000));
      document.removeEventListener("load", record, true);
      return { frames: hits.length, ms: hits.at(-1) - hits[0] };
    });
    const fps = ((frames - 1) * 1000) / ms;
    console.log(
      "::notice::" + label,
      frames,
      "frames",
      ms.toFixed(1),
      "ms",
      fps.toFixed(2),
      "fps",
    );
    assert(ms >= 3500 && fps >= (baseline ? 8 : 20));
    if (baseline) assert(fps < 10);
  }
  if (!baseline) await measure("Simulator → worker → UI");
  // Transport terkontrol yang sama untuk membandingkan renderer lintas versi.
  const samples = [1, 2].map((i) =>
    fs.readFileSync("sample/Photos/00000" + i + ".jpg", "base64"),
  );
  let i = 0;
  await page.exposeFunction("nextSample", () => ({ data: samples[i++ % 2] }));
  await page.evaluate(() => {
    window.tj.frame = window.nextSample;
  });
  await measure("Transport JPEG → UI");
};
