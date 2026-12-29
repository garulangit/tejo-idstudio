<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from "vue";
import { useStudio, type Row } from "./store";
import Photo from "./Photo.vue";
const a = useStudio(),
  props = defineProps<{ id: string }>(),
  s = computed(() => a.s.session),
  side = ref("front"),
  crops = ref<Row>({}),
  warn = ref(""),
  result = ref<Row>(),
  dlg = ref<HTMLDialogElement>(),
  confirmed = ref(false);
const opt = computed(() => crops.value[side.value]);
async function reset() {
  const id = props.id;
  const res = await a.request("suggest", { id }).catch((e) => {
    a.error = String(e);
  });
  if (res && id === props.id) {
    warn.value = res.warn.join(" · ");
    crops.value = { front: { ...res.crop }, board: { ...res.crop } };
  }
}
watch(() => props.id, reset, { immediate: true });
watch(
  [crops, () => s.value.revision, () => props.id],
  () => {
    result.value = undefined;
    dlg.value?.close();
  },
  { deep: true },
);
async function preview() {
  const id = props.id,
    revision = s.value.revision,
    opts = JSON.stringify(crops.value);
  const r = await a.act("preview", { sid: s.value.id, id, crops: crops.value });
  if (
    r &&
    props.id === id &&
    s.value.revision === revision &&
    JSON.stringify(crops.value) === opts
  )
    result.value = r;
}
function open() {
  if (result.value) {
    confirmed.value = false;
    dlg.value?.showModal();
  } else preview();
}
function key(e: KeyboardEvent) {
  if (
    e.key === "Enter" &&
    e.ctrlKey &&
    !(e.target as Element).matches("input,select,textarea")
  )
    open();
}
onMounted(() => window.addEventListener("keydown", key));
onUnmounted(() => window.removeEventListener("keydown", key));
async function approve() {
  dlg.value?.close();
  await a.act(
    "approve",
    {
      sid: s.value.id,
      id: props.id,
      nik: s.value.nik,
      token: result.value?.token,
      confirmed: confirmed.value,
    },
    s.value.nik + " · " + s.value.name + " tersimpan. Render masuk antrean.",
  );
}
</script>
<template>
  <template v-if="opt">
    <div class="row">
      <button
        v-for="k in ['front', 'board']"
        @click="side = k"
        :class="{ primary: k === side }"
      >
        {{ k === "front" ? "Kartu" : "Board" }}
      </button>
    </div>
    <p>{{ warn }}</p>
    <div class="controls">
      <label
        v-for="(text, k) in { x: 'Horizontal', y: 'Vertikal', zoom: 'Zoom' }"
        >{{ text
        }}<input
          type="range"
          v-model.number="opt[k]"
          :min="k === 'zoom' ? 1 : 0"
          :max="k === 'zoom' ? 5 : 1"
          step=".01"
      /></label>
    </div>
    <div class="row">
      <button @click="opt.rotation = (opt.rotation + 90) % 360">
        Putar {{ opt.rotation }}°</button
      ><button @click="reset">Reset</button>
    </div>
    <label
      ><input type="checkbox" v-model="opt.white" /> Latar putih lokal ·
      GrabCut</label
    >
    <button @click="preview" :disabled="a.busy">Perbarui pratinjau</button>
    <template v-if="result"
      ><img class="proof" :src="result[side].image" /><button
        class="primary"
        @click="open"
      >
        Konfirmasi identitas
      </button></template
    >
    <dialog ref="dlg" style="width: 1100px">
      <h2>{{ s.nik }} · {{ s.name }}</h2>
      <p>
        {{ s.position }} · {{ s.operator }} · Periksa ketajaman, teks, dan
        kesesuaian foto.
      </p>
      <div v-if="result" class="proofs">
        <Photo :id="id" />
        <div v-for="k in ['front', 'board']">
          <img :src="result[k].image" /><small
            >{{ result[k].ppi }} PPI
            {{ result[k].ppi < 300 ? "· Resolusi rendah" : "" }}</small
          >
        </div>
      </div>
      <small v-if="a.s.demo"
        >Simulasi · Nomor pola tes menunjukkan urutan jepretan.</small
      >
      <label
        ><input type="checkbox" v-model="confirmed" /> Foto, identitas kru, dan
        kedua desain sudah sesuai.</label
      >
      <div class="row">
        <button @click="dlg?.close()">Kembali</button
        ><button
          :disabled="!confirmed || a.busy"
          class="primary"
          @click="approve"
        >
          Setujui &amp; simpan
        </button>
      </div>
    </dialog>
  </template>
</template>
