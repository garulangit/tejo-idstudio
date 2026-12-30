const fs = require("node:fs");

module.exports = async ({
  page,
  click,
  key,
  button,
  see,
  shot,
  assert,
  scratch,
}) => {
  const open = async () => {
    await click("Buka proyek");
    await page.locator("#search:focus").waitFor();
    await click("Produksi");
    await see(/2 siap cetak · 2 disetujui/);
  };
  await open();
  const dialog = page.getByRole("dialog", { name: "Isi ZIP percetakan" });
  const checkbox = (name) =>
    dialog.getByRole("checkbox", { name, exact: true });
  const submit = button("Pilih folder & ekspor");
  const start = async () => {
    await click("Buat ZIP percetakan");
    await dialog.waitFor();
    const ok = await dialog.evaluate(
      (d) =>
        d.scrollWidth <= d.clientWidth &&
        d.querySelector(".packageBody").scrollWidth <=
          d.querySelector(".packageBody").clientWidth &&
        d.getBoundingClientRect().bottom <= innerHeight,
    );
    assert(ok, "Dialog melampaui layar");
    const { y, height } = await submit.boundingBox();
    assert(y >= 0 && y + height <= page.viewportSize().height);
  };
  const estimates = dialog.locator(".estimate strong");
  await start();
  assert.equal(await dialog.getByRole("checkbox").count(), 12);
  assert.equal(await dialog.locator(":checked").count(), 1);
  assert(await checkbox("ID Card PDF").isChecked());
  const base = await estimates.innerText();
  assert.match(base, /^1,\d+ MB$/);
  await see("3 berkas");
  await shot("ekspor");
  await checkbox("ID Card PDF").focus();
  await key("Space");
  assert(await submit.isDisabled());
  await see(/Pilih setidaknya satu/);
  await click("Pilih semua");
  assert.equal(await dialog.locator(":checked").count(), 12);
  await see("19 berkas");
  await click("Bawaan");
  assert.equal(await estimates.innerText(), base);
  await key("Escape");
  await dialog.waitFor({ state: "hidden" });
  await page.locator("#exportButton:focus").waitFor();
  assert(
    await button("Buat ZIP percetakan").evaluate(
      (b) => document.activeElement === b,
    ),
  );
  assert.equal(
    fs.readdirSync(scratch).filter((f) => f.endsWith(".zip")).length,
    0,
  );
  await page.getByLabel("Cakupan ekspor").selectOption("selected");
  await page.getByLabel("Pilih 000001").check();
  await start();
  assert(await submit.isDisabled());
  await checkbox("ID Board PDF").check();
  await checkbox("Belakang JPG").check();
  await checkbox("PDF gabungan Dupleks").check();
  await dialog.getByRole("checkbox", { name: /Ekspor hanya 1 kru/ }).check();
  assert(await submit.isEnabled());
  assert.notEqual(await estimates.innerText(), base);
  await see("5 berkas");
  await shot("ekspor-pilihan");
  await submit.click();
  await see(/Tersimpan • Cetak-/);
  assert.equal(
    fs.readdirSync(scratch).filter((f) => f.endsWith(".zip")).length,
    1,
  );
  await start();
  assert(await submit.isDisabled(), "Konfirmasi parsial tidak boleh diingat");
  await click("Batal");
  await page.reload();
  await open();
  await start();
  assert.equal(await dialog.locator(":checked").count(), 4);
  assert(await checkbox("PDF gabungan Dupleks").isChecked());
  await click("Bawaan");
  await click("Batal");
  await start();
  assert.equal(await dialog.locator(":checked").count(), 4);
  await click("Batal");
};
