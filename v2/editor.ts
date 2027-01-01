import { Component, HostListener, OnInit } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { View } from "./session";

@Component({
  selector: "tj-editor",
  imports: [FormsModule],
  templateUrl: "editor.html",
})
export class Editor extends View implements OnInit {
  library: any;
  spec: any;
  kind = "front";
  index = 0;
  person = 0;
  image = "";
  hint = "";
  art: any;
  zoom = 1;
  grid = true;
  snap = true;
  ratio = false;
  owners: string[] = [];
  subset = false;
  previous: string[] = [];
  next: string[] = [];
  drag: any;
  latest = "";
  version = "";
  proof = "";
  pages = [
    ["front", "ID Card"],
    ["back", "Belakang"],
    ["board", "ID Board"],
  ];
  fields = [
    "nama",
    "nama_cetak",
    "nik",
    "jabatan",
    "operator",
    "divisi",
    "uuid",
  ];
  labels: Record<string, string> = {
    field: "Teks isian",
    fixed: "Teks tetap",
    photo: "Foto",
    image: "Logo",
  };
  get people() {
    return this.u.s?.crew || [];
  }
  get owner() {
    return this.u.s?.owners[this.people[this.person]?.[0][0]];
  }
  get scale() {
    return Math.min(
      Math.max(180, window.innerHeight - 385) / this.page.h,
      Math.max(180, window.innerWidth - 735) / this.page.w,
    );
  }
  zoomId(viewport: HTMLElement) {
    this.grid = false;
    this.zoom = Math.min(8, 9 / this.scale);
    setTimeout(() => {
      viewport.scrollTop = viewport.scrollHeight;
      viewport.scrollLeft = viewport.scrollWidth;
    }, 30);
  }
  get page() {
    return this.spec.pages[this.kind];
  }
  get warnings() {
    const page = this.page;
    const messages: string[] = [];
    for (const l of page.layers) {
      if (l.hidden || l.type !== "field" || !l.value.includes("{uuid}"))
        continue;
      if (Math.min(l.x, l.y, page.w - l.x - l.w, page.h - l.y - l.h) < 1.99)
        messages.push("UUID dekat tepi · cek potongan saat cetak uji");
      if (l.pt < 4 || l.opacity < 0.4)
        messages.push("Periksa ukuran dan kontras UUID");
      for (const other of page.layers) {
        if (other === l || other.hidden) continue;
        if (
          l.x < other.x + other.w &&
          l.x + l.w > other.x &&
          l.y < other.y + other.h &&
          l.y + l.h > other.y
        )
          messages.push("UUID bertumpuk dengan " + this.labels[other.type]);
      }
    }
    return messages.join(" · ");
  }
  get layer() {
    return this.page.layers[this.index];
  }
  get serialized() {
    return JSON.stringify(this.spec);
  }
  async ngOnInit() {
    await this.refresh();
    if (!this.library) return;
    this.person = Math.max(
      0,
      this.people.findIndex((c) => !!c[2]),
    );
    const assigned = this.library.assigned[this.owner || ""];
    if (assigned && !this.library.draft) await this.open(assigned);
    else this.load(this.library.draft || this.library.default);
  }
  async refresh() {
    this.library = (await this.u.call("library"))?.result;
  }
  load(spec: any) {
    this.spec = structuredClone(spec);
    this.proof = "";
    this.previous = [];
    this.next = [];
    this.latest = this.serialized;
    this.u.layoutDirty = false;
    this.changeSide("front");
  }
  async changeSide(k: string) {
    this.kind = k;
    this.index = 0;
    this.image = "";
    this.art = null;
    this.zoom = 1;
    await this.preview();
  }
  async preview() {
    this.hint = "";
    this.proof = "";
    if (!this.owner) {
      this.hint = "Tambahkan kru untuk pratinjau.";
      return;
    }
    const state = this.serialized,
      kind = this.kind,
      uid = this.owner;
    const r = await this.u.call("layoutPreview", {
      spec: this.spec,
      kind,
      uid,
    });
    if (
      !r ||
      state !== this.serialized ||
      kind !== this.kind ||
      uid !== this.owner
    )
      return;
    this.image = "data:image/png;base64," + r.result.image;
    this.hint = r.result.missing
      ? "Kru belum difoto"
      : r.result.ppi < 300
        ? "Periksa resolusi " + r.result.ppi + " ppi"
        : "Pratinjau renderer";
    this.proof = state;
  }
  async choose(i: number) {
    this.person = (i + this.people.length) % this.people.length;
    this.image = "";
    await this.preview();
  }
  longest() {
    this.choose(
      this.people.reduce(
        (best, c, i) =>
          c[0][1].length > this.people[best][0][1].length ? i : best,
        0,
      ),
    );
  }
  changed() {
    if (this.latest === this.serialized) return;
    this.previous.push(this.latest);
    if (this.previous.length > 60) this.previous.shift();
    this.next = [];
    this.latest = this.serialized;
    this.u.layoutDirty = true;
    this.hint = "Perubahan belum dipratinjau";
  }
  travel(back: boolean) {
    const list = back ? this.previous : this.next;
    if (!list.length) return;
    (back ? this.next : this.previous).push(this.latest);
    this.latest = list.pop()!;
    this.spec = JSON.parse(this.latest);
    this.index = 0;
    this.u.layoutDirty = true;
    this.preview();
  }
  async newDesign(blank: boolean) {
    if (!(await this.discard())) return;
    const fresh = structuredClone(this.library.default);
    fresh.name = blank ? "Desain baru" : "Duplikat preset";
    if (blank)
      for (const k of this.pages) {
        fresh.pages[k[0]].asset = "blank";
      }
    this.load(fresh);
    this.u.layoutDirty = true;
  }
  async discard() {
    return (
      !this.u.layoutDirty ||
      (await this.u.ask("Tutup draf saat ini tanpa menyimpan?"))
    );
  }
  async open(id: string) {
    if (!(await this.discard())) return;
    if (!id) {
      this.load(this.library.default);
      return;
    }
    const r = await this.u.call("readLayout", { id });
    if (r) this.load(r.result);
  }
  async save(draft: boolean) {
    const r = await this.u.call("saveLayout", { draft, spec: this.spec });
    if (r) {
      this.u.layoutDirty = false;
      await this.refresh();
      this.u.notice = draft
        ? "Draf tersimpan"
        : "Versi tersimpan · " + r.result.slice(0, 10);
    }
  }
  async transfer(out: boolean) {
    if (!out && !(await this.discard())) return;
    const r = await this.u.call(
      out ? "exportLayout" : "importLayout",
      out ? { spec: this.spec } : {},
    );
    if (!r) return;
    if (out) this.u.notice = "Tersimpan · " + r.result;
    else {
      this.load(r.result);
      this.u.layoutDirty = true;
    }
  }
  async importArt(logo = false) {
    const r = await this.u.call("importArt");
    if (!r) return;
    const data = r.result;
    if (logo) {
      if (!data.pages[0].px) {
        this.u.err = "Gunakan PNG atau JPG untuk logo";
        return;
      }
      this.add("image", data.asset);
      return;
    }
    this.art = data;
  }
  setArt(info: any, i: number) {
    let w = info.w;
    if (info.px) w = Number(this.mm);
    if (!w) return;
    const h = (w * info.h) / info.w;
    Object.assign(this.page, { asset: this.art.asset, page: i, w, h });
    this.adjustId();
    if (
      this.kind !== "back" &&
      !this.page.layers.some((l: any) => l.type === "photo")
    )
      this.add("photo");
    this.art = null;
    this.changed();
    this.preview();
  }
  mm = 85;
  adjustId() {
    for (const item of this.page.layers) {
      if (item.value !== "{uuid}") continue;
      const w = Math.min(this.kind === "front" ? 30.5 : 46, this.page.w - 1.2);
      Object.assign(item, {
        x: this.page.w - w - 0.6,
        y: this.page.h - item.h - 0.1,
        w,
      });
    }
  }
  add(type: string, asset = "") {
    const item: any = { type, x: 4, y: 6, w: this.page.w - 8, h: 10 };
    if (type === "photo" || type === "image") {
      item.w = this.page.w * 0.35;
      item.h = this.page.h * 0.45;
      if (asset) item.asset = asset;
    } else
      Object.assign(item, {
        value: type === "field" ? "{nama_cetak}" : "Teks",
        pt: 13,
        min: 6,
        font: "Poppins",
        align: "center",
        color: "#131b24",
        opacity: 1,
        spacing: 0,
      });
    this.index = this.page.layers.push(item) - 1;
    this.changed();
  }
  edit(op: string) {
    const list = this.page.layers,
      i = this.index,
      l = this.layer;
    if (!l || l.locked) return;
    if (op === "copy") this.index = list.push(structuredClone(l)) - 1;
    else if (op === "delete") {
      list.splice(i, 1);
      this.index = 0;
    } else {
      list.splice(i, 1);
      this.index = op === "top" ? list.push(l) - 1 : (list.unshift(l), 0);
    }
    this.changed();
  }
  down(e: PointerEvent, i: number, resize = false) {
    e.stopPropagation();
    e.preventDefault();
    this.index = i;
    if (this.layer.locked) return;
    const el = e.currentTarget as HTMLElement;
    el.setPointerCapture(e.pointerId);
    this.drag = {
      start: structuredClone(this.layer),
      x: e.clientX,
      y: e.clientY,
      scale: el.closest(".sheet")!.getBoundingClientRect().width / this.page.w,
      resize,
    };
  }
  move(e: PointerEvent) {
    if (!this.drag) return;
    const { start, x, y, scale, resize } = this.drag;
    const round = (v: number) =>
      Math.round(v * (this.snap ? 2 : 100)) / (this.snap ? 2 : 100);
    const dx = (e.clientX - x) / scale,
      dy = (e.clientY - y) / scale;
    if (resize) {
      const w = Math.max(1, round(start.w + dx));
      this.layer.w = w;
      this.layer.h = this.ratio
        ? (w * start.h) / start.w
        : Math.max(1, round(start.h + dy));
    } else {
      this.layer.x = round(start.x + dx);
      this.layer.y = round(start.y + dy);
    }
  }
  end() {
    if (this.drag) {
      this.drag = null;
      this.changed();
    }
  }
  @HostListener("keydown", ["$event"]) key(e: KeyboardEvent) {
    if (
      !this.layer ||
      this.layer.locked ||
      (e.target as HTMLElement).matches("input,textarea,select")
    )
      return;
    if (e.key.startsWith("Arrow")) {
      e.preventDefault();
      e.stopPropagation();
      const k = ["ArrowLeft", "ArrowRight"].includes(e.key) ? "x" : "y";
      this.layer[k] +=
        (["ArrowLeft", "ArrowUp"].includes(e.key) ? -1 : 1) *
        (e.shiftKey ? 1 : 0.1);
      this.changed();
    }
  }
  toggle(n: string) {
    this.owners = this.owners.includes(n)
      ? this.owners.filter((x) => x !== n)
      : [...this.owners, n];
  }
  async apply(original = false) {
    if (this.subset && !this.owners.length) {
      this.u.err = "Pilih kru";
      return;
    }
    if (this.u.busy) return;
    if (!original && this.serialized !== this.proof) {
      await this.preview();
      if (this.proof !== this.serialized) return;
    }
    if (
      !original &&
      this.warnings &&
      !(await this.u.ask(this.warnings + ". Tetap periksa penerapan?"))
    )
      return;
    const a = {
      owners: this.subset ? this.owners : [],
      spec: original ? null : structuredClone(this.spec),
    };
    const r = await this.u.call("applyLayout", a);
    if (!r) return;
    if (r.result.issues.length) {
      this.u.err = r.result.issues.slice(0, 5).join(" • ");
      return;
    }
    const selected = this.subset
      ? this.owners
      : Object.keys(this.u.s?.owners || {}).map((n) => this.u.s!.owners[n]);
    const from = [
      ...new Set(
        selected.map(
          (n) => this.library.assigned[n]?.slice(0, 7) || "Preset 2.4",
        ),
      ),
    ];
    if (
      !(await this.u.ask(
        "Dari " +
          from.join(", ") +
          ". Terapkan " +
          (original ? "preset asli 2.4" : a.spec.name) +
          " ke " +
          r.result.count +
          " kru dan antrekan hasil baru? Pastikan crop dan UUID sudah diperiksa.",
      ))
    )
      return;
    const result = await this.u.call("applyLayout", {
      ...a,
      token: r.result.token,
    });
    if (result) {
      await this.refresh();
      this.u.notice = "Diterapkan · " + result.result.backup;
      this.u.layoutDirty = false;
      this.u.selection = [];
    }
  }
}
