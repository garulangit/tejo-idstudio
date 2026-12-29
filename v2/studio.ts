import "zone.js";
import { Component, HostListener } from "@angular/core";
import { bootstrapApplication } from "@angular/platform-browser";
import { NgTemplateOutlet } from "@angular/common";
import { FormsModule } from "@angular/forms";
import operations from "./ops.json";
type Op = keyof typeof operations;
type Crew = [string[], string, string | null];
type State = {
  name: string;
  sim: boolean;
  crew: Crew[];
  present: number;
  inbox: string[];
  saved: string;
  paused: boolean;
};
type Preview = {
  index: number;
  count: number;
  crop: number[][];
  images: string[];
  token: string;
  ppi: number[];
};
declare global {
  interface Window {
    tj: Record<Op, (a?: object) => Promise<{ data?: any; error?: string }>>;
  }
}
@Component({
  selector: "tj-studio",
  imports: [FormsModule, NgTemplateOutlet],
  templateUrl: "studio.html",
})
class Studio {
  info: any = {};
  s?: State;
  active?: string[];
  pv?: Preview;
  rows: any[] = [];
  tab = "Studio";
  mode = "Manual";
  backend = "usb";
  autofocus = true;
  checked?: { model: string; frame: string; battery: number };
  cameraBusy = "";
  get backendLabel() {
    return this.backend === "usb" ? "USB Windows" : "Canon EDSDK";
  }
  async diagnose() {
    if (this.busy) return;
    this.checked = undefined;
    this.cameraBusy = "Mencari EOS R50 dan menunggu gambar pertama…";
    this.checked = await this.call("checkCamera", { backend: this.backend });
    this.cameraBusy = "";
    if (this.checked)
      this.notice = "Gambar Live View diterima. Koneksi uji sudah ditutup.";
  }
  async production() {
    if (this.busy || !this.s?.sim) return;
    if (
      !confirm(
        "Buat proyek kamera asli dengan " +
          this.s.crew.length +
          " data kru? Sesi uji aktif akan ditutup. Data proyek simulasi tetap tersimpan. Foto dan presensi tidak disalin.",
      )
    )
      return;
    const r = await this.call("production");
    if (!r) return;
    this.tab = "Studio";
    this.active = undefined;
    this.pv = undefined;
    this.watch = false;
    this.rows = [];
    this.selection = [];
    this.edit = [];
    this.query = "";
    this.model = this.frame = "";
    this.mode = "Live View";
    this.notice =
      "Proyek kamera asli dibuat. Pilih kru untuk memulai Live View.";
    this.focus();
  }
  query = "";
  notice = "";
  err = "";
  name = "";
  sim = false;
  busy = false;
  running = false;
  watch = false;
  pending = 0;
  broken = 0;
  original = "";
  model = "";
  frame = "";
  edit: string[] = [];
  selection: string[] = [];
  scope = "all";
  page = 0;
  timer = false;
  get done() {
    return this.s?.crew.filter((c) => c[2]).length || 0;
  }
  get ready() {
    return this.s?.crew.filter((c) => c[1] === "Siap cetak").length || 0;
  }
  get valid() {
    return this.rows.filter((r) => !r.error && !r.done).length;
  }
  get matches() {
    const q = this.query.trim().toLowerCase(),
      all = this.s?.crew || [];
    const exact = all.filter(([d]) => d[0].toLowerCase() === q);
    return exact.length
      ? exact
      : all.filter(([d]) => d.slice(0, 5).join(" ").toLowerCase().includes(q));
  }
  constructor() {
    this.call("info").then((r) => {
      this.info = r || {};
      if (r?.edsdk) this.backend = "edsdk";
    });
    setInterval(() => this.poll(), 180);
  }
  async poll() {
    if (!this.s || this.busy || this.timer || this.running) return;
    this.timer = true;
    try {
      if (this.model) {
        const f = await this.call("frame", {}, true);
        if (typeof f === "string") this.frame = f;
        else this.model = this.frame = "";
      } else if (this.watch) {
        const r = await this.call("scan", {}, true);
        if (r) {
          this.s.inbox = r.inbox;
          this.pending = r.pending;
          this.broken = r.broken;
        } else this.watch = false;
      }
      if (
        !this.model &&
        this.s.crew.some((c) => c[1] === "Antre") &&
        !this.s.paused
      )
        await this.call("tick", {}, true);
    } finally {
      this.timer = false;
    }
  }
  async call(op: Op, a = {}, silent = false) {
    if (!silent) {
      if (this.busy) return;
      this.busy = true;
      this.err = "";
      this.notice = "";
      while (this.timer) await new Promise((r) => setTimeout(r, 25));
    }
    try {
      const { data, error } = await window.tj[op](a);
      if (error) throw Error(error);
      if (data?.state) this.s = data.state;
      if (data === undefined) return;
      if (["create", "resume", "open", "restore"].includes(op)) {
        this.mode = this.s?.sim ? "Manual" : "Live View";
        this.checked = undefined;
        this.focus();
      }
      if (op === "backup" || op === "export")
        this.notice = "Tersimpan • " + data.result;
      if (op === "format" || op === "corrections")
        this.notice = "File tersimpan";
      return data;
    } catch (e) {
      this.err = (e as Error).message;
    } finally {
      if (!silent) this.busy = false;
    }
  }
  focus() {
    setTimeout(() => document.getElementById("search")?.focus(), 80);
  }
  async choose(c: Crew) {
    if (this.active || this.running || this.busy) return;
    if (
      c[2] &&
      !confirm(
        "Tinjau atau ambil ulang " + c[0][0] + "? Riwayat tetap tersimpan.",
      )
    )
      return;
    const r = await this.call("select", { n: c[0][0], retake: !!c[2] });
    if (r) {
      this.active = c[0];
      this.pv = r.result;
      this.tab = "Studio";
      this.query = "";
      if (this.mode === "Import") this.mode = "Manual";
    }
  }
  async finish(save: boolean) {
    if (this.busy || !this.active || (save && !this.pv)) return;
    const r = await this.call("finish", {
      token: save ? this.pv?.token : null,
    });
    if (r) {
      this.active = undefined;
      this.model = this.frame = "";
      this.pv = undefined;
      this.notice = save ? "Foto tersimpan" : "Sesi dibatalkan";
      this.focus();
    }
  }
  async picture(op: Op, a = {}) {
    if (this.busy) return;
    if (op === "capture")
      this.cameraBusy = "Menunggu JPEG resolusi penuh dari kamera…";
    const r = await this.call(op, a);
    this.cameraBusy = "";
    if (r) this.pv = r.result;
    else if (op === "capture") this.model = this.frame = "";
  }
  crop(j: number, k: number, v: number) {
    if (!this.pv || this.busy) return;
    const crop = this.pv.crop.map((c) => [...c]);
    if (k === -1) crop[j] = [1, 0.5, 0.5, 0];
    else crop[j][k] = v;
    this.picture("preview", { index: this.pv.index, crop });
  }
  step(by: number) {
    if (this.pv && !this.busy)
      this.picture("preview", {
        index: (this.pv.index + by + this.pv.count) % this.pv.count,
        crop: this.pv.crop,
      });
  }
  async change(m: string) {
    if (this.busy || this.running || (m === "Import" && this.active)) return;
    if (this.model) await this.call("stop");
    if (this.watch) await this.call("unwatch");
    this.model = this.frame = "";
    this.watch = false;
    this.mode = m;
  }
  async connect() {
    if (this.busy) return;
    this.cameraBusy = "Menghubungkan kamera dan menunggu Live View…";
    const r = await this.call("connect", {
      backend: this.backend,
      autofocus: this.autofocus,
    });
    this.cameraBusy = "";
    this.model = r?.result || "";
  }
  async monitor() {
    if (await this.call(this.watch ? "unwatch" : "watch"))
      this.watch = !this.watch;
  }
  async inspect(merge: boolean) {
    const r = await this.call("inspect", { merge });
    if (r) {
      this.rows = r.result;
      this.page = 0;
      this.mode = "Import";
      this.tab = "Studio";
    }
  }
  async process() {
    if (this.running) {
      this.running = false;
      return;
    }
    this.running = true;
    while (this.running && this.valid) {
      const r = await this.call("process");
      if (!r) break;
      r.result.forEach((x: any, i: number) => Object.assign(this.rows[i], x));
      await new Promise((r) => setTimeout(r, 10));
    }
    this.running = false;
  }
  async update() {
    if (await this.call("edit", { d: this.edit, original: this.original })) {
      this.edit = [];
      this.notice = "Kru tersimpan";
    }
  }
  exporting = false;
  completed = 0;
  target = 0;
  async cancel() {
    await window.tj.cancelExport();
  }
  async send() {
    const options = { mode: this.scope, selection: this.selection };
    const r = await this.call("plan", options);
    if (!r) return;
    const { count, total } = r.result;
    if (!count) {
      this.err = "Belum ada hasil siap untuk pilihan ini";
      return;
    }
    if (
      !confirm(
        "Ekspor " +
          count +
          " dari " +
          total +
          " kru. " +
          (total - count) +
          " tidak disertakan. Lanjutkan?",
      )
    )
      return;
    this.exporting = true;
    this.target = count;
    this.completed = 0;
    const timer = setInterval(async () => {
      this.completed = (await window.tj.progress()).data || 0;
    }, 500);
    try {
      await this.call("export", {
        ...options,
        expected: count,
        partial: count < total,
      });
    } finally {
      clearInterval(timer);
      this.exporting = false;
    }
  }
  @HostListener("window:keydown", ["$event"]) key(e: KeyboardEvent) {
    if (
      e.repeat ||
      e.isComposing ||
      this.busy ||
      e.ctrlKey ||
      e.metaKey ||
      e.altKey ||
      this.tab !== "Studio"
    )
      return;
    const t = e.target as HTMLElement;
    if (
      t.id === "search" &&
      e.key === "Enter" &&
      this.query &&
      this.matches.length === 1
    ) {
      e.preventDefault();
      this.choose(this.matches[0]);
      return;
    }
    if (
      !this.active ||
      ["INPUT", "SELECT", "TEXTAREA", "BUTTON"].includes(t.tagName)
    )
      return;
    if (e.key === "Enter" && this.pv) this.finish(true);
    else if (
      e.code === "Space" &&
      this.model &&
      this.frame &&
      this.mode === "Live View"
    )
      this.picture("capture");
    else if (e.key === "ArrowLeft" || e.key === "ArrowRight")
      this.step(e.key === "ArrowLeft" ? -1 : 1);
    else return;
    e.preventDefault();
  }
  @HostListener("window:click", ["$event"]) blur(e: MouseEvent) {
    if (e.detail && (e.target as HTMLElement).tagName === "BUTTON")
      (e.target as HTMLElement).blur();
  }
}
bootstrapApplication(Studio).catch(console.error);
