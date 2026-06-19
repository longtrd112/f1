import { describe, it, expect } from "vitest";
import { formatLapTime } from "./client.ts";

describe("formatLapTime", () => {
  it("formats minutes:seconds.millis", () => {
    expect(formatLapTime(82145)).toBe("1:22.145"); // 1:22.145
    expect(formatLapTime(91123)).toBe("1:31.123");
  });

  it("pads seconds and millis", () => {
    expect(formatLapTime(61005)).toBe("1:01.005");
  });

  it("handles sub-minute times", () => {
    expect(formatLapTime(45200)).toBe("0:45.200");
  });

  it("renders a dash for null", () => {
    expect(formatLapTime(null)).toBe("\u2014");
  });
});
