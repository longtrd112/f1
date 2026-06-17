import { useEffect, useState } from "react";
import { api, type Season } from "./api/client.ts";
import { SeasonSelector } from "./components/SeasonSelector.tsx";
import { RaceCalendar } from "./components/RaceCalendar.tsx";
import { RaceSessions } from "./components/RaceSessions.tsx";

export function App() {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [year, setYear] = useState<number | null>(null);
  const [rnd, setRound] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Load the list of seasons once, and default to the most recent.
  useEffect(() => {
    api
      .seasons()
      .then((s) => {
        setSeasons(s);
        if (s.length > 0) setYear(s[0].year);
      })
      .catch((e) => setError(String(e)));
  }, []);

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
        seasons={seasons}
        selected={year}
        onSelect={selectYear}
      />

      <div className="layout">
        {year != null && (
          <RaceCalendar
            year={year}
            selectedRound={rnd}
            onSelect={setRound}
          />
        )}
        {year != null && rnd != null && (
          <RaceSessions year={year} round={rnd} />
        )}
      </div>
    </div>
  );
}
