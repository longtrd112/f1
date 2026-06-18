import type { Stint } from "./client.ts";

// Map an OpenF1 compound name to its CSS colour variable.
// OpenF1 uses SOFT/MEDIUM/HARD/INTERMEDIATE/WET (sometimes lowercase)
export function compoundColor(compound: string | null): string {
  switch ((compound ?? "").toUpperCase()) {
    case "SOFT":
      return "var(--tyre-soft)";
    case "MEDIUM":
      return "var(--tyre-medium)";
    case "HARD":
      return "var(--tyre-hard)";
    case "INTERMEDIATE":
      return "var(--tyre-intermediate)";
    case "WET":
      return "var(--tyre-wet)";
    default:
      return "var(--tyre-unknown)";
  }
}

export interface DriverStints {
  driverCode: string | null;
  driverName: string;
  position: number | null;
  stints: Stint[];
}

// Group a flat stint list (already ordered by position, then stint_number) into per-driver rows, preserving order.
export function groupByDriver(stints: Stint[]): DriverStints[] {
  const byDriver = new Map<string, DriverStints>();
  for (const s of stints) {
    const key = s.driver_name;
    let entry = byDriver.get(key);
    if (!entry) {
      entry = {
        driverCode: s.driver_code,
        driverName: s.driver_name,
        position: s.position,
        stints: [],
      };
      byDriver.set(key, entry);
    }
    entry.stints.push(s);
  }
  return [...byDriver.values()];
}

// The highest lap_end across all stints = the race length (axis max).
export function maxLap(stints: Stint[]): number {
  return stints.reduce((m, s) => Math.max(m, s.lap_end ?? 0), 0);
}

export interface MergedSegment {
  compound: string | null;
  lapStart: number;
  lapEnd: number;
}

export function usableSegments(stints: Stint[]): MergedSegment[] {
  // Each OpenF1 stint is a REAL pit stop boundary (confirmed against official F1 pit-stop data),
  // so do NOT merge same-compound stints (e.g. a triple-stack under a wet red flag).
  // We only drop fragments with no lap data.
  return stints
    .filter((s) => s.lap_start != null && s.lap_end != null)
    .map((s) => ({
      compound: s.compound,
      lapStart: s.lap_start as number,
      lapEnd: s.lap_end as number,
    }));
}
