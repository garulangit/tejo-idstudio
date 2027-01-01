import { Component, Input } from "@angular/core";
import { FormsModule } from "@angular/forms";
import { View } from "./session";

const paths: Record<string, string> = {
  folder:
    "M2 6Q2 4 4 4H9L12 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18ZM2 10H22",
  people:
    "M15 20V18Q15 14 8 14Q2 14 2 18V20M12 7A4 4 0 1 1 4 7A4 4 0 1 1 12 7M16 4Q22 7 16 11M18 14Q22 15 22 20",
  camera:
    "M2 9Q2 7 4 7H7L9 4H15L17 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18ZM16 13A4 4 0 1 1 8 13A4 4 0 1 1 16 13",
  proof: "M13 4H3V21H20V12M8 10L12 14L22 3M8 17H14",
  print: "M6 8V3H18V8M6 17H2V8H22V17H18M6 14H18V21H6ZM17 11H19",
  settings:
    "M3 6H8M12 6H21M3 12H14M18 12H21M3 18H6M10 18H21M8 4H12V8H8ZM14 10H18V14H14ZM6 16H10V20H6Z",
  backup: "M3 10A9 9 0 1 1 5 18M3 4V10H9M12 7V12L16 14",
  help: "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M9 9C9 5 16 6 15 10Q15 11 12 13V14M12 17V17.3",
  about: "M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 11V17M12 7V7.4",
  fold: "M3 4H21V20H3ZM9 4V20M17 9L14 12L17 15",
  ok: "M4 12L9 17L20 6",
  warn: "M12 3L22 20H2ZM12 9V13M12 16V16.2",
  plus: "M5 12H19M12 5V19",
  down: "M12 3V15M7 10L12 15L17 10M4 15V20H20V15",
  search: "M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21",
  next: "M9 5L16 12L9 19",
  back: "M15 5L8 12L15 19",
  image: "M3 4H21V20H3ZM3 17L9 11L13 15L16 12L21 17M15 8H16",
  sun: "M12 2V4M12 20V22M2 12H4M20 12H22M5 5L6.5 6.5M17.5 17.5L19 19M19 5L17.5 6.5M5 19L6.5 17.5M17 12A5 5 0 1 1 7 12A5 5 0 1 1 17 12",
  moon: "M20 15A9 9 0 0 1 9 3A9 9 0 1 0 20 15Z",
  close: "M6 6L18 18M18 6L6 18",
};
@Component({
  selector: "tj-icon",
  template:
    '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path [attr.d]="paths[name]"/></svg>',
})
export class Icon {
  paths = paths;
  @Input() name = "";
}

@Component({
  selector: "tj-formats",
  imports: [Icon],
  template: ` <div class="formats">
    <h3>Format data</h3>
    @for (kind of ["Master-Karyawan", "Photo-Merge"]; track kind) {
      <div class="inline">
        <span>{{ kind === "Photo-Merge" ? "Photo Merge" : "Master kru" }}</span>
        @for (f of u.info.formats; track f) {
          @if (f.startsWith(kind)) {
            <button
              [attr.aria-label]="'Unduh ' + f"
              (click)="u.call('format', { format: f })"
            >
              <tj-icon name="down" />{{ f.endsWith(".csv") ? "CSV" : "XLSX" }}
            </button>
          }
        }
      </div>
    }
  </div>`,
})
export class Formats extends View {}

@Component({
  selector: "tj-batch",
  imports: [Icon, Formats],
  templateUrl: "batch.html",
})
export class Batch extends View {}
@Component({
  selector: "tj-crew",
  imports: [FormsModule, Icon],
  templateUrl: "crew.html",
})
export class CrewList extends View {
  toggle(n: string) {
    this.u.selection = this.u.selection.includes(n)
      ? this.u.selection.filter((x) => x !== n)
      : [...this.u.selection, n];
  }
}
@Component({
  selector: "tj-camera",
  imports: [FormsModule],
  templateUrl: "camera.html",
})
export class Camera extends View {}
@Component({
  selector: "tj-review",
  imports: [FormsModule, Icon, Camera],
  templateUrl: "review.html",
})
export class Review extends View {}
@Component({
  selector: "tj-export",
  imports: [FormsModule, Icon, CrewList],
  templateUrl: "export.html",
})
export class ExportPanel extends View {
  readonly designs = [
    { key: "idcard", label: "ID Card", detail: "Depan per kru" },
    { key: "idboard", label: "ID Board", detail: "Per kru" },
    { key: "belakang", label: "Belakang", detail: "Satu master" },
  ];
  readonly formats = ["pdf", "jpg", "png"];
  readonly collections = [
    { key: "gabungan-idcard", label: "ID Card depan" },
    { key: "gabungan-idboard", label: "ID Board" },
    {
      key: "dupleks",
      label: "Dupleks",
      detail: "Depan dan belakang bergantian",
    },
  ];
  readonly keys = [
    ...this.designs.flatMap((d) => this.formats.map((f) => d.key + "-" + f)),
    ...this.collections.map((d) => d.key),
  ];
  readonly storage = "tejo-export-outputs";
  plan: {
    count: number;
    total: number;
    snapshot: string;
    estimates: Record<string, number>;
  } = { count: 0, total: 0, snapshot: "", estimates: {} };
  outputs = ["idcard-pdf"];
  partial = false;

  get files() {
    return this.outputs.reduce(
      (n, key) => n + (/^id(card|board)-/.test(key) ? this.plan.count : 1),
      1,
    );
  }
  get size() {
    const bytes = this.outputs.reduce(
      (n, k) => n + (this.plan.estimates[k] || 0),
      0,
    );
    const unit = bytes >= 1e9 ? 1e9 : 1e6;
    return (
      (bytes / unit).toLocaleString("id-ID", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }) + (unit === 1e9 ? " GB" : " MB")
    );
  }
  get onlyBack() {
    return (
      this.outputs.length > 0 &&
      this.outputs.every((k) => k.startsWith("belakang-"))
    );
  }
  get canExport() {
    return (
      this.outputs.length > 0 &&
      (this.plan.count === this.plan.total || this.partial) &&
      !this.u.busy
    );
  }
  toggle(key: string) {
    this.outputs = this.outputs.includes(key)
      ? this.outputs.filter((k) => k !== key)
      : [...this.outputs, key];
  }
  preset = "";
  async open(dialog: HTMLDialogElement) {
    if (dialog.open || this.u.exporting) return;
    const r = await this.u.call("plan", {
      mode: this.u.scope,
      selection: this.u.selection,
    });
    if (!r) return;
    if (!r.result.count) {
      this.u.err = "Belum ada hasil siap untuk pilihan ini";
      return;
    }
    this.plan = r.result;
    this.partial = false;
    this.outputs = ["idcard-pdf"];
    try {
      const saved = JSON.parse(localStorage.getItem(this.storage) || "null");
      if (
        Array.isArray(saved) &&
        saved.length &&
        saved.every((k) => this.keys.includes(k))
      ) {
        this.outputs = this.keys.filter((k) => saved.includes(k));
      }
    } catch {
      /* Tetap gunakan PDF ketika preferensi tidak dapat dibaca. */
    }
    if (this.preset)
      this.outputs =
        this.preset === "paket"
          ? ["idcard-jpg", "idboard-jpg", "belakang-jpg"]
          : [this.preset + "-jpg"];
    dialog.showModal();
  }
  async submit(dialog: HTMLDialogElement) {
    if (!this.canExport || !dialog.open) return;
    dialog.close();
    if (await this.u.send(this.plan, this.outputs)) {
      try {
        if (!this.preset)
          localStorage.setItem(this.storage, JSON.stringify(this.outputs));
      } catch {
        this.u.notice += " · Pilihan format tidak tersimpan.";
      }
    }
    this.u.focus("exportButton");
  }
}
