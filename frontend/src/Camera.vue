<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import { Camera, Upload, FolderCheck } from "@lucide/vue";
import { useStudio, type Row, file64, wib } from "./store";
import Queue from "./Queue.vue";
import Review from "./Review.vue";
import Photo from "./Photo.vue";
const a = useStudio(),
  s = computed(() => a.s.session),
  shots = computed<Row[]>(() => a.s.shots),
  picked = ref(""),
  upload = ref<HTMLInputElement>(),
  items = ref<Row[]>([]),
  q = ref(""),
  bad = ref(false),
  limit = ref(12);
const gallery = computed(() =>
  items.value.filter(
    (r) =>
      (!bad.value || r.state === "quarantine") &&
      ((r.nik || "") + " " + (r.name || ""))
        .toLowerCase()
        .includes(q.value.toLowerCase()),
  ),
);
watch(
  () => [a.s.seq, a.page],
  async () => {
    if (a.page === "Galeri") items.value = await a.request("gallery");
  },
  { immediate: true },
);
const pinned = ref(false),
  shown = ref(""),
  copied = ref(false);
function select(id: string) {
  picked.value = id;
  pinned.value = true;
}
watch(
  () => [s.value.id, a.s.shots.at(-1)?.id],
  (_, old) => {
    const last = a.s.shots.at(-1)?.id || "";
    if (!old || old[0] !== s.value.id) {
      pinned.value = !!a.s.draft.pinned;
      picked.value =
        pinned.value && shots.value.some((x) => x.id === a.s.draft.capture_id)
          ? a.s.draft.capture_id
          : last;
    } else if (!pinned.value) picked.value = last;
  },
  { immediate: true },
);
watch(picked, () => (shown.value = ""));
async function copyPath() {
  try {
    await navigator.clipboard.writeText(a.info.incoming);
    copied.value = true;
  } catch {
    prompt("Salin lokasi Incoming", a.info.incoming);
  }
}
function keep() {
  const nik = prompt(
    "Biarkan foto ini di karantina? Ketik NIK kru aktif setelah memeriksa galeri.",
  );
  if (nik) a.act("acknowledge", { sid: s.value.id, id: a.s.conflict.id, nik });
}
async function manual(e: Event) {
  const el = e.target as HTMLInputElement,
    sid = s.value.id;
  if (
    confirm("Semua JPEG ini milik " + s.value.name + " · " + s.value.nik + "?")
  )
    for (const file of Array.from(el.files || []))
      await a.act("manual", { sid, file: await file64(file) });
  el.value = "";
}
function change(action: string) {
  if (
    action === "cancel" &&
    !confirm("Akhiri sesi tanpa persetujuan? Arsip tetap tersimpan.")
  )
    return;
  a.act("session_action", { sid: s.value.id, action });
}
function retake(nik: string) {
  const reason = prompt("Alasan foto ulang");
  if (reason)
    a.act(
      "retake",
      { id: a.s.people.find((p: Row) => p.nik === nik).id, reason },
      "Silakan panggil ulang di Presensi.",
    );
}
function link(id: string, action = "link") {
  const nik = prompt(
    "Periksa foto dan masukkan NIK " + s.value.name + " untuk menautkan.",
  );
  if (nik) a.act(action, { id, nik, sid: s.value.id });
}
function key(e: KeyboardEvent) {
  if (
    a.page !== "Studio" ||
    !shots.value.length ||
    document.querySelector("dialog[open]") ||
    (e.target as Element).matches("input,textarea,select")
  )
    return;
  const i = shots.value.findIndex((r) => r.id === picked.value);
  if (["ArrowRight", "ArrowLeft"].includes(e.key))
    select(
      shots.value[
        (i + shots.value.length + (e.key === "ArrowRight" ? 1 : -1)) %
          shots.value.length
      ].id,
    );
}
onMounted(() => window.addEventListener("keydown", key));
onUnmounted(() => window.removeEventListener("keydown", key));
</script>
<template>
  <section class="row">
    <FolderCheck :size="20" /><b>{{ a.s.watch }}</b
    ><small
      >JPEG terakhir {{ wib(a.s.last) }} · {{ a.s.pending }} transfer
      tertunda</small
    >
    <small>{{ a.s.quarantine }} karantina</small>
    <div class="grow"></div>
    <button @click="a.act('folder', { incoming: true })">Buka folder</button>
    <button @click="copyPath">
      {{ copied ? "Tersalin" : "Salin lokasi" }}
    </button>
    <button
      v-if="!s.id"
      @click="a.act('transfer_test', { start: !a.s.testing })"
    >
      {{ a.s.testing ? "Akhiri uji" : "Uji transfer" }}
    </button>
    <button @click="a.page = a.page === 'Studio' ? 'Galeri' : 'Studio'">
      {{ a.page === "Studio" ? "Buka galeri" : "Ke studio" }}
    </button>
    <small class="incoming">Incoming · {{ a.info.incoming }}</small>
    <p v-if="a.s.testing">
      {{
        a.s.tested
          ? "JPEG terbaca dan dipisahkan di karantina. Akhiri uji sebelum mulai."
          : "Arahkan EOS Utility ke folder di atas tanpa subfolder. Jepret satu JPEG uji dan tunggu."
      }}
    </p>
  </section>
  <template v-if="a.page === 'Studio'">
    <div class="studio">
      <Queue />
      <section v-if="!s.id" style="grid-column: 2/-1" class="empty">
        <Camera />
        <h2>Studio siap digunakan</h2>
        <p>
          Cari nama atau NIK di kiri. Cocokkan identitas, lalu pilih Hadir &amp;
          Mulai.
        </p>
      </section>
      <template v-else>
        <section>
          <div class="row">
            <h3>Pilih foto</h3>
            <span class="tag">{{ shots.length }} kandidat</span>
          </div>
          <div class="stage">
            <Photo
              v-if="picked"
              :key="picked"
              :id="picked"
              @loaded="shown = $event"
            />
            <p v-else>
              {{
                shots.length
                  ? "Pilih thumbnail di bawah"
                  : "Tunggu dua detik, lalu jepret melalui kamera atau EOS Utility."
              }}
            </p>
          </div>
          <small v-if="a.s.demo"
            >Nomor pola tes adalah urutan jepretan, bukan NIK.</small
          >
          <div class="strip">
            <button
              v-for="(r, i) in shots"
              :key="r.id"
              :aria-label="'Foto ' + (i + 1)"
              :class="{ primary: picked === r.id }"
              @click="select(r.id)"
            >
              <Photo :id="r.id" />
            </button>
          </div>
          <div class="row" v-if="s.state === 'active'">
            <button
              v-if="a.s.demo"
              :disabled="a.busy"
              @click="a.act('manual', { sid: s.id })"
            >
              <Camera />Simulasi jepret
            </button>
            <input
              ref="upload"
              type="file"
              multiple
              accept="image/jpeg"
              hidden
              @change="manual"
            />
            <details>
              <summary>Pemulihan</summary>
              <button @click="upload?.click()"><Upload />Impor JPEG</button>
            </details>
          </div>
        </section>
        <section>
          <h3>Identitas & desain</h3>
          <p>{{ s.nik }} · {{ s.name }}</p>
          <p v-if="s.state === 'interrupted'">
            Sesi terputus. Periksa galeri dan kartu memori sebelum melanjutkan.
          </p>
          <p v-if="s.state === 'draining'">
            Menunggu folder tenang. Jangan memotret dulu.
          </p>
          <template v-if="s.state === 'interrupted'">
            <button @click="change('resume')">Lanjutkan sesi</button>
            <button v-if="picked" @click="change('recover')">
              Pindahkan ke tinjauan
            </button>
          </template>
          <button
            v-if="s.state === 'review' || s.state === 'draining'"
            @click="change('resume')"
          >
            Lanjutkan pemotretan
          </button>
          <p v-if="a.s.pending">Menunggu JPEG selesai ditransfer…</p>
          <template v-if="a.s.conflict.id"
            ><p>
              Periksa foto ambigu di Galeri. Tautkan atau biarkan di karantina.
            </p>
            <Photo :id="a.s.conflict.id" v-if="a.s.conflict.available" /><button
              @click="keep"
            >
              Tetap di karantina
            </button></template
          >
          <Review
            v-if="picked && ['active', 'review'].includes(s.state)"
            :key="s.id"
            :id="picked"
            :pinned="pinned"
            :visible="shown === picked"
          />
          <p v-else-if="!picked">
            Kartu dan Board muncul otomatis setelah JPEG diterima.
          </p>
          <button style="margin-top: 12px" @click="change('cancel')">
            Batalkan sesi
          </button>
        </section></template
      >
    </div></template
  >
  <template v-else>
    <section class="row">
      <input v-model="q" placeholder="Cari nama atau NIK" /><label
        ><input v-model="bad" type="checkbox" /> Karantina</label
      ><small>{{ gallery.length }} berkas</small>
    </section>
    <div class="gallery">
      <section v-for="r in gallery.slice(0, limit)" :key="r.id">
        <Photo v-if="r.available" :id="r.id" />
        <h3>{{ r.name || "Tidak tertaut" }}</h3>
        <small>{{ r.nik }} · {{ wib(r.seen_utc) }} WIB</small>
        <p>
          {{
            r.revoked_utc
              ? "Versi lama"
              : r.approved_utc
                ? "Disetujui"
                : r.reason || "Kandidat"
          }}
        </p>
        <button
          v-if="
            r.available &&
            s.state === 'active' &&
            r.nik === s.nik &&
            r.session_id !== s.id
          "
          @click="link(r.id, 'reuse')"
        >
          Pakai lagi untuk {{ s.nik }}
        </button>
        <button v-if="r.approved_utc && !r.revoked_utc" @click="retake(r.nik)">
          Foto ulang
        </button>
        <button
          v-if="
            r.state === 'quarantine' &&
            r.reason !== 'Uji transfer' &&
            r.available &&
            s.state === 'active'
          "
          @click="link(r.id)"
        >
          Tautkan ke {{ s.nik }}
        </button>
      </section>
    </div>
    <p v-if="!gallery.length">Belum ada foto untuk ditampilkan.</p>
    <button v-if="gallery.length > limit" @click="limit += 12">
      Lihat lainnya
    </button>
  </template>
</template>
