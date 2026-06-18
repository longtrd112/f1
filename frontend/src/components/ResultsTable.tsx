import { api, formatLapTime, type Result } from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";

interface Props {
  year: number;
  round: number;
  // Which classification to show. Sprint shares the exact same row shape as the
  // main race, so the same table renders both - only the data source differs.
  kind?: "race" | "sprint";
}

// Finishing order, styled like a TV timing tower. Fixed-width position markers;
// monospace numeric columns. Unclassified runners (DNF/DSQ) show their
// position_text ('R', 'D') and render muted. Used for both race and sprint.
export function ResultsTable({ year, round, kind = "race" }: Props) {
  const { data: results, loading, error } = useFetch<Result[]>(
    () => (kind === "sprint" ? api.sprint(year, round) : api.results(year, round)),
    [year, round, kind],
  );

  if (loading) return <p className="notice">Loading results…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!results || results.length === 0)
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
