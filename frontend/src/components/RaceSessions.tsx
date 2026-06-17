import { useEffect, useState } from "react";
import { api, type SessionInfo } from "../api/client.ts";
import { ResultsTable } from "./ResultsTable.tsx";
import { QualifyingTable } from "./QualifyingTable.tsx";

interface Props {
  year: number;
  round: number;
}

// After a race is picked, show its sessions (Main Race, Qualifying, ...) as a
// stack of accordion tabs. Clicking a tab expands its result table below it;
// clicking again folds it. Tables lazy-load on first expand.
export function RaceSessions({ year, round }: Props) {
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [openType, setOpenType] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    setOpenType(null);
    api.sessions(year, round).then((s) => {
      setSessions(s);
      // open the main race by default if present, else the first session
      const def = s.find((x) => x.session_type === "race") ?? s[0];
      setOpenType(def ? def.session_type : null);
      setLoading(false);
    });
  }, [year, round]);

  if (loading) return <p className="notice">Loading sessions…</p>;
  if (sessions.length === 0)
    return <p className="notice">No sessions ingested for this race.</p>;

  function toggle(type: string) {
    setOpenType((current) => (current === type ? null : type));
  }

  return (
    <section className="sessions-panel" aria-label="Race sessions">
      {sessions.map((s) => {
        const open = s.session_type === openType;
        return (
          <div key={s.session_type} className="session-tab">
            <button
              className={`session-tab__head${open ? " session-tab__head--open" : ""}`}
              onClick={() => toggle(s.session_type)}
              aria-expanded={open}
            >
              <span className="session-tab__chevron" aria-hidden="true">
                {open ? "▾" : "▸"}
              </span>
              <span className="session-tab__label">{s.label}</span>
            </button>
            {open && (
              <div className="session-tab__body">
                {s.session_type === "qualifying" ? (
                  <QualifyingTable year={year} round={round} />
                ) : (
                  <ResultsTable year={year} round={round} />
                )}
              </div>
            )}
          </div>
        );
      })}
    </section>
  );
}
