// Kontrak awal independen, bukan wrapper SDK. Validasi juga saat runtime.
export type CameraState =
  | "unavailable" | "disconnected" | "ready" | "live"
  | "capturing" | "transferring" | "recovering" | "fault";
export type CameraError =
  | "SDK_MISSING" | "SDK_INCOMPATIBLE" | "NO_DEVICE" | "BUSY" | "AF_FAILED"
  | "DISCONNECTED" | "TIMEOUT" | "WRITE_FAILED" | "INVALID_JPEG"
  | "STALE_SESSION" | "CANCELLED" | "UNSUPPORTED" | "INTERNAL";
type Correlation = { sessionId: string; captureId: string };
type RequestBase = { v: 1; requestId: string; timeoutMs: number };
export type Request = RequestBase & (
  | { op: "probe" | "live.start" | "live.stop" | "close" }
  | { op: "connect"; deviceId: string }
  | ({ op: "capture" | "cancel" } & Correlation)
);
type Reply = { type: "reply"; requestId: string } & (
  | { ok: true; devices?: { id: string; model: string }[] }
  | { ok: false; error: CameraError }
);
export type FromBridge = { v: 1 } & (
  | Reply
  | { type: "state"; state: CameraState; backend: "sim" | "canon"; error?: CameraError }
  | { type: "frame"; streamId: string; seq: number; jpegBase64: string }
  | ({ type: "downloaded"; fileToken: string; bytes: number } & Correlation)
  | ({ type: "failed"; error: CameraError } & Correlation)
);
