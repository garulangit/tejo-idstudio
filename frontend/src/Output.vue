<script setup lang="ts">
import { computed, ref, onMounted, onUnmounted } from "vue";
import { useStudio, status, ready, type Row } from "./store";
import { Archive, FileSpreadsheet, FolderOpen, ShieldCheck } from "@lucide/vue";
const a = useStudio(),
  proof = ref<Row>(),
  dialog = ref<HTMLDialogElement>(),
  loaded = ref(false),
  day = ref(""),
  fresh = ref(false),
  q = ref(""),
  formats = ref(["pdf", "jpg", "png"]),
  duplex = ref(false),
  back = ref(false),
  filter = ref("Semua"),
  sel = ref<number[]>([]),
  file = ref(""),
  name = ref(""),
  recap = ref("");
const rows = computed<Row[]>(() =>
  a.s.people.filter(
    (r: Row) =>
      (!day.value || r.photo_day === day.value) &&
      (!fresh.value || !r.shipped) &&
      (r.name + " " + r.nik).toLowerCase().includes(q.value.toLowerCase()) &&
      (filter.value === "Semua" ||
        (filter.value === "Siap"
          ? ready(r)
          : filter.value === "Gagal"
            ? r.output === "failed"
            : !ready(r))),
  ),
);
const ids = computed(() =>
  rows.value
    .filter((r) => ready(r) && (!sel.value.length || sel.value.includes(r.id)))
    .map((r) => r.id),
);
const versions = computed(() =>
  Array.from(
    new Set(
      rows.value
        .filter((r) => ids.value.includes(r.id))
        .map((r) => r.board_version),
    ),
  ),
);
async function revise(r: Row) {
  const res = await a.act("board_revision", { job: r.job });
  if (res) {
    loaded.value = false;
    proof.value = { ...res, job: r.job, nik: r.nik, name: r.name };
    dialog.value?.showModal();
  }
}
async function saveBoard() {
  if (
    loaded.value &&
    (await a.act(
      "board_revision",
      { job: proof.value?.job, token: proof.value?.token },
      "Revisi Board masuk antrean.",
    ))
  )
    dialog.value?.close();
}
async function pack() {
  const partial = ids.value.length !== a.s.people.length;
  if (
    confirm(
      (a.s.demo ? "SIMULASI · Dilarang cetak" : "Vendor") +
        "\nEkspor " +
        ids.value.length +
        " dari " +
        a.s.people.length +
        " kru (" +
        formats.value.join(", ") +
        ")?" +
        (versions.value.length > 1
          ? "\nPerhatian, versi Board bercampur."
          : "") +
        (partial ? "\nPaket parsial. Kru lain tidak disertakan." : ""),
    )
  )
    await a.act("schedule", {
      kind: "export",
      options: {
        ids: ids.value,
        fresh: fresh.value,
        expected: rows.value
          .filter((r) => ids.value.includes(r.id))
          .map((r) => r.job),
        formats: formats.value,
        duplex: duplex.value,
        partial,
        back_raster: back.value,
      },
    });
}
let timer: number;
onMounted(() => {
  timer = window.setInterval(() => {
    if (a.s.tasks.some((t: Row) => t.state === "working") && !a.busy)
      a.refresh().catch((e) => (a.error = String(e)));
  }, 2000);
});
onUnmounted(() => clearInterval(timer));
async function internal() {
  recap.value = await a.act("recap");
}
</script>
<template>
  <template v-if="a.page === 'Produksi'">
    <section>
      <div class="row">
        <h2>
          {{ a.s.demo ? "Paket uji · bukan untuk cetak" : "Ekspor vendor" }}
        </h2>
        <div class="grow"></div>
        <button @click="internal"><FileSpreadsheet />Rekap internal</button>
      </div>
      <p>{{ recap }}</p>
      <div class="row">
        <label>Hari tiket WIB <input type="date" v-model="day" /></label
        ><button @click="day = ''">Semua hari</button
        ><label><input type="checkbox" v-model="fresh" /> Belum diekspor</label>
      </div>
      <p>
        {{ a.s.people.length - ids.length }} dikecualikan · Versi template Board
        {{ versions.join(", ") || "—" }}
        {{
          versions.length > 1 ? "· Campuran versi, periksa sebelum ekspor" : ""
        }}
      </p>
      <dialog ref="dialog">
        <template v-if="proof">
          <h2>
            {{ proof.nik }} · {{ proof.name }} · Board v{{ proof.version }}
          </h2>
          <img class="proof" :src="proof.image" @load="loaded = true" />
          <p>Kartu tetap sama. Board baru disimpan sebagai versi terpisah.</p>
          <div class="row">
            <button @click="dialog?.close()">Batal</button>
            <button
              class="primary"
              :disabled="a.busy || !loaded"
              @click="saveBoard"
            >
              Setujui revisi Board
            </button>
          </div>
        </template>
      </dialog>
      <div class="row">
        <label v-for="f in ['pdf', 'jpg', 'png']"
          ><input type="checkbox" v-model="formats" :value="f" />
          {{ f.toUpperCase() }}</label
        ><label
          ><input
            type="checkbox"
            v-model="duplex"
            :disabled="!formats.includes('pdf')"
          />
          PDF dupleks</label
        ><label
          ><input type="checkbox" v-model="back" /> JPG & PNG belakang</label
        >
      </div>
      <div class="row">
        <button
          class="primary"
          :disabled="!formats.length || !ids.length"
          @click="pack"
        >
          <Archive />Ekspor {{ ids.length }} kru</button
        ><small
          >Perkiraan ruang kerja {{ ids.length * 15 }} MB ·
          {{
            sel.length ? "Pilihan pada filter" : "Semua yang siap pada filter"
          }}</small
        >
      </div>
    </section>
  </template>
  <section v-else>
    <h2>Cadangan & pemulihan</h2>
    <p>
      Cadangan terakhir ·
      {{
        a.s.lastBackup
          ? new Date(a.s.lastBackup).toLocaleString("id-ID", {
              timeZone: "Asia/Jakarta",
            }) + " WIB"
          : "Belum ada"
      }}
    </p>
    <p>{{ a.s.destination }} · Gunakan disk fisik terpisah.</p>
    <p>
      Impact
      {{ a.s.impact ? "terdeteksi" : "tidak ditemukan · produksi ditahan" }} ·
      {{ a.s.inventory }} berkas tambahan diinventarisasi.
    </p>
    <div class="row">
      <button class="primary" @click="a.act('schedule', { kind: 'backup' })">
        <ShieldCheck />Backup sekarang
      </button>
      <select
        :value="a.s.interval"
        @change="
          a.act('interval', {
            minutes: Number(($event.target as HTMLSelectElement).value),
          })
        "
      >
        <option v-for="m in [0, 15, 30, 60, 120]" :value="m">
          {{ m ? "Setiap " + m + " menit" : "Manual" }}
        </option>
      </select>
    </div>
    <p>
      Pulihkan ke kegiatan baru tanpa menimpa sumber. Pilih ZIP dari folder
      cadangan.
    </p>
    <div class="row">
      <select v-model="file">
        <option value="">Pilih cadangan</option>
        <option v-for="p in a.s.archives">{{ p }}</option></select
      ><input v-model="name" placeholder="Nama kegiatan baru" /><button
        :disabled="!name || !file"
        @click="a.act('schedule', { kind: 'restore', options: { file, name } })"
      >
        Pulihkan
      </button>
    </div>
  </section>
  <section>
    <div class="row">
      <h3>Aktivitas terbaru</h3>
      <div class="grow"></div>
      <button @click="a.act('folder')"><FolderOpen />Buka folder data</button>
    </div>
    <p v-if="!a.s.tasks.length">Belum ada ekspor atau cadangan.</p>
    <div v-for="t in a.s.tasks" class="activity">
      <div class="row">
        <b>{{
          (
            {
              backup: "Cadangan",
              export: "Ekspor",
              restore: "Pemulihan",
            } as Row
          )[t.kind]
        }}</b><small
          >{{
            new Date(t.created).toLocaleString("id-ID", {
              timeZone: "Asia/Jakarta",
            })
          }}
          WIB</small
        ><span class="tag"
          >{{ t.state === "ready" ? "Selesai" : status[t.state] }}
          {{ t.progress }}</span
        >
        <button
          v-if="['failed', 'paused'].includes(t.state)"
          @click="a.act('control', { id: t.id, action: 'resume' })"
        >
          Lanjutkan
        </button>
        <button
          v-if="t.kind === 'export' && ['working', 'queued'].includes(t.state)"
          @click="a.act('control', { id: t.id, action: 'pause' })"
        >
          Tunda
        </button>
      </div>
      <small>{{ t.result }}</small>
    </div>
  </section>
  <section v-if="a.page === 'Produksi'">
    <div class="row">
      <input v-model="q" placeholder="Nama atau NIK" /><select v-model="filter">
        <option v-for="f in ['Semua', 'Siap', 'Perlu tinjau', 'Gagal']">
          {{ f }}
        </option></select
      ><button v-if="sel.length" @click="sel = []">Hapus pilihan</button>
    </div>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th></th>
            <th>NIK</th>
            <th>Nama</th>
            <th>Status</th>
            <th>Aksi</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows">
            <td>
              <input
                type="checkbox"
                v-model="sel"
                :disabled="!ready(r)"
                :value="r.id"
              />
            </td>
            <td>{{ r.nik }}</td>
            <td>
              {{ r.name
              }}<small v-if="r.approval"
                >Sudah foto · {{ r.photo_day }} · v{{ r.board_version }}
                {{ r.shipped ? "· Diekspor" : "" }}</small
              >
            </td>
            <td>
              {{
                r.stale
                  ? "Tinjau ulang"
                  : status[r.output] || "Belum disetujui"
              }}<small>{{ r.error_code }}</small>
            </td>
            <td>
              <button v-if="r.output === 'ready'" @click="revise(r)">
                Revisi Board
              </button>
              <button
                v-if="r.job && !r.stale"
                @click="a.act('retry', { id: r.job })"
              >
                Render ulang
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
