<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useStudio, type Row } from "./store";
const a = useStudio(),
  m = ref<Row>(),
  version = ref(1),
  kind = ref("front"),
  name = ref("KRU UJI"),
  proof = ref<Row>();
const t = computed(() => m.value?.templates[kind.value]);
async function load(id?: number) {
  const r = await a.request("template", { version: id });
  m.value = r.mapping;
  if (!id) version.value = r.version;
  proof.value = undefined;
}
async function apply(save = false) {
  proof.value = await a.act(
    "calibrate",
    { version: version.value, name: name.value, mapping: m.value, save },
    save ? "Versi baru tersimpan. Tinjau ulang hasil lama." : "",
  );
  if (proof.value && save) await load();
}
onMounted(() => load());
</script>
<template>
  <div class="pair" v-if="t">
    <section>
      <h2>KruID 2027 · v{{ version }}</h2>
      <p>Koordinat dalam pt dari kiri atas. Master PDF tidak diubah.</p>
      <div class="row">
        <button
          v-for="k in ['front', 'board']"
          @click="kind = k"
          :class="{ primary: kind === k }"
        >
          {{ k === "front" ? "Kartu" : "Board" }}
        </button>
      </div>
      <label
        >Area foto · x, y, lebar, tinggi
        <div class="numbers">
          <input
            type="number"
            step="any"
            v-for="(_, i) in t.photo.inner"
            v-model.number="t.photo.inner[i]"
          /></div
      ></label>
      <label v-if="kind === 'board'"
        >Garis bingkai<input
          type="number"
          step="any"
          v-model.number="t.photo.stroke_pt"
      /></label>
      <details v-for="f in t.fields">
        <summary>
          {{
            ({ name: "Nama", position: "Jabatan", nik: "NIK" } as Row)[f.key]
          }}
        </summary>
        <div class="pair">
          <label
            v-for="(label, k) in {
              center_x: 'Tengah X',
              baseline_y: 'Baseline Y',
              size_pt: 'Ukuran',
            }"
            >{{ label }}<input type="number" step="any" v-model.number="f[k]"
          /></label>
          <label
            >Font<select v-model="f.font_key">
              <option
                v-for="key in kind === 'board'
                  ? ['impact']
                  : ['poppins_bold', 'poppins_regular']"
                :value="key"
              >
                {{ m?.fonts[key].name }}
              </option>
            </select></label
          >
        </div>
        <label
          v-for="(label, k) in {
            safe_box: 'Batas x, y, lebar, tinggi',
            cmyk: 'Warna CMYK (0–1)',
          }"
          >{{ label }}
          <div class="numbers">
            <input
              v-for="(_, i) in f[k]"
              type="number"
              step="any"
              v-model.number="f[k][i]"
            /></div
        ></label>
      </details>
      <div class="row toolbar">
        <button @click="load()">Urungkan</button
        ><button @click="load(1)">Bawaan</button
        ><button v-if="version > 1" @click="load(version - 1)">
          Versi lalu
        </button>
      </div>
    </section>
    <section>
      <h2>Uji tata letak</h2>
      <label>Nama cetak<input v-model="name" /></label>
      <div class="row">
        <button @click="apply()">Pratinjau</button
        ><button class="primary" @click="apply(true)">Simpan versi baru</button>
      </div>
      <p>Contoh simulasi memakai Oswald. Periksa hasil Impact di produksi.</p>
      <img class="proof" v-if="proof" :src="proof[kind].image" />
    </section>
  </div>
</template>
