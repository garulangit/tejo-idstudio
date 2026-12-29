import { defineStore } from "pinia";
import { ref } from "vue";
if (location.hash) {
  sessionStorage.token = location.hash.slice(1);
  history.replaceState(null, "", "/");
}
const headers = {
  "x-studio": sessionStorage.token,
  "Content-Type": "application/json",
};
export type Row = Record<string, any>;
export const wib = (t: string) =>
  t
    ? new Date(t).toLocaleTimeString("id-ID", {
        timeZone: "Asia/Jakarta",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "—";
export const useStudio = defineStore("studio", () => {
  const s = ref<Row>({}),
    health = ref<Row>({}),
    info = ref<Row>({}),
    page = ref("Dashboard"),
    error = ref(""),
    notice = ref(""),
    busy = ref(false);
  async function request(action: string, data: Row = {}) {
    const r = await fetch("/api/" + action, {
      headers,
      method: "POST",
      body: JSON.stringify({ data, key: crypto.randomUUID() }),
    });
    const res = await r.json();
    if (!r.ok)
      throw Error(typeof res === "string" ? res : "Permintaan ditolak.");
    return res;
  }
  async function refresh() {
    const next = await request("state");
    if (
      next.session.id &&
      next.session.id === s.value.session?.id &&
      (next.draft.revision || 0) < (s.value.draft?.revision || 0)
    )
      next.draft = s.value.draft;
    if (!s.value.project || next.seq >= s.value.seq) s.value = next;
  }
  async function events() {
    while (true) {
      try {
        const r = await fetch("/api/events", { headers });
        if (!r.ok || !r.body) throw Error();
        const reader = r.body.getReader();
        while (!(await reader.read()).done) await refresh();
      } catch {
        error.value =
          "Koneksi lokal terputus. Buka kembali aplikasi jika tidak pulih.";
      }
      await new Promise((r) => setTimeout(r, 2500));
    }
  }
  async function act(action: string, data: Row = {}, message = "") {
    if (busy.value) return;
    busy.value = true;
    error.value = "";
    notice.value = "";
    try {
      const result = await request(action, data);
      if (action === "open" || (action === "health" && result.opened)) {
        info.value = await request("preflight");
        await refresh();
        void events();
      } else if (action === "health" || action === "pick")
        health.value = result;
      else await refresh();
      notice.value = message;
      return result ?? true;
    } catch (e) {
      error.value = (e as Error).message;
    } finally {
      busy.value = false;
    }
  }
  return { s, health, info, error, notice, busy, act, page, request, refresh };
});
export const file64 = (file: File) =>
  new Promise<string>((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1]);
    r.onerror = reject;
    r.readAsDataURL(file);
  });
export const status: Record<string, string> = {
  waiting: "Menunggu",
  called: "Dipanggil",
  shooting: "Sedang foto",
  review: "Ditinjau",
  done: "Selesai",
  retake: "Foto ulang",
  skipped: "Dilewati",
  ready: "Siap cetak",
  queued: "Dalam antrean",
  working: "Diproses",
  failed: "Gagal",
  paused: "Ditunda",
};
export const ready = (p: Row) =>
  p.active &&
  p.output === "ready" &&
  !p.stale &&
  !["shooting", "review", "retake"].includes(p.state);
