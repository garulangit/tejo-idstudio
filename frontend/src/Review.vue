<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from "vue";
import { useStudio, type Row } from "./store";
import Photo from "./Photo.vue";
const a = useStudio(),
  props = defineProps<{ id: string; pinned: boolean; visible: boolean }>(),
  s = computed(() => a.s.session),
  side = ref("front"),
  crops = ref<Row>({}),
  warn = ref(""),
  result = ref<Row>(),
  dlg = ref<HTMLDialogElement>(),
  confirmed = ref(false);
const opt = computed(() => crops.value[side.value]);
const pending = ref(""),
  loaded = ref(0),
  detail = ref(false);
let epoch = 0,
  version = a.s.draft.revision || 0,
  timer = 0,
  chain = Promise.resolve();
let last = a.s.draft.capture_id,
  saved = a.s.draft.crops;
function invalidate() {
  epoch++;
  result.value = undefined;
  loaded.value = 0;
  dlg.value?.close();
  clearTimeout(timer);
}
async function reset(force = false) {
  invalidate();
  const id = props.id,
    generation = epoch;
  crops.value = {};
  pending.value = "Menyiapkan foto…";
  try {
    const res = await a.request("suggest", { id });
    if (generation !== epoch || id !== props.id) return;
    warn.value = res.warn.join(" · ");
    crops.value =
      !force && last === id && saved
        ? JSON.parse(saved)
        : { front: { ...res.crop }, board: { ...res.crop } };
  } catch (e) {
    pending.value = String(e);
  }
}
function preview() {
  if (!opt.value || !s.value.id) return;
  invalidate();
  const generation = epoch,
    sid = s.value.id,
    id = props.id,
    revision = s.value.revision,
    edits = JSON.parse(JSON.stringify(crops.value)),
    pinned = props.pinned;
  pending.value = "Menyimpan koreksi…";
  chain = chain.then(async () => {
    if (generation !== epoch) return;
    try {
      version = await a.request("draft", {
        sid,
        id,
        revision,
        crops: edits,
        pinned,
        version,
      });
      last = id;
      saved = JSON.stringify(edits);
      if (a.s.session.id === sid)
        a.s.draft = {
          sid,
          capture_id: id,
          crops: saved,
          pinned,
          revision: version,
        };
      if (generation !== epoch) return;
      if (a.s.conflict.id || a.s.pending) {
        pending.value = "Menunggu verifikasi transfer";
        return;
      }
      pending.value = "Menyiapkan kedua desain…";
      timer = window.setTimeout(async () => {
        try {
          const r = await a.request("preview", {
            sid,
            id,
            revision,
            version,
            crops: edits,
          });
          if (epoch === generation) {
            result.value = r;
            pending.value = "";
          }
        } catch (e) {
          if (epoch === generation) pending.value = String(e);
        }
      }, 220);
    } catch (e) {
      if (epoch === generation) pending.value = String(e);
    }
  });
}
watch(
  () => props.id,
  () => reset(),
  { immediate: true },
);
watch(crops, preview, { deep: true, flush: "sync" });
watch(
  [
    () => props.pinned,
    () => s.value.revision,
    () => a.s.pending,
    () => a.s.conflict.id,
  ],
  preview,
  { flush: "sync" },
);
onUnmounted(invalidate);
const ready = computed(
  () =>
    !!result.value &&
    loaded.value === 2 &&
    props.visible &&
    !a.busy &&
    !a.s.pending &&
    !a.s.conflict.id,
);
function open() {
  if (ready.value) {
    confirmed.value = false;
    dlg.value?.showModal();
  }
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
async function approve(direct = false) {
  if (!ready.value) return;
  dlg.value?.close();
  await a.act(
    "approve",
    {
      sid: s.value.id,
      id: props.id,
      nik: s.value.nik,
      token: result.value?.token,
      revision: s.value.revision,
      confirmed: direct || confirmed.value,
    },
    s.value.nik + " · " + s.value.name + " tersimpan. Render masuk antrean.",
  );
}
</script>
<template>
  <p v-if="pending">{{ pending }}</p>
  <template v-if="opt">
    <div class="designs" v-if="result" :key="result.token">
      <figure v-for="k in ['front', 'board']">
        <img
          :src="result[k].image"
          @load="loaded++"
          @error="pending = 'Gagal memuat desain'"
          @click="open"
          :alt="k === 'front' ? 'Kartu' : 'Board'"
        />
        <small
          >{{ k === "front" ? "Kartu" : "Board" }} · {{ result[k].ppi }} PPI
          {{ result[k].ppi < 300 ? " · Rendah" : "" }}</small
        >
      </figure>
    </div>
    <button class="primary commit" @click="approve(true)" :disabled="!ready">
      Simpan &amp; Lanjut
    </button>
    <small
      >Dengan menyimpan, Anda menyetujui foto, identitas dan kedua
      desain.</small
    >
    <button v-if="result" @click="open" :disabled="!ready">
      Konfirmasi identitas
    </button>
    <p>{{ warn }}</p>
    <details
      :open="detail"
      @toggle="detail = ($event.target as HTMLDetailsElement).open"
    >
      <summary>Koreksi crop</summary>
      <div class="row">
        <button
          v-for="k in ['front', 'board']"
          @click="side = k"
          :class="{ primary: k === side }"
        >
          {{ k === "front" ? "Kartu" : "Board" }}
        </button>
      </div>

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
        ><button @click="reset(true)">Reset</button>
      </div>
      <label
        ><input type="checkbox" v-model="opt.white" /> Latar putih lokal ·
        GrabCut</label
      >
      <button @click="preview" :disabled="a.busy">Perbarui pratinjau</button>
    </details>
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
          @click="approve()"
        >
          Setujui &amp; simpan
        </button>
      </div>
    </dialog>
  </template>
</template>
