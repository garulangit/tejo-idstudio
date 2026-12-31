module.exports = async ({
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
}) => {
  const search = page.locator("#search"),
    stage = page.locator("#stage:focus");
  const enabled = async (name) =>
    button(name).first().and(page.locator(":enabled")).waitFor();
  const visible = async (name) => {
    const b = await button(name).first().boundingBox();
    assert(
      b &&
        b.x >= 0 &&
        b.y >= 0 &&
        b.y + b.height <= page.viewportSize().height &&
        b.x + b.width <= width,
      name,
    );
  };
  const live = async () => {
    await page.getByAltText("Live View", { exact: true }).waitFor();
    await stage.waitFor();
  };
  const proof = async () => {
    await enabled("Simpan & lanjut");
    await stage.waitFor();
    await visible("Simpan & lanjut");
  };
  if (width === 1093) {
    await click("Ringkas menu");
    await click("Perluas menu");
    await click("Tambah kru");
    await page.locator("#field0:focus").waitFor();
    await key("Tab");
    await page.locator("#field1:focus-visible").waitFor();
    await key("Tab");
    await page.locator("#field2:focus").waitFor();
    await click("Simpan data");
    await page.getByRole("alert").waitFor();
    await shot("validasi");
    await page.locator("#field0:focus").waitFor();
    await click("Batal");
    await click("Tutup pesan");
  }
  await visible("Impor master");
  await click("Impor master");
  await click(/Proses semua valid.*600/);
  await see("600 tersimpan");
  await click("Kembali ke kru");
  await see(/600 kru/);
  await shot("kru");
  await search.fill("000600");
  await see("000600");
  await key("Enter");
  await see(/1 kru · 0 hadir/);
  await button("Sunting 000600").waitFor();
  assert(!timings.some((t) => t[0] === "select"));
  await search.clear();
  await click("Foto");
  await click("Photo Merge");
  await click("Pilih daftar dan folder foto");
  await see(/3 baris/);
  await visible(/Proses semua valid/);
  await shot("merge");
  await click("Kamera Live");
  await page.locator("#search:focus").waitFor();
  await begin();
  await search.fill("000001");
  await key("Enter");
  // Pemilihan pertama menyambungkan secara otomatis.
  await live();
  await key("Space");
  await proof();
  await key("Enter");
  await page.locator("#search:focus").waitFor();
  await end();
  await page.keyboard.type("000002");
  await key("Enter");
  await live();
  assert.equal(timings.filter((t) => t[0] === "connect").length, 2);
  await visible("Jepret · Spasi");
  await shot("kamera");
  if (width === 1093) {
    await click("Putuskan");
    await page.locator("#connect:focus").waitFor();
    await key("Enter");
    await live();
  }
  await page.keyboard.down("Space");
  await proof();
  await page.keyboard.down("Space");
  await page.keyboard.up("Space");
  assert.equal(timings.filter((t) => t[0] === "capture").length, 2);
  await shot("tinjau");
  if (width === 1093) {
    await page.getByRole("button", { name: "ID Board", exact: true }).click();
    await page.getByRole("dialog").waitFor();
    await key("Escape");
    await stage.waitFor();
    const original = page.viewportSize();
    await page.setViewportSize({ width: 980, height: 500 });
    await visible("Simpan & lanjut");
    await visible("Kontrol");
    await page.setViewportSize(original);
  }
  await key("Space");
  await button("Kandidat 2").waitFor();
  await proof();
  await key("ArrowLeft");
  await page.locator('[aria-label="Kandidat 1"][aria-pressed=true]').waitFor();
  await proof();
  await key("ArrowRight");
  await page.locator('[aria-label="Kandidat 2"][aria-pressed=true]').waitFor();
  await proof();
  await key("Enter");
  await page.locator("#search:focus").waitFor();
  await click("Produksi");
  await see(/2 disetujui/);
  await visible("Buat ZIP percetakan");
  await shot("produksi");
  assert(await button("Buat ZIP percetakan").isDisabled());
  if (width === 1093) {
    await click("Tinjau");
    await page.locator("#search:focus").waitFor();
    await page.keyboard.type("000001");
    await key("Enter");
    await proof();
    await click("Kontrol");
    await page
      .locator("aside")
      .getByRole("button", { name: "ID Board", exact: true })
      .click();
    await click("Putar 90°");
    await enabled("Simpan & lanjut");
    await click("Tutup kontrol");
    await page.locator("#drawerBtn:focus").waitFor();
    await click("Simpan & lanjut");
    await see(/2 hadir/);
    await click("Foto");
    await click("Foto Manual");
    await search.fill("000003");
    await key("Enter");
    await click("Pilih foto");
    await proof();
    await key("Enter");
    await page.locator("#search:focus").waitFor();
    await click("Cadangan dan Pemulihan");
    await click("Cadangkan sekarang");
    await see(/Tersimpan • Cadangan-/);
    await click("Pulihkan cadangan");
    await see(/Tinggalkan sisa impor/);
    await click("Lanjutkan");
    await see(/3 hadir/);
    await click("Buat proyek kamera asli");
    await click("Lanjutkan");
    await see(/0 hadir/);
    await see(/600 kru/);
    await click("Photo Merge");
    await click("Pilih daftar dan folder foto");
    await click(/Proses semua valid.*3/);
    await see("3 tersimpan");
    await click("Produksi");
    await see(/Board tertahan/);
    await click("Tinjau");
    await see(/0 hadir/);
    await click("Proyek");
    await click("Proyek baru");
    await page.locator("#projectName:focus").fill("Uji identitas");
    await click(/Buat proyek dan pilih folder/i);
    for (const n of ["000031", "000032"]) {
      await click("Tambah kru");
      await page.locator("#field0:focus").waitFor();
      for (const [i, x] of [n, "Nama Sama", "Kru", "AMI"].entries())
        await page.locator("#field" + i).fill(x);
      await click("Simpan data");
      await button("Sunting " + n).waitFor();
      await see("Kru tersimpan");
    }
    await see(/2 kru · 0 hadir/);
    await click("Foto");
    await page.locator("#search:focus").waitFor();
    await search.fill("Nama Sama");
    await key("Enter");
    await see(/Beberapa hasil cocok/);
    await see(/0 hadir/);
    await click(/Pilih 000032/);
    await see("000032");
    assert(await button("Sambungkan kamera").isDisabled());
    assert.equal(await button("Sambungkan simulator").count(), 0);
    await key("Escape");
    await click("Lanjutkan");
    await page.locator("#search:focus").waitFor();
    await see(/1 hadir/);
  }
  await click("Tinjau");
  await shot("antrean");
  await click("Foto");
  await click("Foto Manual");
  await shot("manual");
  for (const t of [
    "Pengaturan",
    "Cadangan dan Pemulihan",
    "Bantuan",
    "Tentang",
  ]) {
    await click(t);
    await page
      .getByRole("heading", { name: t, exact: true, level: 1 })
      .waitFor();
    if (t === "Tentang") await see("Versi 2.4.0 · Windows x64");
    await shot(t.split(" ")[0].toLowerCase());
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth),
      width,
    );
  }
};
