import { useEffect, useState } from "react";
import { api, type SessionInfo } from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";
import { ResultsTable } from "./ResultsTable.tsx";
import { QualifyingTable } from "./QualifyingTable.tsx";

interface Props {
  year: number;
  round: number;
}

type View = "results" | "strategy";

// Sessions that have a tyre-strategy view
const HAS_STRATEGY = new Set(["race", "sprint"]);

// After a race is picked, show its sessions as a stack of accordion tabs.
// Clicking a tab unfolds/folds its table (folded tabs stay mounted -> no refetch).
// Race/sprint tabs carry a Results|Strategy toggle on the right.
export function RaceSessions({ year, round }: Props) {
  const { data: sessions, loading, error } = useFetch<SessionInfo[]>(
    () => api.sessions(year, round),
    [year, round],
  );

  const [openType, setOpenType] = useState<string | null>(null);
  const [everOpened, setEverOpened] = useState<Set<string>>(new Set());
  // per-session view mode (results vs strategy)
  const [views, setViews] = useState<Record<string, View>>({});

  useEffect(() => {
    if (!sessions || sessions.length === 0) return;
    const def = sessions.find((s) => s.session_type === "race") ?? sessions[0];
    setOpenType(def.session_type);
    setEverOpened(new Set([def.session_type]));
    setViews({});
  }, [sessions]);

  if (loading) return <p className="notice">Loading sessions…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!sessions || sessions.length === 0)
    return <p className="notice">No sessions ingested for this race.</p>;

  function open(type: string) {
    setOpenType((current) => (current === type ? null : type));
    setEverOpened((prev) => new Set(prev).add(type));
  }

  function toggleView(type: string) {
    setViews((prev) => ({
      ...prev,
      [type]: prev[type] === "strategy" ? "results" : "strategy",
    }));
  }

  return (
    <section className="sessions-panel" aria-label="Race sessions">
      {sessions.map((s) => {
        const isOpen = s.session_type === openType;
        const isMounted = everOpened.has(s.session_type);
        const view: View = views[s.session_type] ?? "results";
        const canStrategy = HAS_STRATEGY.has(s.session_type);
        return (
          <div key={s.session_type} className="session-tab">
            <div
              className={`session-tab__head${isOpen ? " session-tab__head--open" : ""}`}
            >
              <button
                className="session-tab__toggle"
                onClick={() => open(s.session_type)}
                aria-expanded={isOpen}
              >
                <span className="session-tab__chevron" aria-hidden="true">
                  {isOpen ? "▾" : "▸"}
                </span>
                <span className="session-tab__label">{s.label}</span>
              </button>
              {isOpen && canStrategy && (
                <button
                  className="view-toggle"
                  onClick={() => toggleView(s.session_type)}
                >
                  {view === "strategy" ? "Results" : "Strategy"}
                </button>
              )}
            </div>
            {isMounted && (
              <div className="session-tab__body" hidden={!isOpen}>
                {renderSessionTable(s.session_type, year, round, view)}
              </div>
            )}
          </div>
        );
      })}
    </section>
  );
}

function renderSessionTable(
  sessionType: string, year: number, round: number, view: View,
) {
  if (sessionType === "qualifying") {
    return <QualifyingTable year={year} round={round} />;
  }
  const kind = sessionType === "sprint" ? "sprint" : "race";
  return <ResultsTable year={year} round={round} kind={kind} view={view} />;
}
