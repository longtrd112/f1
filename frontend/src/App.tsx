import { useState } from "react";
import { api, type Season } from "./api/client.ts";
import { useFetch } from "./api/useFetch.ts";
import { SeasonSelector } from "./components/SeasonSelector.tsx";
import { RaceCalendar } from "./components/RaceCalendar.tsx";
import { RaceSessions } from "./components/RaceSessions.tsx";

export function App() {
  const { data: seasons, error } = useFetch<Season[]>(() => api.seasons(), []);
  const [year, setYear] = useState<number | null>(null);
  const [rnd, setRound] = useState<number | null>(null);

  // Default to the most recent season once the list arrives.
  // Derived during render: if no season is chosen yet, fall back to the newest available.
  const activeYear = year ?? seasons?.[0]?.year ?? null;

  // Changing the season clears the selected race.
  function selectYear(y: number) {
    setYear(y);
    setRound(null);
  }

  return (
    <div className="app">
      <header className="masthead">
        <span className="masthead__eyebrow">F1 Race History</span>
        <h1 className="masthead__title">Grand Prix Records</h1>
      </header>

      {error && <p className="notice notice--error">{error}</p>}

      <SeasonSelector
        seasons={seasons ?? []}
        selected={activeYear}
        onSelect={selectYear}
      />

      <div className="layout">
        {activeYear != null && (
          <RaceCalendar
            year={activeYear}
            selectedRound={rnd}
            onSelect={setRound}
          />
        )}
        {activeYear != null && rnd != null && (
          <RaceSessions year={activeYear} round={rnd} />
        )}
      </div>
    </div>
  );
}
