// Hanya transport disimulasikan. Data dan presensi menggunakan worker lokal.
const fs = require("node:fs");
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
  await click("Batal");
  await click("Lanjutkan");
  await see(/2 hadir/);
  console.log(
    "PASS transport uji, ISO, fokus, putus EVF, sambung ulang, satu shutter saat timeout",
  );
};
