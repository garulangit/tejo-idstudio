// Hanya transport disimulasikan. Data dan presensi menggunakan worker lokal.
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const assert = require("node:assert/strict");
module.exports = async ({ page, button, click, key, see }) => {
  const jpeg = fs.readFileSync("sample/Photos/000001.jpg").toString("base64");
  // Data uji #000031 dibuat dalam flows.cjs.
  await page.evaluate((frame) => {
    const api = window.tj;
    const camera = (window.testCamera = {
      paths: [],
      shots: 0,
      break: false,
      iso: 72,
    });
    const settings = () => ({
      battery: 85,
      iso: camera.iso,
      options: [
        { code: 72, label: "100" },
        { code: 80, label: "200" },
      ],
    });
    api.detect = async () => ({
      data: { backend: "edsdk", model: "Perangkat uji" },
    });
    api.connect = async ({ backend }) => {
      camera.paths.push(backend);
      return { data: { result: "Perangkat uji", settings: settings() } };
    };
    api.frame = async () => {
      if (camera.break) {
        camera.break = false;
        return { error: "Uji putus [DISCONNECTED]" };
      }
      return { data: frame };
    };
    api.adjust = async ({ action, value }) => {
      if (action === "iso") camera.iso = value;
      return { data: settings() };
    };
    api.capture = async () => {
      camera.shots++;
      return { error: "Uji transfer gagal [TIMEOUT]" };
    };
  }, jpeg);
  await click("Foto");
  await click("Foto Manual");
  await click("Kamera Live");
  await see(/Perangkat uji terdeteksi/);
  await page.locator("#search").fill("000031");
  await key("Enter");
  await see(/Baterai 85%/);
  await page.getByLabel("ISO", { exact: true }).selectOption({ label: "200" });
  await click("Fokus sekarang");
  await page.evaluate(() => {
    window.testCamera.break = true;
  });
  await see(/Uji putus/);
  await page.waitForFunction(() => window.testCamera.paths.length === 2);
  await page.locator("#stage:focus").waitFor();
  await see("000031");
  assert.equal(await page.evaluate(() => window.testCamera.shots), 0);
  await key("Space");
  await see(/Uji transfer gagal/);
  await button("Sambungkan kamera").waitFor();
  const result = await page.evaluate(() => window.testCamera);
  assert.deepEqual(result, {
    paths: ["edsdk", "edsdk"],
    shots: 1,
    break: false,
    iso: 80,
  });
  // Pertahankan NIK yang sama. Pakai pesan worker tanpa perangkat fisik.
  const errors = JSON.parse(
    execFileSync(
      process.env.TEJO_PYTHON || "python",
      [
        "-c",
        'import json, camera; print(json.dumps([str(camera.problem(code)) for code in ("DISCONNECTED","CARD")]))',
      ],
      { encoding: "utf8" },
    ),
  );
  await page.evaluate(([lost, card]) => {
    const camera = window.testCamera;
    const api = window.tj;
    const connect = api.connect;
    api.connect = async (args) => {
      const response = await connect(args);
      if (camera.offline) return { error: lost };
      response.data.settings.battery = 5;
      return response;
    };
    api.capture = async () => {
      camera.shots++;
      return { error: camera.full ? card : lost };
    };
  }, errors);
  const reconnect = async () => {
    await click("Sambungkan kamera");
    await see(/Baterai 5%/);
    await page.locator("#stage:focus").waitFor();
    await see("000031");
  };
  await reconnect();
  await page.evaluate(() => {
    window.testCamera.offline = window.testCamera.break = true;
  });
  for (const n of [1, 2, 3]) await see(new RegExp("Mencoba ulang " + n + "/3"));
  await button("Sambungkan kamera").waitFor();
  await see(/Koneksi terputus.*DISCONNECTED/);
  const stalled = await page.evaluate(() => window.testCamera);
  assert.deepEqual(stalled.paths, Array(6).fill("edsdk"));
  assert.equal(stalled.shots, 1);
  assert.equal(await button("Hentikan percobaan").count(), 0);
  await page.evaluate(() => {
    window.testCamera.offline = false;
  });
  for (const [i, message] of errors.entries()) {
    await reconnect();
    await page.evaluate((full) => {
      window.testCamera.full = full;
    }, i === 1);
    await key("Space");
    await see(new RegExp(message.split(" [")[0]));
    await button("Sambungkan kamera").waitFor();
    // Tunggu lebih dari jeda sambungan ulang pertama (2 detik).
    await page.waitForTimeout(2300);
    const after = await page.evaluate(() => window.testCamera);
    assert.equal(after.shots, 2 + i);
    assert.equal(after.paths.length, 7 + i);
    assert.equal(await button(/Kandidat [0-9]/).count(), 0);
  }
  console.log(
    "::notice::PASS EVF terputus, 3 percobaan gagal, 0 jepret ulang. Timeout, putus transfer dan kartu masing-masing 1 perintah. Baterai 5% terlihat.",
  );
  await click("Batal");
  await click("Lanjutkan");
  await see(/2 hadir/);
  console.log(
    "PASS transport uji, ISO, fokus, putus EVF, sambung ulang, satu shutter saat timeout",
  );
};
