// Interfaces mirror the FastAPI response schemas (schemas.py).

export interface Season {
  year: number;
}

export interface Race {
  round: number;
  name: string;
  race_date: string | null;
  circuit_name: string;
  country: string | null;
  locality: string | null;
}

export interface SessionInfo {
  session_type: string;
  label: string;
}

export interface Result {
  position: number | null;
  position_text: string | null;
  driver_code: string | null;
  driver_name: string;
  constructor_name: string;
  grid: number | null;
  laps: number | null;
  points: number | null;
  status: string;
  fastest_lap_ms: number | null;
}

export interface Qualifying {
  position: number | null;
  driver_code: string | null;
  driver_name: string;
  constructor_name: string;
  q1_time_ms: number | null;
  q2_time_ms: number | null;
  q3_time_ms: number | null;
}

export interface Stint {
  driver_code: string | null;
  driver_name: string;
  position: number | null;
  stint_number: number;
  compound: string | null;
  lap_start: number | null;
  lap_end: number | null;
}

export interface DriverStandingPoint {
  round: number;
  cumulative_points: number;
}

export interface DriverStandingLine {
  driver_code: string | null;
  driver_name: string;
  constructor_ref: string;
  constructor_name: string;
  colour: string | null;
  teammate_order: number;
  points: DriverStandingPoint[];
  total: number;
}

export interface DriverStandings {
  rounds: number[];
  lines: DriverStandingLine[];
}

export interface ConstructorStandingPoint {
  round: number;
  cumulative_points: number;
}

export interface ConstructorStandingLine {
  constructor_ref: string;
  constructor_name: string;
  colour: string | null;
  points: ConstructorStandingPoint[];
  total: number;
}

export interface ConstructorStandings {
  rounds: number[];
  lines: ConstructorStandingLine[];
}

async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(`/api${path}`);
  if (!response.ok) {
    throw new Error(`API ${response.status}: ${path}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  seasons: () => getJSON<Season[]>("/seasons"),
  races: (year: number) => getJSON<Race[]>(`/seasons/${year}/races`),
  sessions: (year: number, rnd: number) =>
    getJSON<SessionInfo[]>(`/seasons/${year}/races/${rnd}/sessions`),
  results: (year: number, rnd: number) =>
    getJSON<Result[]>(`/seasons/${year}/races/${rnd}/results`),
  sprint: (year: number, rnd: number) =>
    getJSON<Result[]>(`/seasons/${year}/races/${rnd}/sprint`),
  stints: (year: number, rnd: number) =>
    getJSON<Stint[]>(`/seasons/${year}/races/${rnd}/stints`),
  sprintStints: (year: number, rnd: number) =>
    getJSON<Stint[]>(`/seasons/${year}/races/${rnd}/sprint-stints`),
  driverStandings: (year: number) =>
    getJSON<DriverStandings>(`/seasons/${year}/standings/drivers`),
  constructorStandings: (year: number) =>
    getJSON<ConstructorStandings>(`/seasons/${year}/standings/constructors`),
  qualifying: (year: number, rnd: number) =>
    getJSON<Qualifying[]>(`/seasons/${year}/races/${rnd}/qualifying`),
};

// Format integer milliseconds back to mm:ss.fff for display.
export function formatLapTime(ms: number | null): string {
  if (ms == null) return "—";
  const minutes = Math.floor(ms / 60000);
  const seconds = Math.floor((ms % 60000) / 1000);
  const millis = ms % 1000;
  return `${minutes}:${seconds.toString().padStart(2, "0")}.${millis.toString().padStart(3, "0")}`;
}
