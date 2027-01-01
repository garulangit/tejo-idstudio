// Dari v2/. Gunakan studio.py dengan dialog OS sintetis. Lihat live.cjs untuk transport pembanding.
const { chromium } = require("playwright");
const { spawn, execFileSync } = require("node:child_process");
const { createInterface } = require("node:readline");
const fs = require("node:fs"),
  path = require("node:path"),
  os = require("node:os");

const assert = require("node:assert/strict");
const before = process.argv.includes("--before");
const out = process.env.TEJO_SHOTS;
const baseline = process.argv.includes("--baseline");
const testAI = process.argv.includes("--ai");
const testLive = process.argv.includes("--live");
const testExport = process.argv.includes("--export");
const sizes = [
  [1366, 768, 1],
  [1093, 614, 1.25],
  [1920, 1080, 1],
  [1536, 864, 1.25],
  ...(!before
    ? [
        [1536, 864, 1],
        [2560, 1440, 1],
        [911, 512, 1.5],
      ]
    : []),
  ...(process.env.ALL_SCALES
    ? [
        [1229, 691, 1.25],
        [1024, 576, 1.5],
        [1280, 720, 1.5],
        [2048, 1152, 1.25],
        [1707, 960, 1.5],
      ]
    : []),
];
async function run(browser, [width, height, deviceScaleFactor]) {
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "tejo-ui-"));
  const worker = spawn(process.env.TEJO_PYTHON || "python", ["studio.py"], {
    stdio: ["pipe", "pipe", "inherit"],
  });
  const pending = [],
    errors = [],
    timings = [];
  let recent,
    backup,
    testDevice = false;
  const page = await browser.newPage({
    viewport: { width, height },
    deviceScaleFactor,
    locale: "id-ID",
    reducedMotion: "reduce",
  });
  page.setDefaultTimeout(40000);
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => d.accept());
  createInterface({ input: worker.stdout }).on("line", (line) =>
    pending.shift()(JSON.parse(line)),
  );
  await page.exposeFunction("invoke", async (op, a) => {
    if (
      (testAI || testExport || process.argv.includes("--editor")) &&
      op === "open"
    ) {
      recent ??= execFileSync(
        process.env.TEJO_PYTHON || "python",
        [
          "-c",
          "from " +
            (testAI ? "test_ai" : "test_export") +
            " import ui_project; import sys; print(ui_project(sys.argv[1]))",
          scratch,
        ],
        { encoding: "utf8" },
      ).trim();
      a.folder = recent;
    }
    if (testExport && op === "export") {
      a.folder = scratch;
      a.control = scratch;
    }
    if (testExport && op === "progress") {
      const f = path.join(scratch, "progress");
      return {
        data: fs.existsSync(f) ? Number(fs.readFileSync(f, "utf8")) : 0,
      };
    }
    if (op === "resume") {
      op = "open";
      a.folder = recent;
    }
    if (["create", "backup", "production", "restore"].includes(op))
      a.folder = scratch;
    if (op === "restore") a.source = path.join(scratch, backup);
    if (op === "inspect") {
      a.file = a.merge
        ? "sample/Merge-3.csv"
        : "sample/Dummy_600_Karyawan.xlsx";
      if (a.merge) a.folder = "sample";
    }
    if (["sheet", "reviewChanges"].includes(op))
      a.file = path.join(scratch, "Koreksi.xlsx");
    if (op === "manual") a.file = "sample/Photos/000002.jpg";
    if (op === "unwatch") op = "watch";
    const start = performance.now();
    const res = await new Promise((resolve) => {
      pending.push(resolve);
      worker.stdin.write(JSON.stringify({ op, a }) + "\n");
    });
    timings.push([op, start, performance.now()]);
    if (res.value?.root) recent = res.value.root;
    if (op === "backup") backup = res.value.result;
    if (testDevice && op === "info") {
      res.value.canon = true;
      res.value.edsdk = true;
      res.value.sdkVersion = "13.20.10";
      res.value.recent = {
        name: "Uji identitas",
        location: recent,
        sim: false,
        done: 0,
        left: 2,
      };
    }
    return {
      data: res.value ?? (res.error ? undefined : true),
      error: res.error,
    };
  });
  await page.addInitScript(
    (ops) => {
      window.tj = Object.fromEntries(
        ops.map((op) => [op, (a = {}) => window.invoke(op, a)]),
      );
      window.moves = { click: 0, focus: 0, keys: 0 };
      for (const [event, key] of [
        ["click", "click"],
        ["focusin", "focus"],
        ["keydown", "keys"],
      ])
        document.addEventListener(event, () => window.moves[key]++);
    },
    Object.keys(require("../../ops.json")),
  );
  const button = (name) =>
    page.getByRole("button", { name, exact: typeof name === "string" });
  const click = (name) => button(name).first().click();
  const see = (t) =>
    page
      .getByText(t, { exact: typeof t === "string" })
      .filter({ visible: true })
      .first()
      .waitFor();
  const key = (k) => page.keyboard.press(k);
  const shot = async (name) => {
    await page.waitForFunction(() =>
      [...document.images].every((i) => i.complete && i.naturalWidth > 0),
    );
    const original = await page.evaluate(
      () => document.documentElement.dataset.theme,
    );
    const toggle = () =>
      page.evaluate(() => document.querySelector(".themeButton").click());
    for (const theme of before
      ? ["awal"]
      : [original, original === "light" ? "dark" : "light"]) {
      if (!before && theme !== original) await toggle();
      const metrics = await page.evaluate(() => {
        const d = document.documentElement;
        return {
          scale: window.devicePixelRatio,
          width: d.scrollWidth,
          height: d.scrollHeight,
          theme: d.dataset.theme,
          bg: getComputedStyle(document.body).backgroundColor,
        };
      });
      if (!before) {
        assert.deepEqual(
          metrics,
          {
            scale: deviceScaleFactor,
            width,
            height,
            theme,
            bg: theme === "dark" ? "rgb(9, 9, 9)" : "rgb(245, 246, 247)",
          },
          name,
        );
      }
      const control = {
        kamera: ".actions .shutter",
        tinjau: ".actions .primary",
        ekspor: "dialog[open] .primary",
        "ekspor-pilihan": "dialog[open] .primary",
        diagnostik: ".device output",
      }[name];
      if (control && !before) {
        const visible = await page.locator(control).evaluate((node) => {
          const b = node.getBoundingClientRect();
          const center = document.elementFromPoint(
            b.x + b.width / 2,
            b.y + b.height / 2,
          );
          return (
            b.x >= 0 &&
            b.y >= 0 &&
            b.right <= innerWidth &&
            b.bottom <= innerHeight &&
            node.contains(center)
          );
        });
        assert(
          visible,
          [name, theme, width, deviceScaleFactor, control].join(" "),
        );
      }
      if (out)
        await page.screenshot({
          path: path.join(
            out,
            before
              ? "awal-" + width + "-" + name + ".png"
              : theme +
                  "-" +
                  width +
                  "-" +
                  deviceScaleFactor * 100 +
                  "-" +
                  name +
                  ".png",
          ),
        });
    }
    if (!before) await toggle();
    console.log(width, deviceScaleFactor, name);
  };
  let start;
  const begin = async () => {
    await page.evaluate(() => (window.moves = { click: 0, focus: 0, keys: 0 }));
    start = performance.now();
  };
  const end = async () => {
    const finish = performance.now();
    console.log(
      width,
      JSON.stringify({
        ...(await page.evaluate(() => window.moves)),
        total: Math.round(finish - start),
        worker: Math.round(
          timings
            .filter((t) => t[1] >= start)
            .reduce((n, t) => n + t[2] - t[1], 0),
        ),
        errors,
      }),
    );
  };
  try {
    await page.route("**/*", (route) => {
      const { origin, pathname } = new URL(route.request().url());
      if (
        origin !== "http://127.0.0.1" ||
        !/^\/(index\.html|theme\.js|style\.css|dist\/ui\.js|brand\/[a-z-]+\.svg)$/.test(
          pathname,
        )
      )
        return route.abort();
      return route.fulfill({ path: path.resolve(pathname.slice(1)) });
    });
    await page.goto("http://127.0.0.1/index.html");
    await page.locator(".formats button").first().waitFor();
    if (!before && !baseline)
      assert.equal(await page.title(), "Tejo Card Studio · 2.6.0");
    if (testAI) {
      await require("./ai.cjs")({ page, click, see, shot });
      assert.deepEqual(errors, []);
      return;
    }
    if (process.argv.includes("--editor")) {
      await click("Buka proyek");
      await page.locator("#search:focus").waitFor();
      await click("Template");
      const ready = async () => {
        await page.locator(".sheet img").waitFor();
        await see("Pratinjau renderer");
      };
      await ready();
      await shot("template");
      await click("ID Board");
      await ready();
      await shot("board");
      await click("UUID");
      await page.waitForFunction(
        () => document.querySelector(".viewport").scrollLeft > 0,
      );
      await shot("uuid");
      await click("ID Card");
      await ready();
      const box = page.locator(".layer.selected");
      const position = await box.boundingBox();
      await page.mouse.move(position.x + 20, position.y + 3);
      await page.mouse.down();
      await page.mouse.move(position.x + 20, position.y - 7, { steps: 4 });
      await page.mouse.up();
      assert((await box.boundingBox()).y < position.y);
      await click("Urungkan");
      await ready();
      await click("+ Teks isian");
      await page.getByLabel("Isi teks").fill("ID {nik}");
      await page.getByLabel("X mm", { exact: true }).fill("5");
      await click("Pratinjau");
      await ready();
      await shot("isian");
      await click("Simpan versi");
      await see(/Versi tersimpan/);
      await click("Terapkan");
      await see(/Tetap periksa penerapan/);
      await click("Lanjutkan");
      await see(/Pastikan crop dan UUID/);
      await click("Lanjutkan");
      await see(/Diterapkan/);
      assert.deepEqual(errors, []);
      return;
    }
    if (testLive) {
      await require("./live.cjs")({ page, click, key, see, shot, timings });
      assert.deepEqual(errors, []);
      return;
    }
    if (testExport) {
      await require("./export.cjs")({
        page,
        click,
        key,
        button,
        see,
        shot,
        assert,
        scratch,
      });
      assert.deepEqual(errors, []);
      return;
    }
    if (!before) {
      assert.equal(
        await page.evaluate(() => document.documentElement.dataset.theme),
        "dark",
      );
      await click("Gunakan tema terang");
      await page.reload();
      await page.locator(".formats button").first().waitFor();
      assert.equal(
        await page.evaluate(() => document.documentElement.dataset.theme),
        "light",
      );
      await click("Gunakan tema gelap");
    }
    await shot("proyek");
    await page.getByLabel("Nama proyek").fill("Koridor Malioboro");
    await page.getByRole("checkbox", { name: /latihan/i }).check();
    await click(/Buat proyek dan pilih folder/i);
    if (process.argv.includes("--identity")) {
      await page.locator("#title:focus").waitFor();
      await click("Tambah kru");
      await page.locator("#field0:focus").waitFor();
      for (const [i, field] of ["000007", "Rini", "Pramudi", "AMI"].entries())
        await page.locator("#field" + i).fill(field);
      await click("Simpan data");
      await see("000007");
      await see("Kru tersimpan");
      await click("Koreksi Massal");
      await click("Unduh Excel");
      // "Tersimpan <tanggal>" adalah status proyek, bukan bukti Excel selesai.
      await page
        .locator("footer")
        .getByText("Tersimpan", { exact: true })
        .waitFor();
      assert(timings.some(([op]) => op === "sheet"));
      const change = (value) =>
        execFileSync(process.env.TEJO_PYTHON || "python", [
          "-c",
          "import openpyxl,sys; p=sys.argv[1]; b=openpyxl.load_workbook(p); b.active['F2']=sys.argv[2]; b.save(p)",
          path.join(scratch, "Koreksi.xlsx"),
          value,
        ]);
      change("NIK salah");
      await click("Impor dan validasi");
      await see(/1 konflik/);
      await shot("konflik");
      change("000008");
      await click("Impor dan validasi");
      await see(/1 berubah/);
      await shot("koreksi");
      await click("Terapkan");
      await click("Lanjutkan");
      await see(/1 perubahan • Cadangan-/);
      await click("Riwayat Koreksi");
      await see("Urungkan satu");
      await shot("riwayat");
      await click("Urungkan satu");
      await click("Lanjutkan");
      await see(/1 perubahan • Cadangan-/);
      await button("Urungkan satu").waitFor({ state: "hidden" });
      await click("Kembali");
      await see("000007");
      assert.deepEqual(errors, []);
      return;
    }
    if (before) {
      await click("Muat data kru");
      await click(/Proses semua valid.*600/);
      await see(/Tersimpan/);
      await page.waitForFunction(() =>
        document
          .querySelector("button.primary:disabled")
          ?.innerText.includes("valid"),
      );
      await click("Kru");
      await see(/600 kru/);
      await shot("kru");
      await click("Studio");
      await click("Import");
      await click("Pilih daftar dan folder foto");
      await see(/3 baris/);
      await shot("merge");
      await click("Live View");
      await begin();
      await page.locator("#search").fill("000001");
      await key("Enter");
      await click("Sambungkan simulator");
      await page.getByAltText("Live View").waitFor();
      await key("Space");
      await page.getByAltText("ID Card").waitFor();
      await key("Enter");
      await page.locator("#search:focus").waitFor();
      await end();
      await page.locator("#search").fill("000002");
      await key("Enter");
      await click("Sambungkan simulator");
      await page.getByAltText("Live View").waitFor();
      await shot("kamera");
      await key("Space");
      await page.getByAltText("ID Card").waitFor();
      await shot("tinjau");
      await key("Enter");
      await click("Produksi");
      await see(/2 foto tersimpan/);
      await shot("produksi");
    } else
      await require("./flows.cjs")({
        page,
        click,
        key,
        button,
        see,
        shot,
        begin,
        end,
        assert,
        width,
        timings,
      });
    if (!before && width === 1093) {
      testDevice = true;
      await page.reload();
      await click("Lanjutkan proyek terakhir");
      await page.locator("#search:focus").waitFor();
      await require("./reconnect.cjs")({ page, button, click, key, see });
    }
    assert.deepEqual(errors, []);
  } catch (e) {
    if (out) await page.screenshot({ path: path.join(out, "error.png") });
    console.error(
      errors,
      (await page.locator("body").innerText()).slice(0, 600),
    );
    throw e;
  } finally {
    await page.close();
    worker.stdin.end();
    await new Promise((resolve) =>
      worker.exitCode !== null ? resolve() : worker.on("exit", resolve),
    );
    fs.rmSync(scratch, { recursive: true, force: true });
  }
}
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  });
  try {
    const selected = sizes.filter(
      (s) =>
        (!testLive ||
          !!process.env.WIDTH_TEST ||
          s[0] === 1366 ||
          (!baseline && [1093, 911].includes(s[0]))) &&
        (!process.env.WIDTH_TEST ||
          process.env.WIDTH_TEST.split(",").includes(String(s[0]))) &&
        (!process.env.SCALE_TEST || s[2] === +process.env.SCALE_TEST),
    );
    assert(selected.length > 0, "Tidak ada ukuran yang dipilih");
    for (const size of selected) await run(browser, size);
    if (!before && !baseline) {
      const scales = [...new Set(selected.map(([, , scale]) => scale * 100))];
      const mode = testLive ? "diagnostik" : testExport ? "ekspor" : "operator";
      console.log(
        "::notice::PASS tata letak",
        mode,
        selected.length,
        "ukuran, skala",
        scales.join("/"),
        "persen, 2 tema",
      );
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
