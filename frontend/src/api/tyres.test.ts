import { describe, it, expect } from "vitest";
import {
  compoundColor,
  groupByDriver,
  maxLap,
  usableSegments,
} from "./tyres.ts";
import type { Stint } from "./client.ts";

// Helper to build a Stint with sensible defaults.
function stint(partial: Partial<Stint>): Stint {
  return {
    driver_code: "VER",
    driver_name: "Max Verstappen",
    position: 1,
    stint_number: 1,
    compound: "MEDIUM",
    lap_start: 1,
    lap_end: 20,
    ...partial,
  };
}

describe("compoundColor", () => {
  it("maps each F1 compound to its colour variable", () => {
    expect(compoundColor("SOFT")).toBe("var(--tyre-soft)");
    expect(compoundColor("MEDIUM")).toBe("var(--tyre-medium)");
    expect(compoundColor("HARD")).toBe("var(--tyre-hard)");
    expect(compoundColor("INTERMEDIATE")).toBe("var(--tyre-intermediate)");
    expect(compoundColor("WET")).toBe("var(--tyre-wet)");
  });

  it("is case-insensitive", () => {
    expect(compoundColor("soft")).toBe("var(--tyre-soft)");
  });

  it("falls back to grey for null or unknown compounds", () => {
    expect(compoundColor(null)).toBe("var(--tyre-unknown)");
    expect(compoundColor("SUPERSOFT")).toBe("var(--tyre-unknown)");
  });
});

describe("groupByDriver", () => {
  it("groups stints per driver, preserving order", () => {
    const stints = [
      stint({ driver_name: "A", stint_number: 1 }),
      stint({ driver_name: "A", stint_number: 2 }),
      stint({ driver_name: "B", stint_number: 1 }),
    ];
    const grouped = groupByDriver(stints);
    expect(grouped).toHaveLength(2);
    expect(grouped[0].driverName).toBe("A");
    expect(grouped[0].stints).toHaveLength(2);
    expect(grouped[1].driverName).toBe("B");
  });

  it("carries position and code from the first stint", () => {
    const grouped = groupByDriver([
      stint({ driver_name: "A", driver_code: "AAA", position: 3 }),
    ]);
    expect(grouped[0].position).toBe(3);
    expect(grouped[0].driverCode).toBe("AAA");
  });
});

describe("maxLap", () => {
  it("returns the highest lap_end across stints", () => {
    expect(
      maxLap([stint({ lap_end: 20 }), stint({ lap_end: 57 }), stint({ lap_end: 40 })]),
    ).toBe(57);
  });

  it("treats null lap_end as 0", () => {
    expect(maxLap([stint({ lap_end: null })])).toBe(0);
  });
});

describe("usableSegments", () => {
  it("keeps every stint (does NOT merge same-compound stops)", () => {
    // three real consecutive same-compound stops must all survive
    const segs = usableSegments([
      stint({ compound: "INTERMEDIATE", lap_start: 1, lap_end: 2, stint_number: 1 }),
      stint({ compound: "INTERMEDIATE", lap_start: 2, lap_end: 3, stint_number: 2 }),
      stint({ compound: "INTERMEDIATE", lap_start: 3, lap_end: 4, stint_number: 3 }),
    ]);
    expect(segs).toHaveLength(3);
  });

  it("drops fragments with null lap data", () => {
    const segs = usableSegments([
      stint({ lap_start: null, lap_end: null }),
      stint({ compound: "SOFT", lap_start: 1, lap_end: 20 }),
    ]);
    expect(segs).toHaveLength(1);
    expect(segs[0].compound).toBe("SOFT");
  });

  it("maps to lapStart/lapEnd shape", () => {
    const segs = usableSegments([
      stint({ compound: "HARD", lap_start: 5, lap_end: 30 }),
    ]);
    expect(segs[0]).toEqual({ compound: "HARD", lapStart: 5, lapEnd: 30 });
  });
});
