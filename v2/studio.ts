import { Center } from "./center";
import "zone.js";
import { Editor } from "./editor";
import { Component, HostListener } from "@angular/core";
import { bootstrapApplication } from "@angular/platform-browser";
import { FormsModule } from "@angular/forms";
import {
  Icon,
  Formats,
  Batch,
  CrewList,
  Camera,
  Review,
  ExportPanel,
} from "./parts";
import { View, steps, utilities } from "./session";

@Component({
  selector: "tj-studio",
  imports: [
    Center,
    Editor,
    FormsModule,
    Icon,
    Formats,
    Batch,
    CrewList,
    Camera,
    Review,
    ExportPanel,
  ],
  templateUrl: "studio.html",
})
class Studio extends View {
  steps = steps;
  utilities = utilities;
  icons = [
    "folder",
    "people",
    "camera",
    "proof",
    "print",
    "settings",
    "backup",
    "help",
    "about",
  ];
  modes = ["Kamera Live", "Foto Manual", "Photo Merge"];
  get notes() {
    const u = this.u,
      s = u.s;
    return s
      ? [
          s.sim ? "Latihan" : "Produksi",
          s.crew.length + " kru",
          s.crew.length - u.done + " belum foto",
          s.inbox.length + u.flagged + " perlu cek",
          "Desain cetak",
          u.ready + " siap cetak",
        ]
      : [
          "Mulai di sini",
          "Buka proyek",
          "Buka proyek",
          "Buka proyek",
          "Buka proyek",
          "Buka proyek",
        ];
  }
  get complete() {
    const s = this.u.s;
    return [
      !!s,
      !!s?.crew.length,
      !!s?.crew.length && s.crew.length === this.u.done,
      !!this.u.done && !this.u.flagged && !s?.inbox.length && !this.u.queued,
      false,
      !!this.u.done && s?.exported.length === s?.crew.length,
    ];
  }
  @HostListener("window:keydown", ["$event"]) key(e: KeyboardEvent) {
    this.u.key(e);
  }
  @HostListener("window:beforeunload", ["$event"]) close(e: BeforeUnloadEvent) {
    if (this.u.pendingWork) {
      e.preventDefault();
      e.returnValue = true;
    }
  }
}
bootstrapApplication(Studio).catch(console.error);
