<script setup lang="ts">
import { ref, onMounted } from "vue";
import {
  LayoutDashboard,
  Users,
  ClipboardCheck,
  Camera,
  Images,
  PanelsTopLeft,
  Printer,
  Settings,
  Sun,
  Moon,
  ArrowRight,
  ScanFace,
  X,
} from "@lucide/vue";
import { useStudio } from "./store";
import People from "./People.vue";
import CameraPanel from "./Camera.vue";
import TemplatePanel from "./Template.vue";
import OutputPanel from "./Output.vue";
import Bus from "./Bus.vue";
const a = useStudio(),
  name = ref("Identitas Kru 2027"),
  demo = ref(true),
  sample = ref(""),
  dark = ref(localStorage.theme === "dark");
const menu = {
  Dashboard: LayoutDashboard,
  Karyawan: Users,
  Presensi: ClipboardCheck,
  Studio: Camera,
  Galeri: Images,
  Template: PanelsTopLeft,
  Produksi: Printer,
  Pengaturan: Settings,
};
function openProject() {
  if (
    !a.health.problem ||
    confirm(
      "Lokasi sebelumnya bermasalah. Buka atau buat kegiatan di folder yang ditampilkan?",
    )
  )
    a.act("open", { name: name.value, demo: demo.value, create: true });
}
async function preview() {
  sample.value = await a.act("sample");
}
function theme() {
  document.documentElement.classList.toggle("dark", dark.value);
  localStorage.theme = dark.value ? "dark" : "light";
}
onMounted(() => {
  theme();
  a.act("health");
});
</script>
<template>
  <div
    v-if="a.error || a.notice"
    class="toast"
    role="alert"
    :class="{ err: a.error }"
  >
    {{ a.error || a.notice }}
    <button aria-label="Tutup" @click="a.error = a.notice = ''"><X /></button>
  </div>
  <div v-if="!a.s.project" class="landing">
    <section class="welcome">
      <div class="intro">
        <div class="brand"><span>TJ</span>ID Studio</div>
        <div>
          <small>TRANS JOGJA</small>
          <h1>Studio identitas<br />kru Trans Jogja</h1>
          <p>Presensi, foto, dan cetak kartu dalam satu ruang kerja lokal.</p>
        </div>
        <Bus />
      </div>
      <form @submit.prevent="openProject">
        <h2>Buka kegiatan</h2>
        <p role="alert" v-if="a.health.problem">{{ a.health.problem }}</p>
        <p>Pilih mode dan nama kegiatan. Semua data tersimpan di laptop ini.</p>
        <div class="row">
          <button
            v-for="m in [true, false]"
            type="button"
            :class="{ primary: demo === m }"
            @click="demo = m"
          >
            {{ m ? "Simulasi" : "Produksi" }}
          </button>
        </div>
        <label
          >Nama kegiatan<input required v-model="name" maxlength="50"
        /></label>
        <label
          >Folder data<small>{{ a.health.base }}</small></label
        >
        <template v-if="a.health.canPick">
          <small>Cadangan · {{ a.health.backup }}</small>
          <div class="row">
            <button type="button" @click="a.act('pick')">
              Pilih folder data
            </button>
            <button type="button" @click="a.act('pick', { backup: true })">
              Pilih cadangan
            </button>
          </div>
        </template>
        <button class="primary">Buka studio <ArrowRight /></button>
        <div v-if="a.health.projects?.length">
          <small>TERAKHIR DIBUKA</small
          ><button
            v-for="p in a.health.projects"
            type="button"
            @click="
              a.act('open', { name: p.slice(6), demo: p.startsWith('Uji') })
            "
          >
            {{ p }}
          </button>
        </div>
      </form>
    </section>
  </div>
  <div v-else class="shell">
    <nav>
      <div class="brand"><span>TJ</span>ID Studio</div>
      <small>TRANS JOGJA</small>
      <button
        v-for="(icon, key) in menu"
        :class="{ current: a.page === key }"
        @click="a.page = key"
      >
        <component :is="icon" />{{ key }}
      </button>
      <div class="grow"></div>
      <button
        @click="
          dark = !dark;
          theme();
        "
      >
        <component :is="dark ? Sun : Moon" />Mode
        {{ dark ? "terang" : "gelap" }}
      </button>
    </nav>
    <main>
      <header class="row">
        <div>
          <small>{{ a.s.project }}</small>
          <h1>{{ a.page }}</h1>
        </div>
        <div class="grow"></div>
        <span class="badge">{{
          a.s.demo ? "Simulasi" : "Produksi"
        }}</span><small>{{ a.s.day }} · WIB</small>
      </header>
      <section v-if="a.s.boardEdition === '1.0'" class="row">
        <div class="grow">
          <b>Board 1.1 tersedia</b
          ><small
            >Hasil lama tetap utuh. Kalibrasi Board kembali ke master
            revisi.</small
          >
        </div>
        <button
          :disabled="!!a.s.session.id"
          @click="a.act('upgrade_board', { version: a.s.templateVersion })"
        >
          Terapkan untuk pekerjaan baru
        </button>
      </section>
      <CameraPanel v-if="a.page === 'Studio' || a.page === 'Galeri'" />
      <TemplatePanel v-if="a.page === 'Template'" />
      <People v-if="['Dashboard', 'Presensi', 'Karyawan'].includes(a.page)" />
      <section v-if="a.page === 'Pengaturan'">
        <h2>Diagnostik lokal · Desktop 1.1</h2>
        <button
          @click="
            a.act(
              'forget',
              {},
              'Tutup aplikasi lalu buka kembali untuk memilih kegiatan lain.',
            )
          "
        >
          Pilih kegiatan lain saat buka ulang
        </button>
        <p>
          Board aktif {{ a.s.boardEdition }} · Template v{{
            a.s.templateVersion
          }}
        </p>
        <small>SHA-256 master Board 1.1 · {{ a.info.board }}</small>
        <p>
          {{ a.info.templates }} master terverifikasi ·
          {{ (a.info.free / 1e9).toFixed(1) }} GB tersedia
        </p>
        <p>Incoming · {{ a.info.incoming }}</p>
        <p>Cadangan · {{ a.s.destination }}</p>
        <button @click="preview()"><ScanFace />Uji kartu contoh</button
        ><img v-if="sample" :src="'data:image/png;base64,' + sample" />
      </section>
      <OutputPanel v-if="a.page === 'Pengaturan' || a.page === 'Produksi'" />
    </main>
  </div>
</template>
