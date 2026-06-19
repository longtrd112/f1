import { useState } from "react";
import { api, type Season } from "./api/client.ts";
import { useFetch } from "./api/useFetch.ts";
import { SeasonSelector } from "./components/SeasonSelector.tsx";
import { RaceCalendar } from "./components/RaceCalendar.tsx";
import { RaceSessions } from "./components/RaceSessions.tsx";
import { StandingsChart } from "./components/StandingsChart.tsx";
import { ConstructorStandingsChart } from "./components/ConstructorStandingsChart.tsx";

type SeasonView = "races" | "standings";

export function App() {
  const { data: seasons, error } = useFetch<Season[]>(() => api.seasons(), []);
  const [year, setYear] = useState<number | null>(null);
  const [rnd, setRound] = useState<number | null>(null);
  const [view, setView] = useState<SeasonView>("races");
  const [standingsKind, setStandingsKind] =
    useState<"drivers" | "constructors">("drivers");

  // Default to the most recent season once the list arrives.
  const activeYear = year ?? seasons?.[0]?.year ?? null;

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

      <div className="season-bar">
        <SeasonSelector
          seasons={seasons ?? []}
          selected={activeYear}
          onSelect={selectYear}
        />
        <div className="season-view-toggle" role="tablist">
          <button
            role="tab"
            aria-selected={view === "races"}
            className={`mode-btn${view === "races" ? " mode-btn--active" : ""}`}
            onClick={() => setView("races")}
          >
            Races
          </button>
          <button
            role="tab"
            aria-selected={view === "standings"}
            className={`mode-btn${view === "standings" ? " mode-btn--active" : ""}`}
            onClick={() => setView("standings")}
          >
            Standings
          </button>
        </div>
      </div>

      {view === "standings" && activeYear != null ? (
        <div className="standings-wrap">
          <div className="season-view-toggle standings-subtoggle" role="tablist">
            <button
              role="tab"
              aria-selected={standingsKind === "drivers"}
              className={`mode-btn${standingsKind === "drivers" ? " mode-btn--active" : ""}`}
              onClick={() => setStandingsKind("drivers")}
            >
              Drivers
            </button>
            <button
              role="tab"
              aria-selected={standingsKind === "constructors"}
              className={`mode-btn${standingsKind === "constructors" ? " mode-btn--active" : ""}`}
              onClick={() => setStandingsKind("constructors")}
            >
              Constructors
            </button>
          </div>
          {standingsKind === "drivers" ? (
            <StandingsChart year={activeYear} />
          ) : (
            <ConstructorStandingsChart year={activeYear} />
          )}
        </div>
      ) : (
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
      )}
    </div>
  );
}
