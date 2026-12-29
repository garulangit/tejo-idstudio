<script setup lang="ts">
import { computed, ref, nextTick } from "vue";
import { useStudio, type Row } from "./store";
const a = useStudio(),
  q = ref(""),
  search = ref<HTMLInputElement>(),
  session = computed(() => a.s.session);
const hits = computed<Row[]>(() =>
  q.value.trim()
    ? a.s.people.filter(
        (r: Row) =>
          r.active &&
          (r.name + " " + r.nik)
            .toLowerCase()
            .includes(q.value.trim().toLowerCase()),
      )
    : [],
);
const queue = computed<Row[]>(() =>
  a.s.people
    .filter(
      (r: Row) =>
        r.active &&
        ["waiting", "called", "retake"].includes(r.state) &&
        (!r.approval || r.state === "retake"),
    )
    .sort(
      (x: Row, y: Row) =>
        Number(y.state === "called") - Number(x.state === "called"),
    ),
);
const no = (n: number) => "#" + String(n).padStart(3, "0");
async function arrive(p: Row, begin = false) {
  if (a.busy || !p || (begin && session.value.id)) return;
  const n = await a.act("arrive", {
    id: p.id,
    revision: p.revision,
    begin,
    date: a.s.day,
  });
  if (n) {
    q.value = "";
    await nextTick();
    search.value?.focus();
    if (!begin) a.notice = no(n) + " · " + p.nik + " · " + p.name + " hadir";
  }
}
async function repeat(p: Row) {
  const reason = prompt("Alasan foto ulang · " + p.nik);
  if (reason && (await a.act("retake", { id: p.id, reason }))) q.value = "";
}
</script>
<template>
  <section>
    <div v-if="session.id" class="ticket">
      <b>{{ no(session.queue_no) }} · {{ session.nik }}</b>
      <h2>{{ session.name }}</h2>
      {{ session.position }} · {{ session.operator }}<br />{{
        session.ticket_day
      }}
    </div>
    <h3>{{ session.id ? "Tambah antrean" : "Presensi cepat" }}</h3>
    <input
      class="lookup"
      ref="search"
      v-model="q"
      placeholder="Cari nama atau NIK"
      @keydown.enter.prevent="
        !$event.repeat &&
        !$event.isComposing &&
        hits.length === 1 &&
        arrive(hits[0])
      "
    />
    <small v-if="q && hits.length !== 1">{{
      hits.length
        ? "Pilih sesuai NIK · " + hits.length + " hasil"
        : "Tidak ditemukan"
    }}</small>
    <div v-for="p in hits.slice(0, 5)" :key="p.id" class="person">
      <b>{{ p.nik }} · {{ p.name }}</b
      ><small>{{ p.position }} {{ p.aid ? no(p.queue_no) : "" }}</small>
      <button :disabled="a.busy" v-if="!p.aid" @click="arrive(p)">Hadir</button>
      <template v-if="p.approval && p.state !== 'retake'"
        ><small>Sudah foto · {{ p.photo_day }}</small
        ><button v-if="!session.id" @click="repeat(p)">
          Foto ulang
        </button></template
      >
      <button
        v-else-if="!session.id && !a.s.testing"
        class="primary"
        :disabled="a.busy"
        @click="arrive(p, true)"
      >
        {{ p.aid ? "Mulai foto" : "Hadir & Mulai" }}
      </button>
    </div>
    <h3>Antrean · {{ queue.length }}</h3>
    <div class="person" v-for="(p, i) in queue.slice(0, 4)" :key="p.id">
      <strong>{{ no(p.queue_no) }} · {{ p.name }}</strong
      ><small>{{ p.nik }} · {{ p.position }}</small>
      <button
        v-if="!i && !session.id"
        :disabled="a.busy || a.s.testing || a.s.pending"
        class="primary"
        @click="arrive(p, true)"
      >
        Panggil berikutnya
      </button>
    </div>
    <details v-if="a.s.previous.length">
      <summary>Tertunda sebelumnya · {{ a.s.previous.length }}</summary>
      <button v-for="p in a.s.previous" @click="arrive(p)">
        {{ p.day }} · {{ p.name }} · {{ p.nik }} · Hadir hari ini
      </button>
    </details>
    <button @click="a.page = 'Presensi'">Ke presensi</button>
  </section>
</template>
