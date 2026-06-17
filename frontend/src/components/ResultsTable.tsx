import { useEffect, useState } from "react";
import { api, formatLapTime, type Result } from "../api/client.ts";

interface Props {
  year: number;
  round: number;
}

// Main-race finishing order, styled like a TV timing tower. Fixed-width position
// markers; monospace numeric columns. Unclassified runners (DNF/DSQ) show their
// position_text ('R', 'D') and render muted.
export function ResultsTable({ year, round }: Props) {
  const [results, setResults] = useState<Result[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.results(year, round).then((r) => {
      setResults(r);
      setLoading(false);
    });
  }, [year, round]);

  if (loading) return <p className="notice">Loading results…</p>;
  if (results.length === 0)
    return <p className="notice">No results for this race.</p>;

  return (
    <table className="timing">
      <thead>
        <tr>
          <th className="col-pos">Pos.</th>
          <th className="col-driver">Driver</th>
          <th className="col-team">Team</th>
          <th className="col-num">Grid</th>
          <th className="col-num">Laps</th>
          <th className="col-time">Fastest</th>
          <th className="col-num">Pts.</th>
          <th className="col-status">Status</th>
        </tr>
      </thead>
      <tbody>
        {results.map((r, i) => {
          const pos = r.position != null ? r.position : r.position_text ?? "—";
          const classified = r.position != null;
          return (
            <tr key={i} className={classified ? "" : "row--out"}>
              <td className="col-pos">
                <span className="pos-marker">{pos}</span>
              </td>
              <td className="col-driver">
                {r.driver_code && (
                  <span className="driver-code">{r.driver_code}</span>
                )}
                <span className="driver-name">{r.driver_name}</span>
              </td>
              <td className="col-team">{r.constructor_name}</td>
              <td className="col-num">{r.grid ?? "—"}</td>
              <td className="col-num">{r.laps ?? "—"}</td>
              <td className="col-time">{formatLapTime(r.fastest_lap_ms)}</td>
              <td className="col-num">{r.points ?? 0}</td>
              <td className="col-status">{r.status}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
