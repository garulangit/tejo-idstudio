import { test, expect } from "@playwright/test";
import { mkdtempSync, existsSync, realpathSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve, join } from "node:path";
import { spawn } from "node:child_process";
import { once } from "node:events";
const root = resolve("..");
const venv = join(
  root,
  process.platform === "win32"
    ? ".venv/Scripts/python.exe"
    : ".venv/bin/python",
);
test("Alur operator lokal, pemulihan dan tema", async ({ page }, testInfo) => {
  test.setTimeout(300000); // Alur lengkap, dua persetujuan dan empat ukuran viewport.
  const data = realpathSync.native(mkdtempSync(join(tmpdir(), "tj-e2e-")));
  const child = spawn(
    existsSync(venv) ? venv : "python",
    ["app/main.py", "--headless", "--data", data],
    { cwd: root, stdio: ["ignore", "pipe", "inherit"] },
  );
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route("**/*", (route) =>
    new URL(route.request().url()).hostname === "127.0.0.1"
      ? route.continue()
      : route.abort(),
  );
  page.on("dialog", (d) => d.accept());
  let operation = "Startup";
  const button = (name: string) => {
    operation = name;
    return page.getByRole("button", { name, exact: true });
  };
  const shot = async (name: string) => {
    operation = name;
    await page.screenshot({
      path: testInfo.outputPath(name + ".png"),
      fullPage: name !== "04-bukti",
    });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
  };
  try {
    const [line] = await Promise.race([
      once(child.stdout, "data"),
      once(child, "exit").then(() => {
        throw Error("Gagal memulai backend");
      }),
    ]);
    await page.setViewportSize({ width: 1366, height: 768 });
    await page.goto(line.toString().trim());
    await expect(page.getByText(data)).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await shot("01-awal");
    await button("Buka studio").click();
    await button("Karyawan").click();
    await page
      .locator("#xlsx")
      .setInputFiles(join(root, "sample-data/Dummy_600_Karyawan.xlsx"));
    await expect(page.getByText(/600 valid/)).toBeVisible();
    await button("Impor baris valid").click();
    await expect(page.getByText("600 karyawan", { exact: true })).toBeVisible();
    await button("Tutup").click();
    await button("Dashboard").click();
    await shot("02-data");
    await button("Presensi").click();
    await page.keyboard.press("F2");
    const search = page.getByPlaceholder(/Cari nama/);
    await expect(search).toBeFocused();
    await search.fill("000023");
    await button("+ Hadir").click();
    await button("Panggil").click();
    await button("Mulai foto").click();
    await button("Simulasi jepret").click();
    await button("Foto 1").click();
    await expect(page.locator(".stage img")).toBeVisible();
    await shot("03-studio");
    await expect(page.locator(".designs img")).toHaveCount(2);
    await page.getByText("Koreksi crop", { exact: true }).click();
    await button("Perbarui pratinjau").click();
    await expect(button("Simpan & Lanjut")).toBeEnabled();
    await button("Konfirmasi identitas").click();
    await expect(page.getByRole("dialog").getByText(/000023/)).toBeVisible();
    await expect(page.locator(".proofs img")).toHaveCount(3);
    await shot("04-bukti");
    await page.keyboard.press("Escape");
    await page.keyboard.press("Control+Enter");
    await page.getByRole("dialog").getByRole("checkbox").check();
    await button("Setujui & simpan").click();
    await expect(page.getByText(/000023.*tersimpan/)).toBeVisible();
    await button("Tutup").click();
    await button("Galeri").click();
    await expect(page.getByText("Disetujui")).toBeVisible();
    await button("Template").click();
    await button("Pratinjau").click();
    await expect(page.locator("img.proof")).toBeVisible();
    await button("Produksi").click();
    await expect(button("Ekspor 1 kru")).toBeEnabled();
    await button("Ekspor 1 kru").click();
    await expect(page.getByText(/SIMULASI\.zip/)).toBeVisible();
    await button("Pengaturan").click();
    await button("Backup sekarang").click();
    await expect(page.getByText(/Backups.*\.zip/).first()).toBeVisible();
    await page.locator("select").last().selectOption({ index: 1 });
    await page.getByPlaceholder("Nama kegiatan baru").fill("Pulih");
    await button("Pulihkan").click();
    await expect(page.getByText(/Pulih · 600 kru/)).toBeVisible();
    await button("Mode gelap").click();
    await page.setViewportSize({ width: 1920, height: 1080 });
    await expect(page.getByText("Selesai", { exact: true })).toHaveCount(3);
    await shot("05-gelap");
    await page.reload();
    await expect(page.getByText("600 karyawan", { exact: true })).toBeVisible();
    await page.setViewportSize({ width: 1093, height: 614 });
    await page.evaluate(() => (document.body.style.zoom = "1.25"));
    await shot("06-zoom");
    await page.evaluate(() => (document.body.style.zoom = "1"));
    await page.setViewportSize({ width: 1366, height: 768 });
    await button("Studio").click();
    const quick = page.locator(".lookup");
    await quick.fill("000024");
    await button("Hadir & Mulai").click();
    await expect(page.locator(".ticket")).toContainText("000024");
    await button("Simulasi jepret").click();
    const save = button("Simpan & Lanjut");
    await expect(save).toBeEnabled();
    await button("Foto 1").click();
    await quick.fill("000025");
    await quick.press("Enter");
    await expect(quick).toHaveValue("");
    await expect(page.getByRole("alert")).toContainText("000025");
    await expect(page.locator(".ticket")).toContainText("000024");
    await expect(page.locator(".person").first()).toContainText("000025");
    await button("Simulasi jepret").click();
    await expect(button("Foto 2")).toBeVisible();
    await expect(button("Foto 1")).toHaveClass(/primary/);
    await expect(save).toBeEnabled();
    await expect(page.locator(".designs img")).toHaveCount(2);
    for (const [width, height, scale] of [
      [1366, 768, 1],
      [1920, 1080, 1],
      [1920, 1080, 1.25],
      [1366, 768, 1.25],
    ]) {
      await page.setViewportSize({
        width: Math.floor(width / scale),
        height: Math.floor(height / scale),
      });
      await shot("Studio-" + width + "-" + scale);
    }
    await save.dblclick();
    await expect(page.getByText(/000024.*tersimpan/)).toBeVisible();
    await expect(page.locator(".ticket")).toHaveCount(0);
    await expect(page.locator(".stage img")).toHaveCount(0);
    await button("Panggil berikutnya").click();
    await expect(page.locator(".ticket")).toContainText("000025");
    await expect(page.locator(".strip img")).toHaveCount(0);
    expect(errors).toEqual([]);
  } catch (err) {
    const detail = String(err)
      .replace(/https?:\/\/\S+/g, "[local]")
      .replace(/\s+/g, " ")
      .slice(0, 600);
    console.log(
      "E2E_FAILURE",
      operation,
      detail,
      (err as Error).stack
        ?.split("\n")
        .filter((line) => line.includes("operator.spec.ts"))
        .at(-1),
    );
    throw err;
  } finally {
    if (child.exitCode === null && page.url().startsWith("http://127.0.0.1:")) {
      const exited = once(child, "exit");
      try {
        await page.evaluate(async () => {
          const r = await fetch("/api/shutdown", {
            method: "POST",
            headers: {
              "x-studio": sessionStorage.token,
              "Content-Type": "application/json",
            },
            body: "{}",
          });
          if (!r.ok) throw Error("Gagal menutup studio");
        });
        await page.close();
        const [code] = await exited;
        expect(code).toBe(0);
      } finally {
        if (child.exitCode === null) child.kill();
      }
    }
  }
});
