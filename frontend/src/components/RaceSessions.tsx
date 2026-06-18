import { useEffect, useState } from "react";
import { api, type SessionInfo } from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";
import { ResultsTable } from "./ResultsTable.tsx";
import { QualifyingTable } from "./QualifyingTable.tsx";

interface Props {
  year: number;
  round: number;
}

// After a race is picked, show its sessions (Main Race, Qualifying, ...) as a
// stack of accordion tabs. Clicking a tab to unfold/fold its table.
// Note: Unfold a folded tab does not refetch data.
export function RaceSessions({ year, round }: Props) {
  const { data: sessions, loading, error } = useFetch<SessionInfo[]>(
    () => api.sessions(year, round),
    [year, round],
  );

  const [openType, setOpenType] = useState<string | null>(null);
  const [everOpened, setEverOpened] = useState<Set<string>>(new Set());

  // When the session list (re)loads, default-open the race (or first available session)
  useEffect(() => {
    if (!sessions || sessions.length === 0) return;
    const def = sessions.find((s) => s.session_type === "race") ?? sessions[0];
    setOpenType(def.session_type);
    setEverOpened(new Set([def.session_type]));
  }, [sessions]);

  if (loading) return <p className="notice">Loading sessions…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!sessions || sessions.length === 0)
    return <p className="notice">No sessions ingested for this race.</p>;

  function open(type: string) {
    setOpenType((current) => (current === type ? null : type));
    setEverOpened((prev) => new Set(prev).add(type));
  }

  return (
    <section className="sessions-panel" aria-label="Race sessions">
      {sessions.map((s) => {
        const isOpen = s.session_type === openType;
        const isMounted = everOpened.has(s.session_type);
        return (
          <div key={s.session_type} className="session-tab">
            <button
              className={`session-tab__head${isOpen ? " session-tab__head--open" : ""}`}
              onClick={() => open(s.session_type)}
              aria-expanded={isOpen}
            >
              <span className="session-tab__chevron" aria-hidden="true">
                {isOpen ? "▾" : "▸"}
              </span>
              <span className="session-tab__label">{s.label}</span>
            </button>
            {isMounted && (
              <div className="session-tab__body" hidden={!isOpen}>
                {renderSessionTable(s.session_type, year, round)}
              </div>
            )}
          </div>
        );
      })}
    </section>
  );
}


function renderSessionTable(sessionType: string, year: number, round: number) {
  if (sessionType === "qualifying") {
    return <QualifyingTable year={year} round={round} />;
  }
  if (sessionType === "sprint") {
    return <ResultsTable year={year} round={round} kind="sprint" />;
  }
  return <ResultsTable year={year} round={round} kind="race" />;
}
