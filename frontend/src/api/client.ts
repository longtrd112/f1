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
  results: (year: number, rnd: number) =>
    getJSON<Result[]>(`/seasons/${year}/races/${rnd}/results`),
};

// Format integer milliseconds back to mm:ss.fff for display.
export function formatLapTime(ms: number | null): string {
  if (ms == null) return "—";
  const minutes = Math.floor(ms / 60000);
  const seconds = Math.floor((ms % 60000) / 1000);
  const millis = ms % 1000;
  return `${minutes}:${seconds.toString().padStart(2, "0")}.${millis.toString().padStart(3, "0")}`;
}
