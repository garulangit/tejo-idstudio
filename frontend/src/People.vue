<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import {
  FileSpreadsheet,
  UserPlus,
  ChevronLeft,
  ChevronRight,
  Search,
  Camera,
  Users,
  UserCheck,
  Clock3,
  Printer,
  TriangleAlert,
  CheckCheck,
} from "@lucide/vue";
import { useStudio, status, wib, file64, ready, type Row } from "./store";
const a = useStudio(),
  q = ref(""),
  page = ref(0),
  filter = ref(""),
  sel = ref<number[]>([]),
  dlg = ref<HTMLDialogElement>(),
  form = ref<Row>({}),
  batch = ref<Row>(),
  history = ref<Row[]>([]),
  search = ref<HTMLInputElement>();
const fields = {
  nik: "NIK",
  name: "Nama",
  position: "Jabatan",
  operator: "Operator",
  division: "Divisi",
  print_name: "Nama Cetak",
};
const tests: Record<string, (p: Row) => any> = {
  Hadir: (p) => p.aid,
  Menunggu: (p) => p.state === "waiting",
  "Di studio": (p) => ["review", "shooting"].includes(p.state),
  Disetujui: (p) => p.approval,
  "Siap cetak": ready,
  "Perlu tinjau": (p) =>
    p.stale || p.output === "failed" || p.operator !== "AMI",
  "Belum hadir": (p) => !p.aid,
  Dilewati: (p) => p.state === "skipped",
  Nonaktif: (p) => !p.active,
};
const icons = [UserCheck, Clock3, Camera, CheckCheck, Printer, TriangleAlert];
const people = computed<Row[]>(() => a.s.people ?? []),
  list = computed(() =>
    people.value.filter(
      (p) =>
        (!filter.value || tests[filter.value](p)) &&
        (p.name + " " + p.nik + " " + p.operator)
          .toLowerCase()
          .includes(q.value.trim().toLowerCase()),
    ),
  ),
  visible = computed(() =>
    list.value.slice(page.value * 10, page.value * 10 + 10),
  ),
  valid = computed(() => batch.value?.rows.filter((r: Row) => !r.error).length);
watch([q, filter, () => a.page], () => {
  sel.value = [];
  page.value = 0;
});
function key(e: KeyboardEvent) {
  if (e.key === "F2" && !dlg.value?.open) search.value?.focus();
}
onMounted(() => window.addEventListener("keydown", key));
onUnmounted(() => window.removeEventListener("keydown", key));
async function edit(p: Row = { active: 1, operator: "AMI" }) {
  batch.value = undefined;
  form.value = { ...p };
  history.value = p.id ? await a.request("history", { id: p.id }) : [];
  dlg.value?.showModal();
}
async function upload(e: Event) {
  const el = e.target as HTMLInputElement;
  if (!el.files?.length) return;
  const file = await file64(el.files[0]);
  el.value = "";
  batch.value = await a.act("preview_import", { file });
  if (batch.value) dlg.value?.showModal();
}
async function save() {
  dlg.value?.close();
  const ok = batch.value
    ? await a.act(
        "commit_import",
        { id: batch.value.id },
        valid.value + " baris diproses",
      )
    : await a.act("save", { person: form.value }, "Data tersimpan");
  if (!ok) dlg.value?.showModal();
}
async function bulk() {
  if (
    confirm(
      "Hadir sesuai urutan berikut (" +
        sel.value.length +
        ")?\n" +
        sel.value
          .map((id) => people.value.find((p) => p.id === id)?.nik)
          .join(", "),
    ) &&
    (await a.act("checkin", { ids: sel.value }))
  )
    sel.value = [];
}
const today = computed(
  () =>
    people.value.filter((p) => p.aid).length +
    " hadir · " +
    people.value.filter((p) => p.photo_day === a.s.day).length +
    " foto tersimpan · " +
    people.value.filter((p) => p.state === "waiting").length +
    " menunggu",
);
async function finish() {
  if (
    confirm(
      today.value + "\nJadwalkan backup? Antrean dan sesi tetap tersimpan.",
    ) &&
    (await a.act("schedule", { kind: "backup" }))
  )
    a.page = "Pengaturan";
}
async function start(p: Row) {
  if (
    confirm(
      "Mulai foto " + p.nik + " · " + p.name + " · " + p.position + "?",
    ) &&
    (await a.act("start", { id: p.aid, revision: p.revision }))
  )
    a.page = "Studio";
}
</script>
<template>
  <section v-if="a.page === 'Dashboard'">
    <div class="row">
      <h2>Hari ini · {{ a.s.day }} WIB</h2>
      <div class="grow"></div>
      <button @click="finish">Selesai hari ini</button>
    </div>
    <p>{{ today }} · {{ a.s.previous.length }} tertunda dari hari sebelumnya</p>
    <h3>Total kegiatan · {{ people.length }} kru</h3>
    <p>
      {{ people.filter((p) => !p.approval).length }} belum foto ·
      {{ people.filter((p) => p.approval).length }} foto tersimpan ·
      {{ people.filter(ready).length }} siap cetak ·
      {{ people.filter((p) => p.stale || p.state === "review").length }} perlu
      ditinjau ·
      {{
        people.filter((p) => ["queued", "working"].includes(p.output)).length
      }}
      render tertunda ·
      {{ people.filter((p) => p.output === "failed").length }} gagal
    </p>
  </section>
  <div v-if="a.page === 'Dashboard'" class="stats">
    <button
      v-for="(icon, i) in icons"
      @click="filter = Object.keys(tests)[i]"
      :class="{ primary: filter === Object.keys(tests)[i] }"
    >
      <component :is="icon" />{{ Object.keys(tests)[i]
      }}<strong>{{ people.filter(Object.values(tests)[i]).length }}</strong>
    </button>
  </div>
  <section>
    <div class="row">
      <h2>{{ a.page === "Karyawan" ? "Data karyawan" : "Daftar kru" }}</h2>
      <small>{{ people.length }} karyawan</small>
      <div class="grow"></div>
      <button @click="edit()"><UserPlus />Tambah</button>
      <input
        type="file"
        accept=".xlsx"
        hidden
        id="xlsx"
        @change="upload"
      /><button
        class="primary"
        @click="($refs.file as HTMLLabelElement).click()"
      >
        <FileSpreadsheet />Impor Excel</button
      ><label ref="file" for="xlsx" hidden></label>
    </div>
    <div class="row toolbar">
      <Search :size="17" /><input
        class="grow"
        ref="search"
        placeholder="Cari nama, NIK, atau operator   ·   F2"
        v-model="q"
      /><select v-model="filter">
        <option value="">Semua status</option>
        <option v-for="(_, k) in tests">{{ k }}</option>
      </select>
      <button v-if="sel.length" class="primary" @click="bulk">
        Hadir ({{ sel.length }})
      </button>
    </div>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th>
              <input
                aria-label="Pilih halaman"
                type="checkbox"
                :checked="!!sel.length"
                @change="
                  sel = sel.length
                    ? []
                    : visible.filter((p) => !p.aid && p.active).map((p) => p.id)
                "
              />
            </th>
            <th>No.</th>
            <th>Karyawan</th>
            <th>Jabatan</th>
            <th>Hadir</th>
            <th>Status</th>
            <th>Aksi</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in visible" :key="p.id">
            <td>
              <input
                type="checkbox"
                :aria-label="p.nik"
                v-model="sel"
                :value="p.id"
                :disabled="!!p.aid || !p.active"
              />
            </td>
            <td>{{ p.queue_no || "—" }}</td>
            <td>
              <button class="link" @click="edit(p)">{{ p.name }}</button><small
                >{{ p.nik }} · {{ p.operator }}</small
              >
            </td>
            <td>{{ p.position }}</td>
            <td>{{ wib(p.arrived_utc) }}</td>
            <td>
              <span class="tag">{{
                !p.active ? "Nonaktif" : status[p.state] || "Belum hadir"
              }}</span>
            </td>
            <td>
              <fieldset class="row" v-if="p.active" :disabled="a.busy">
                <button
                  v-if="!p.aid"
                  @click="a.act('checkin', { ids: [p.id] })"
                >
                  + Hadir
                </button>
                <template
                  v-if="
                    ['waiting', 'called', 'skipped', 'retake'].includes(p.state)
                  "
                >
                  <button
                    v-if="p.state !== 'called'"
                    @click="a.act('queue', { id: p.aid, state: 'called' })"
                  >
                    {{ p.state === "skipped" ? "Panggil ulang" : "Panggil" }}
                  </button>
                  <button v-else class="primary" @click="start(p)">
                    Mulai foto
                  </button>
                  <button
                    v-if="p.state !== 'skipped'"
                    @click="a.act('queue', { id: p.aid, state: 'skipped' })"
                  >
                    Lewati
                  </button></template
                >
                <button
                  v-else-if="p.aid"
                  @click="a.page = p.state === 'done' ? 'Galeri' : 'Studio'"
                >
                  {{ p.state === "done" ? "Galeri" : "Studio" }}
                </button>
              </fieldset>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="!list.length" class="empty">
      <Users />
      <h3>
        {{ people.length ? "Kru tidak ditemukan" : "Belum ada karyawan" }}
      </h3>
      <p>
        {{
          people.length
            ? "Coba nama lain atau ubah filter."
            : "Impor Excel atau tambahkan karyawan untuk memulai presensi."
        }}
      </p>
    </div>
    <div class="row">
      <small>{{ list.length }} hasil · Halaman {{ page + 1 }}</small>
      <div class="grow"></div>
      <button aria-label="Sebelumnya" :disabled="!page" @click="page--">
        <ChevronLeft /></button
      ><button
        aria-label="Berikutnya"
        :disabled="(page + 1) * 10 >= list.length"
        @click="page++"
      >
        <ChevronRight />
      </button>
    </div>
  </section>
  <dialog ref="dlg">
    <form @submit.prevent="save">
      <template v-if="batch"
        ><h2>Tinjau impor</h2>
        <p>
          {{ valid }} valid · {{ batch.rows.length - valid }} ditolak ·
          {{
            batch.rows.filter((r: Row) => Object.keys(r.changes || {}).length)
              .length
          }}
          koreksi
        </p>
        <div style="max-height: 50vh; overflow: auto">
          <p v-for="r in batch.rows">
            Baris {{ r.line }} · {{ r.person?.nik }} {{ r.person?.name }}
            {{ r.error || (r.existing ? "Terdaftar" : "Baru")
            }}<b v-for="(v, k) in r.changes">
              · {{ fields[k as keyof typeof fields] }} {{ v }} →
              {{ r.person[k] }}</b
            >
          </p>
        </div></template
      >
      <template v-else
        ><h2>{{ form.id ? "Koreksi karyawan" : "Tambah karyawan" }}</h2>
        <div class="pair">
          <label v-for="(label, k, i) in fields"
            >{{ label
            }}<input
              v-model="form[k]"
              :disabled="!!form.id && k === 'nik'"
              :required="i < 4"
          /></label>
        </div>
        <label
          ><input
            type="checkbox"
            v-model="form.active"
            :true-value="1"
            :false-value="0"
          />
          Aktif</label
        >
        <details>
          <summary>Riwayat</summary>
          <p v-for="r in history">
            {{
              new Date(r.at_utc).toLocaleString("id-ID", {
                timeZone: "Asia/Jakarta",
              })
            }}
            · {{ r.event }} {{ r.detail }}
          </p>
        </details></template
      >
      <p v-if="a.error">{{ a.error }}</p>
      <div class="row toolbar">
        <button type="button" @click="dlg?.close()">Batal</button
        ><button class="primary" :disabled="batch && !valid">
          {{ batch ? "Impor baris valid" : "Simpan" }}
        </button>
      </div>
    </form>
  </dialog>
</template>
