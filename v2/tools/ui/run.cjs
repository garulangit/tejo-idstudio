// Dari v2/. Hanya dialog OS diganti. Semua respons data berasal dari proses studio.py.
const { chromium } = require("playwright");
const { spawn } = require("node:child_process");
const { createInterface } = require("node:readline");
const fs = require("node:fs"),
  path = require("node:path"),
  os = require("node:os");

const assert = require("node:assert/strict");
const before = process.argv.includes("--before");
const out = process.env.TEJO_SHOTS;
const sizes = [
  [1366, 768, 1],
  [1093, 614, 1.25],
  [1920, 1080, 1],
  [1536, 864, 1.25],
];
async function run(browser, [width, height, deviceScaleFactor]) {
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "tejo-ui-"));
  const worker = spawn(process.env.TEJO_PYTHON || "python", ["studio.py"], {
    stdio: ["pipe", "pipe", "inherit"],
  });
  const pending = [],
    errors = [],
    timings = [];
  let recent, backup;
  const page = await browser.newPage({
    viewport: { width, height },
    deviceScaleFactor,
    locale: "id-ID",
  });
  page.setDefaultTimeout(40000);
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => d.accept());
  createInterface({ input: worker.stdout }).on("line", (line) =>
    pending.shift()(JSON.parse(line)),
  );
  await page.exposeFunction("invoke", async (op, a) => {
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
    const layout = await page.evaluate(() => [
      document.documentElement.scrollWidth,
      document.documentElement.scrollHeight,
    ]);
    if (!before) assert.deepEqual(layout, [width, height], name);
    if (out)
      await page.screenshot({
        path: path.join(
          out,
          (before ? "awal" : "baru") + "-" + width + "-" + name + ".png",
        ),
      });
    console.log(width, name, ...layout);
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
        !/^\/(index\.html|style\.css|dist\/ui\.js|brand\/[a-z-]+\.svg)$/.test(
          pathname,
        )
      )
        return route.abort();
      return route.fulfill({ path: path.resolve(pathname.slice(1)) });
    });
    await page.goto("http://127.0.0.1/index.html");
    await page.locator(".formats button").first().waitFor();
    await shot("proyek");
    await page.getByLabel("Nama proyek").fill("Koridor Malioboro");
    await page.getByRole("checkbox", { name: /latihan/i }).check();
    await click(/Buat proyek dan pilih folder/i);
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
    for (const size of sizes.filter(
      (s) => !process.env.WIDTH_TEST || s[0] === +process.env.WIDTH_TEST,
    ))
      await run(browser, size);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
