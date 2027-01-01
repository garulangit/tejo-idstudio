import { Component, Input } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { View, type Crew } from "./session";

@Component({
  selector: "tj-center",
  imports: [FormsModule],
  templateUrl: "center.html",
})
export class Center extends View {
  @Input() settings = false;
  draft = { ...this.u.s!.aiSettings };
  controls = [
    { key: "horizontal", label: "Posisi horizontal", min: 35, max: 65 },
    { key: "vertical", label: "Posisi vertikal", min: 30, max: 60 },
    { key: "proportion", label: "Proporsi wajah", min: 25, max: 65 },
    { key: "headroom", label: "Ruang atas kepala", min: 0, max: 25 },
  ] as const;
  picks = new Set<string>();
  query = "";
  filter = "";
  sample = "";
  shown = "";
  message = "";
  pairs?: { jpg: string; ppi: number }[][];
  stop = false;
  total = 0;
  done = 0;
  uid(c: Crew) {
    return this.u.s!.owners[c[0][0]];
  }
  info(c: Crew) {
    return this.u.s!.ai[this.uid(c)];
  }
  ref(c: Crew) {
    return { uid: this.uid(c), id: c[2], token: this.info(c)?.token };
  }
  get photos() {
    return this.u.s!.crew.filter((c) => !!c[2]);
  }
  get visible() {
    return this.photos.filter((c) => {
      const ai = this.info(c);
      return (
        (!this.query ||
          c[0]
            .slice(0, 2)
            .join(" ")
            .toLowerCase()
            .includes(this.query.toLowerCase())) &&
        (!this.filter ||
          (this.filter === "usulan"
            ? ai?.token && !ai.reason
            : this.filter === "cek"
              ? ai?.reason
              : ai?.undo))
      );
    });
  }
  select(c: Crew, checked: boolean) {
    if (checked) this.picks.add(this.uid(c));
    else this.picks.delete(this.uid(c));
  }
  selectVisible() {
    for (const c of this.visible) this.select(c, true);
  }
  get chosen() {
    return this.photos.filter((c) => this.picks.has(this.uid(c)));
  }
  clear() {
    this.pairs = undefined;
    this.message = this.shown = "";
  }
  reset() {
    this.clear();
    this.draft = { ...this.u.s!.aiDefaults };
  }
  async save() {
    this.clear();
    if (await this.u.call("aiSettings", { values: this.draft }))
      this.message = "Pengaturan tersimpan untuk proyek ini.";
  }
  async compare(c?: Crew) {
    this.clear();
    const row = c || this.photos.find((c) => this.uid(c) === this.sample);
    if (!row) return;
    const r = await this.u.call("aiCompare", {
      ...this.ref(row),
      ...(this.settings ? { trial: this.draft } : {}),
    });
    if (r) {
      this.shown = row[0][0] + " · " + row[0][1];
      this.pairs = r.result.pairs;
      this.message = r.result.reason || "";
    }
  }
  async analyze(all: boolean) {
    const list = all ? this.photos : this.chosen;
    if (!list.length || this.u.identityLocked) return;
    if (
      all &&
      !(await this.u.ask(
        "Analisis semua " +
          list.length +
          " foto? Usulan lama diperbarui. Crop yang disetujui tetap utuh.",
      ))
    )
      return;
    this.clear();
    this.stop = false;
    this.done = 0;
    this.total = list.length;
    this.u.running = true;
    let failed = 0;
    try {
      for (const c of list) {
        if (this.stop) break;
        const r = await this.u.call("aiAnalyze", this.ref(c));
        if (!r) break;
        if (r.result.reason) failed++;
        this.done++;
      }
    } finally {
      this.u.running = false;
      this.message =
        (this.done < this.total ? "Berhenti · " : "") +
        this.done +
        " dari " +
        this.total +
        " foto dianalisis · " +
        failed +
        " perlu tinjau. Crop belum berubah.";
    }
  }
  async change(undo: boolean) {
    if (!undo && !this.u.s?.aiSettings?.enabled) return;
    const rows = this.chosen;
    const items = rows.map((c) => this.ref(c));
    if (!rows.length || this.u.identityLocked) return;
    if (
      rows.some((c) =>
        undo
          ? !this.info(c)?.undo
          : !this.info(c)?.token || this.info(c)?.reason,
      )
    ) {
      this.message = undo
        ? "Pilih hanya kru yang memiliki riwayat Auto Center."
        : "Pilih hanya kru dengan usulan siap ditinjau.";
      return;
    }
    if (
      !(await this.u.ask(
        (undo
          ? "Pulihkan crop sebelum Auto Center"
          : "Setujui usulan dan ganti crop aktif, termasuk crop manual") +
          " untuk " +
          items.length +
          " kru? Hanya crop yang berubah mendapat revisi baru. Titik pemulihan disimpan di proyek dan memerlukan foto aslinya.",
      ))
    )
      return;
    this.clear();
    const r = await this.u.call(undo ? "aiUndo" : "aiApply", {
      items,
      confirmed: true,
    });
    if (r) {
      this.message =
        r.result.count +
        " crop " +
        (undo ? "dipulihkan" : "diterapkan") +
        (r.result.skipped ? " · " + r.result.skipped + " tidak berubah" : "") +
        (r.result.backup ? " · Titik pemulihan di folder proyek" : "");
      this.picks.clear();
      this.filter = "";
    }
  }
}
