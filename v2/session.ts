import { Injectable, NgZone, inject } from "@angular/core";
import operations from "./ops.json";
type Op = keyof typeof operations;
export type Crew = [string[], string, string | null];
type State = {
  name: string;
  sim: boolean;
  crew: Crew[];
  owners: Record<string, string>;
  aiSettings: {
    enabled: boolean;
    afterCapture: boolean;
    afterImport: boolean;
    zoom: boolean;
    horizontal: number;
    vertical: number;
    proportion: number;
    headroom: number;
  };
  aiDefaults: State["aiSettings"];
  ai: Record<
    string,
    | {
        token: string | null;
        reason: string;
        action: string | null;
        undo: boolean;
      }
    | undefined
  >;
  attended: string[];
  corrected: string[];
  exported: string[];
  present: number;
  inbox: string[];
  saved: string;
  paused: boolean;
};
type Preview = {
  index: number;
  count: number;
  crop: number[][];
  aiBefore?: number[][];
  aiReason?: string;
  images: string[];
  token: string;
  photo: string;
  thumbs: string[];
  history: string[];
  ppi: number[];
};
declare global {
  interface Window {
    tj: Record<Op, (a?: object) => Promise<{ data?: any; error?: string }>>;
  }
}

export const steps = [
  "Proyek",
  "Data Kru",
  "Foto",
  "Tinjau",
  "Template",
  "Produksi",
];
export const utilities = [
  "Pengaturan",
  "Cadangan dan Pemulihan",
  "Bantuan",
  "Tentang",
];
@Injectable({ providedIn: "root" })
export class Session {
  info: any = {};
  light = document.documentElement.dataset["theme"] === "light";
  theme(light: boolean) {
    this.light = light;
    const name = light ? "light" : "dark";
    document.documentElement.dataset["theme"] = name;
    try {
      localStorage.setItem("tejo-theme", name);
    } catch {
      this.err = "Tema hanya berlaku selama sesi ini.";
    }
  }
  zoomTitle = "";
  zoomPhoto = "";
  zoom(title: string, photo: string) {
    const dialog = document.querySelector<HTMLDialogElement>("#zoom")!;
    if (dialog.open || this.busy) return;
    this.zoomTitle = title;
    this.zoomPhoto = photo;
    dialog.showModal();
    dialog.addEventListener(
      "close",
      () => {
        this.zoomPhoto = "";
        this.focus("stage");
      },
      { once: true },
    );
  }
  question = "";
  ask(question: string) {
    const dialog = document.querySelector<HTMLDialogElement>("#confirm")!;
    if (dialog.open) return Promise.resolve(false);
    this.question = question;
    dialog.returnValue = "";
    dialog.showModal();
    return new Promise<boolean>((resolve) =>
      dialog.addEventListener(
        "close",
        () => {
          this.question = "";
          resolve(dialog.returnValue === "ok");
        },
        { once: true },
      ),
    );
  }
  auto = true;
  autoBackend = true;
  device = "";
  detection = "";
  settings?: {
    model: string;
    iso: number;
    options: { code: number; label: string }[];
    battery: number;
  };
  retryAt = 0;
  attempts = 0;
  nextDetect = 0;
  selectBackend(backend: string) {
    this.autoBackend = backend === "auto";
    this.backend = this.autoBackend
      ? this.info.edsdk
        ? "edsdk"
        : "usb"
      : backend;
    this.checked = undefined;
    this.device = this.detection = "";
    this.nextDetect = 0;
    this.retryAt = 0;
  }
  async importSdk() {
    const r = await this.call("importSdk");
    if (!r) return;
    this.info = { ...this.info, ...r };
    this.selectBackend("auto");
    this.notice =
      "Canon EDSDK " + r.sdkVersion + " terverifikasi dan siap digunakan.";
  }
  async adjust(action: string, value?: number) {
    if (this.busy || !this.model || this.backend !== "edsdk") return;
    this.cameraBusy = action === "focus" ? "Memfokuskan…" : "Mengatur ISO…";
    const r = await this.call("adjust", { action, value });
    this.cameraBusy = "";
    if (r) {
      this.settings = r;
      this.focus("stage");
    } else {
      await this.call("stop", {}, true);
      this.frame = this.model = "";
      this.showLive = false;
    }
  }
  get scanning() {
    return (
      this.info.canon &&
      !this.active &&
      !this.watch &&
      !this.model &&
      (this.tab === "Pengaturan" ||
        (this.tab === "Foto" &&
          this.mode === "Kamera Live" &&
          this.s &&
          !this.s.sim))
    );
  }
  async detect() {
    if (!this.scanning || this.timer || this.busy || this.running) return;
    this.timer = true;
    this.nextDetect = Date.now() + 12000;
    const selected = this.autoBackend ? "auto" : this.backend;
    try {
      const r = await this.call("detect", { backend: selected }, true);
      if (
        !this.scanning ||
        selected !== (this.autoBackend ? "auto" : this.backend)
      )
        return;
      this.device = r?.model || "";
      this.detection = r?.error || "";
      if (this.device && this.autoBackend) this.backend = r.backend;
    } finally {
      this.timer = false;
    }
  }
  scheduleReconnect() {
    if (
      !this.s?.sim &&
      this.active &&
      this.attempts < 3 &&
      /\[(DISCONNECTED|BUSY|NO_DEVICE|EVF_TIMEOUT)\]/.test(this.err)
    ) {
      this.retryAt = Date.now() + 2000 * ++this.attempts;
    }
  }
  s?: State;
  location = "";
  active?: string[];
  pv?: Preview;
  rows: any[] = [];
  tab = "Proyek";
  mode = "Kamera Live";
  backend = "usb";
  autofocus = true;
  checked?: {
    model: string;
    frame: string;
    battery: number;
    fps: number;
    frameBytes: number;
  };
  checkedAt = "";
  cameraBusy = "";
  busyOp = "";
  drawer = false;
  compact = false;
  newProject = false;
  reviewing = false;
  batch = "";
  filter = "";
  sheet = 0;
  center = false;
  cropSide = 0;
  showLive = false;
  revision = "";
  changes = new Map<number, number[][]>();
  loaded = new Set<string>();
  get synced() {
    return !!this.pv && this.loaded.size === 2 && !this.showLive;
  }
  loadedProof(token: string, kind: string) {
    if (this.pv?.token === token) this.loaded.add(kind);
  }
  get backendLabel() {
    return this.backend === "usb" ? "USB Windows" : "Canon EDSDK";
  }
  get cameraStatus() {
    if (this.cameraBusy) return this.cameraBusy;
    if (this.retryAt) return "Mencoba ulang " + this.attempts + "/3…";
    if (this.busyOp === "finish") return "Menyimpan…";
    if (this.err && this.tab === "Foto") return "Gagal";
    if (this.pv && !this.showLive)
      return this.synced ? "Siap ditinjau" : "Memuat desain…";
    if (this.frame && this.model) return "Gambar diterima";
    if (this.model) return "Menunggu gambar…";
    return this.scanning && this.device ? "Terdeteksi" : "Tidak terhubung";
  }
  private lastCrew?: Crew[];
  private waiting = 0;
  get queued() {
    if (this.s?.crew !== this.lastCrew) {
      this.lastCrew = this.s?.crew;
      this.waiting = this.lastCrew?.filter((c) => c[1] === "Antre").length || 0;
    }
    return this.waiting;
  }
  get flagged() {
    return this.s?.crew.filter((c) => this.problem(c)).length || 0;
  }
  problem(c: Crew) {
    return /tertahan|tinjau|gagal/i.test(c[1]);
  }
  status(c: Crew) {
    if (c[1] === "Siap cetak" && this.s?.exported.includes(c[0][0]))
      return "Sudah diekspor";
    return c[1] === "Antre"
      ? "Antre render"
      : c[1] === "Belum foto"
        ? "Menunggu foto"
        : c[1];
  }
  layoutDirty = false;
  get pendingWork() {
    return (
      this.busy ||
      this.running ||
      this.layoutDirty ||
      this.exporting ||
      !!this.question ||
      !!this.active ||
      !!this.edit.length ||
      !!this.pending
    );
  }
  get showingRows() {
    return (
      (this.batch === "master" && this.tab === "Data Kru") ||
      (this.batch === "merge" &&
        this.tab === "Foto" &&
        this.mode === "Photo Merge")
    );
  }
  get identityLocked() {
    return this.busy || this.running || this.exporting || !!this.pending;
  }
  async go(t: string) {
    if (this.identityLocked) return;
    if (this.active) {
      this.notice = "Simpan atau batalkan sesi ini dahulu.";
      return;
    }
    if (
      this.edit.length &&
      !(await this.ask("Tutup formulir tanpa menyimpan perubahan?"))
    )
      return;
    if (this.layoutDirty && t !== this.tab) {
      if (
        !(await this.ask("Tinggalkan perubahan template tanpa menyimpan draf?"))
      )
        return;
      this.layoutDirty = false;
    }
    if (!this.s && steps.indexOf(t) > 0) {
      this.err = "Buat atau buka proyek di tahap 01 terlebih dahulu.";
      return;
    }
    if (this.watch && t !== "Foto") {
      this.notice = "Hentikan pemantauan EOS sebelum berpindah.";
      return;
    }
    this.nextDetect = 0;
    this.newProject = false;
    this.center = false;
    this.tab = t;
    this.edit = [];
    this.query = this.filter = this.notice = this.err = "";
    this.sheet = 0;
    this.drawer = false;
    this.focus(t === "Foto" || t === "Tinjau" ? "search" : "title");
  }
  formatDate(date?: string) {
    if (!date) return "";
    return new Intl.DateTimeFormat("id-ID", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(date.replace(" ", "T") + "Z"));
  }
  async diagnose(simulator = false) {
    if (this.busy) return;
    this.checked = undefined;
    this.cameraBusy = "Menghubungkan dan mengukur Live View selama 2 detik…";
    this.checked = await this.call("checkCamera", {
      backend: this.backend,
      simulator,
    });
    this.cameraBusy = "";
    if (this.checked) {
      this.checkedAt = new Date().toLocaleTimeString("id-ID");
      this.notice = "Gambar diterima. Koneksi uji sudah ditutup.";
    }
  }
  async production() {
    if (
      !this.s?.sim ||
      this.active ||
      this.identityLocked ||
      !(await this.ask(
        "Salin " +
          this.s.crew.length +
          " kru ke proyek kamera asli? Proyek latihan tetap tersimpan. Foto dan presensi tidak disalin.",
      ))
    )
      return;
    await this.open("production");
  }
  async open(op: "open" | "create" | "resume" | "restore" | "production") {
    if (this.active || this.identityLocked || this.watch) return;
    if (op === "create" && !this.name.trim()) {
      this.err = "Isi nama proyek.";
      this.focus("projectName");
      return;
    }
    if (
      this.valid &&
      !(await this.ask(
        "Tinggalkan sisa impor? Pilih kembali daftar yang sama untuk melanjutkan.",
      ))
    )
      return;
    const r = await this.call(
      op,
      op === "create" ? { name: this.name.trim(), sim: this.sim } : {},
    );
    if (!r?.state) return;
    this.reviewBatch = null;
    this.log = [];
    this.mass = false;
    this.location = r.location || r.root;
    this.rows = [];
    this.batch =
      this.query =
      this.filter =
      this.name =
      this.model =
      this.frame =
        "";
    this.device = this.detection = "";
    this.scope = "all";
    this.selection = [];
    this.checked = undefined;
    this.sim = false;
    this.edit = [];
    this.mode = "Kamera Live";
    this.broken = this.pending = 0;
    this.go(r.state.crew.length ? "Foto" : "Data Kru");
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

  pages(total: number) {
    return Math.max(1, Math.ceil(total / 30));
  }
  get processed() {
    return this.rows.filter((r) => r.done).length;
  }
  get invalid() {
    return this.rows.filter((r) => r.error).length;
  }
  get matches() {
    const q = this.query.trim().toLowerCase();
    const all = (this.s?.crew || []).filter(
      (c) => this.tab !== "Tinjau" || !!c[2] || !!this.s?.inbox.length,
    );
    const matches = all.filter(
      (c) =>
        !this.filter ||
        (this.filter === "ai"
          ? !!this.s?.ai[this.s.owners[c[0][0]]]?.undo
          : this.filter === "aicheck"
            ? !!this.s?.ai[this.s.owners[c[0][0]]]?.token
            : this.filter === "hadir"
              ? this.s?.attended.includes(this.s.owners[c[0][0]])
              : this.filter === "absen"
                ? !this.s?.attended.includes(this.s.owners[c[0][0]])
                : this.filter === "koreksi"
                  ? this.s?.corrected.includes(this.s.owners[c[0][0]])
                  : this.filter === "masalah"
                    ? this.problem(c)
                    : this.filter === "disetujui"
                      ? !!c[2]
                      : this.status(c) === this.filter),
    );
    const exact = matches.filter(([d]) => d[0].toLowerCase() === q);
    return exact.length
      ? exact
      : matches.filter(
          ([d]) =>
            d.join(" ").toLowerCase().includes(q) ||
            this.s?.owners[d[0]]?.includes(q),
        );
  }
  zone = inject(NgZone);
  constructor() {
    this.call("info").then((r) => {
      this.info = r || {};
      if (r?.edsdk) this.backend = "edsdk";
    });
    this.zone.runOutsideAngular(() => {
      // Pertahankan interval pemantauan folder dan antrean saat kamera tidak aktif.
      setInterval(() => {
        if (
          this.model ||
          this.busy ||
          this.running ||
          this.timer ||
          this.question
        )
          return;
        if (this.retryAt && this.retryAt <= Date.now() && this.active) {
          this.zone.run(() => this.connect(true));
          return;
        }
        if (this.scanning && Date.now() >= this.nextDetect) {
          this.zone.run(() => this.detect());
          return;
        }
        if (this.s && (this.watch || (!this.s.paused && this.queued)))
          this.zone.run(() => this.poll());
      }, 110);
      setInterval(() => {
        if (
          this.model &&
          !this.busy &&
          !this.running &&
          !this.timer &&
          !this.question
        )
          this.zone.run(() => this.poll());
      }, 33);
    });
  }
  async poll() {
    if (!this.s || this.busy || this.timer || this.running) return;
    this.timer = true;
    try {
      if (this.model) {
        const f = await this.call("frame", {}, true);
        if (typeof f === "string") this.frame = f;
        else {
          this.model = this.frame = "";
          this.showLive = false;
          this.scheduleReconnect();
        }
      } else if (this.watch) {
        const r = await this.call("scan", {}, true);
        if (r) {
          this.s.inbox = r.inbox;
          this.pending = r.pending;
          this.broken = r.broken;
        } else {
          this.watch = false;
          this.pending = 0;
        }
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
      this.busyOp = op;
      this.err = "";
      this.notice = "";
      while (this.timer) await new Promise((r) => setTimeout(r, 25));
    }
    try {
      const { data, error } = await window.tj[op](a);
      if (error) throw Error(error);
      if (data?.state) this.s = data.state;
      if (data === undefined) return;
      if (op === "backup" || op === "export")
        this.notice = "Tersimpan • " + data.result;
      if (op === "format" || op === "corrections")
        this.notice = "File tersimpan";
      return data;
    } catch (e) {
      this.err = (e as Error).message;
    } finally {
      if (!silent) {
        this.busy = false;
        this.busyOp = "";
      }
    }
  }

  focus(id = "search") {
    setTimeout(() => document.getElementById(id)?.focus(), 20);
  }
  async choose(c: Crew, review = false) {
    if (
      this.active ||
      this.identityLocked ||
      (review ? this.tab !== "Tinjau" : this.tab !== "Foto")
    )
      return;
    if (
      c[2] &&
      !review &&
      !(await this.ask(
        "Buka sesi ulang untuk " +
          c[0][0] +
          " · " +
          c[0][1] +
          "? Riwayat tetap tersimpan.",
      ))
    )
      return;
    const r = await this.call("select", { n: c[0][0], retake: !!c[2], review });
    if (!r) return;
    this.reviewing = review;
    this.tab = "Foto";
    this.active = c[0];
    this.query = this.filter = "";
    this.sheet = 0;
    if (review || this.mode === "Photo Merge") this.mode = "Foto Manual";
    this.changes.clear();
    if (r.result) this.changes.set(r.result.index, r.result.crop);
    this.revision = c[2] || "";
    this.loaded.clear();
    this.pv = r.result;
    this.drawer = this.showLive = false;
    this.cropSide = 0;
    this.attempts = this.retryAt = 0;
    if (
      !this.pv &&
      this.mode === "Kamera Live" &&
      this.auto &&
      (this.s?.sim || this.info.canon)
    )
      await this.connect();
    else this.focus(this.pv ? "stage" : "connect");
  }
  async finish(save: boolean) {
    if (this.busy || !this.active || (save && !this.synced) || this.pending)
      return;
    if (
      !save &&
      !(await this.ask(
        "Batalkan sesi " +
          this.active[0] +
          "? Foto yang belum disetujui masuk Perlu cek.",
      ))
    )
      return;
    const r = await this.call("finish", {
      token: save ? this.pv?.token : null,
    });
    if (!r) return;
    this.attempts = this.retryAt = 0;
    this.settings = undefined;
    this.active = undefined;
    this.pv = undefined;
    this.model = this.frame = "";
    this.drawer = this.showLive = false;
    if (this.reviewing && !this.watch) this.tab = "Tinjau";
    this.reviewing = false;
    this.notice = save ? "Foto tersimpan" : "Sesi dibatalkan";
    this.focus();
  }
  async picture(op: Op, a = {}) {
    if (this.busy || !this.active) return;
    if (op === "capture") {
      if (!this.frame || !this.model) return;
      this.cameraBusy = "Menunggu JPEG…";
    }
    const r = await this.call(op, a);
    this.cameraBusy = "";
    if (r) {
      this.loaded.clear();
      this.pv = r.result;
      this.showLive = false;
      this.changes.set(r.result.index, r.result.crop);
      this.revision = op === "revision" ? (a as { id: string }).id : "";
      if (!this.drawer && op !== "preview") this.focus("stage");
    } else if (op === "capture") {
      this.model = this.frame = "";
      this.showLive = false;
    }
  }
  crop(j: number, k: number, v: number) {
    if (!this.pv || this.busy) return;
    const crop = this.pv.crop.map((c) => [...c]);
    if (k === -1) crop[j] = [1, 0.5, 0.5, 0];
    else {
      crop[j][k] = v;
      if (k === 0) crop[j][4] = 1;
    }
    this.picture("preview", { index: this.pv.index, crop });
  }

  step(by: number) {
    if (this.pv)
      this.jump((this.pv.index + by + this.pv.count) % this.pv.count);
  }
  jump(index: number) {
    this.picture("preview", {
      index,
      crop: this.changes.get(index) || [
        [1, 0.5, 0.5, 0],
        [1, 0.5, 0.5, 0],
      ],
    });
    this.focus("stage");
  }
  async change(m: string) {
    if (this.identityLocked || (m === "Photo Merge" && this.active)) return;
    this.attempts = this.retryAt = 0;
    if (this.model && !(await this.call("stop"))) return;
    if (this.watch && !(await this.call("unwatch"))) return;
    this.model = this.frame = this.err = this.notice = "";
    this.watch = this.showLive = false;
    this.mode = m;
    this.drawer = false;
    this.focus(this.active ? "connect" : "search");
  }
  async connect(retry = false) {
    if (this.busy || !this.active || this.model || this.mode !== "Kamera Live")
      return;
    this.retryAt = 0;
    if (!retry) this.attempts = 0;
    this.cameraBusy = "Menghubungkan kamera dan menunggu Live View…";
    const r = await this.call("connect", {
      backend: this.backend,
      autofocus: this.autofocus,
    });
    this.cameraBusy = "";
    this.settings = r?.settings;
    this.model = r?.result || "";
    if (!this.model) {
      this.device = "";
      this.scheduleReconnect();
      return;
    }
    this.attempts = 0;
    if (this.model) {
      this.showLive = !this.pv;
      await this.poll();
      this.focus("stage");
    }
  }
  async monitor() {
    if (this.pending) {
      this.notice = "Tunggu transfer selesai.";
      return;
    }
    if (await this.call(this.watch ? "unwatch" : "watch"))
      this.watch = !this.watch;
  }

  async closeBatch() {
    if (
      this.running ||
      this.busy ||
      (this.valid &&
        !(await this.ask(
          "Tinggalkan baris yang belum diproses? Pilih ulang daftar untuk melanjutkan.",
        )))
    )
      return;
    this.rows = [];
    this.batch = "";
    this.focus();
  }
  async inspect(merge: boolean) {
    if (this.active || this.running || this.busy || this.watch) return;
    if (
      this.valid &&
      !(await this.ask(
        "Ganti daftar yang belum selesai? Pilih ulang daftar sebelumnya untuk melanjutkan.",
      ))
    )
      return;
    const r = await this.call("inspect", { merge });
    if (r) {
      this.rows = r.result;
      this.page = 0;
      this.batch = merge ? "merge" : "master";
      if (!this.rows.length)
        this.err = "Daftar kosong. Pilih berkas dengan data kru.";
    } else if (this.err) {
      this.batch = "";
      this.rows = [];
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
    this.edit = this.edit.map((v) => v.trim());
    const missing = this.edit.slice(0, 4).findIndex((x) => !x);
    if (missing >= 0) {
      this.err = "Lengkapi NIK, nama, jabatan dan operator.";
      this.focus("field" + missing);
      return;
    }
    if (
      this.original &&
      !(await this.ask(
        "Simpan perubahan " +
          this.before.join(" · ") +
          " → " +
          this.edit.join(" · ") +
          "?",
      ))
    )
      return;
    if (
      await this.call("edit", {
        d: this.edit,
        original: this.original,
        uid: this.editUid,
        before: this.before,
      })
    ) {
      this.resetSelection();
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
  async send(
    plan: { count: number; total: number; snapshot: string },
    outputs: string[],
  ) {
    const { count, total, snapshot } = plan;
    this.exporting = true;
    this.target = count;
    this.completed = 0;
    const timer = setInterval(async () => {
      this.completed = (await window.tj.progress()).data || 0;
    }, 500);
    try {
      return await this.call("export", {
        mode: this.scope,
        selection: this.selection,
        snapshot,
        outputs,
        expected: count,
        partial: count < total,
      });
    } finally {
      clearInterval(timer);
      this.exporting = false;
    }
  }

  before: string[] = [];
  editUid = "";
  portrait = "";
  mass = false;
  compareQuery = "";
  compareUid = "";
  get comparisons() {
    const q = this.compareQuery.trim().toLowerCase();
    return (this.reviewBatch?.rows || this.log).filter((row: any) =>
      [row.uid, ...row.old, ...row.new].join(" ").toLowerCase().includes(q),
    );
  }
  reviewBatch: any = null;
  log: any[] = [];
  resetSelection() {
    this.selection = [];
    this.rows = [];
    this.reviewBatch = null;
    this.log = [];
    this.portrait = "";
    this.compareQuery = "";
  }
  async comparePhoto(uid: string) {
    this.portrait = "";
    const r = await this.call("portrait", { uid });
    this.compareUid = uid;
    if (r?.result) this.portrait = "data:image/jpeg;base64," + r.result;
  }
  async manage(
    op:
      | "issues"
      | "sheet"
      | "recap"
      | "reviewChanges"
      | "applyChanges"
      | "history"
      | "undo"
      | "originals",
    batch = "",
    uid = "",
  ) {
    if (
      op === "originals" &&
      !(await this.ask(
        "ZIP pribadi berisi foto asli tanpa crop. Jangan kirim ke percetakan. Lanjutkan untuk " +
          (this.scope === "selected" ? "pilihan" : "semua foto") +
          "?",
      ))
    )
      return;
    if (
      (op === "applyChanges" || op === "undo") &&
      !(await this.ask(
        "Buat cadangan dan " +
          (op === "undo" ? "urungkan koreksi" : "terapkan seluruh perubahan") +
          "?",
      ))
    )
      return;
    if (op === "reviewChanges" || op === "history") this.resetSelection();
    const r = await this.call(op, {
      batch,
      uid,
      report: true,
      token: this.reviewBatch?.token,
      confirmed: true,
      mode: this.scope,
      selection: this.selection,
    });
    if (!r) return;
    if (op === "reviewChanges") this.reviewBatch = r.result;
    else if (op === "history") this.log = r.result;
    else if (op === "applyChanges" || op === "undo") {
      this.resetSelection();
      this.notice = r.result.count + " perubahan • " + r.result.backup;
    } else this.notice = "Tersimpan " + (r.result || "");
  }
  startEdit(c?: Crew) {
    this.original = c?.[0][0] || "";
    this.edit = c ? c[0].slice() : ["", "", "", "", "", ""];
    this.before = this.edit.slice();
    this.editUid = this.s?.owners[this.original] || "";
    this.portrait = "";
    if (c?.[2]) void this.comparePhoto(this.editUid);
    this.focus(this.original ? "field1" : "field0");
  }
  async key(e: KeyboardEvent) {
    const target = e.target as HTMLElement;
    if (
      e.isComposing ||
      e.metaKey ||
      e.altKey ||
      e.ctrlKey ||
      target.closest("dialog,[role=dialog]")
    )
      return;
    if (
      e.repeat &&
      ["Enter", " "].includes(e.key) &&
      !target.matches("input,select,textarea")
    )
      e.preventDefault();
    if (e.repeat || this.busy || this.running || this.center) return;
    if (e.key === "Escape") {
      if (target.matches("input,textarea,select,[contenteditable]")) return;
      e.preventDefault();
      if (this.drawer) {
        this.drawer = false;
        this.focus("drawerBtn");
      } else if (this.active) this.finish(false);
      else if (this.edit.length && (await this.ask("Batalkan perubahan kru?")))
        this.edit = [];
      return;
    }
    if (
      target.id === "search" &&
      e.key === "Enter" &&
      (this.tab === "Foto" || this.tab === "Tinjau") &&
      this.query.trim()
    ) {
      e.preventDefault();
      if (this.matches.length === 1)
        this.choose(this.matches[0], this.tab === "Tinjau");
      else if (this.matches.length > 1)
        this.notice = "Beberapa hasil cocok. Pilih NIK yang tepat.";
      return;
    }
    if (
      !this.active ||
      target.closest("button,input,select,textarea,[contenteditable]") ||
      this.drawer
    )
      return;
    if (e.key === "Enter" && this.synced) this.finish(true);
    else if (e.code === "Space" && this.frame && this.model)
      this.picture("capture");
    else if (e.key === "ArrowLeft" || e.key === "ArrowRight")
      this.step(e.key === "ArrowLeft" ? -1 : 1);
    else return;
    e.preventDefault();
  }
}
export class View {
  u = inject(Session);
}
