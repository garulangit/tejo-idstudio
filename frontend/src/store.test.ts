// @vitest-environment jsdom
import { describe, it, expect } from "vitest";
import { ready, wib } from "./store";
describe("Operasi", () => {
  it("menahan revisi lama dan pekerjaan aktif", () => {
    const data = { active: true, output: "ready" };
    expect(ready(data)).toBe(true);
    expect(ready({ ...data, stale: true })).toBe(false);
    expect(ready({ ...data, state: "retake" })).toBe(false);
  });
  it("menampilkan jam WIB", () =>
    expect(wib("2027-01-01T17:05:00Z")).toMatch(/00.05/));
});
