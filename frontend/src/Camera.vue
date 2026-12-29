<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import { Camera, Upload, FolderCheck } from "@lucide/vue";
import { useStudio, type Row, file64, wib } from "./store";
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
watch(
  () => s.value.id,
  () => (picked.value = ""),
);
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
    (e.target as Element).matches("input,textarea,select")
  )
    return;
  const i = shots.value.findIndex((r) => r.id === picked.value);
  if (["ArrowRight", "ArrowLeft"].includes(e.key))
    picked.value =
      shots.value[
        (i + shots.value.length + (e.key === "ArrowRight" ? 1 : -1)) %
          shots.value.length
      ].id;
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
    <div class="grow"></div>
    <button @click="a.page = a.page === 'Studio' ? 'Galeri' : 'Studio'">
      {{ a.page === "Studio" ? "Buka galeri" : "Ke studio" }}
    </button>
  </section>
  <template v-if="a.page === 'Studio'">
    <div class="studio">
      <section>
        <h3>Antrean</h3>
        <div v-if="s.id" class="ticket">
          <b>#{{ s.queue_no }}</b>
          <h3>{{ s.name }}</h3>
          {{ s.nik }} · {{ s.operator }}<br />{{ s.position }}
        </div>
        <p
          v-for="p in a.s.people
            .filter((p: Row) =>
              ['called', 'waiting', 'retake'].includes(p.state),
            )
            .slice(0, 5)"
        >
          #{{ p.queue_no }} · {{ p.name }}<small>{{ p.nik }}</small>
        </p>
        <button @click="a.page = 'Presensi'">Ke presensi</button>
      </section>
      <section v-if="!s.id" style="grid-column: 2/-1" class="empty">
        <Camera />
        <h2>Studio siap digunakan</h2>
        <p>Panggil kru di Presensi, cocokkan NIK, lalu pilih Mulai foto.</p>
      </section>
      <template v-else>
        <section>
          <div class="row">
            <h3>Pilih foto</h3>
            <span class="tag">{{ shots.length }} kandidat</span>
          </div>
          <div class="stage">
            <Photo v-if="picked" :id="picked" />
            <p v-else>
              {{
                shots.length
                  ? "Pilih thumbnail di bawah"
                  : "Menunggu JPEG · Periksa folder EOS Utility"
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
              @click="picked = r.id"
            >
              <Photo :id="r.id" />
            </button>
          </div>
          <div class="row" v-if="s.state === 'active'">
            <button v-if="a.s.demo" @click="a.act('manual', { sid: s.id })">
              <Camera />Simulasi jepret
            </button>
            <input
              ref="upload"
              type="file"
              multiple
              accept="image/jpeg"
              hidden
              @change="manual"
            /><button @click="upload?.click()"><Upload />Impor JPEG</button>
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
          <p>
            Pastikan setiap foto berasal dari kru ini. Kamera tidak terdeteksi
            langsung.
          </p>
          <button
            v-if="s.state === 'active'"
            class="primary"
            :disabled="!picked"
            @click="change('drain')"
          >
            Tinjau desain
          </button>
          <button v-else @click="change('resume')">Lanjutkan pemotretan</button>
          <Review v-if="s.state === 'review' && picked" :id="picked" />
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
          v-if="r.state === 'quarantine' && r.available && s.state === 'active'"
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
