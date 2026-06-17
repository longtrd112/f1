import { useEffect, useState } from "react";
import { api, formatLapTime, type Qualifying } from "../api/client.ts";

interface Props {
  year: number;
  round: number;
}

// Qualifying classification: position + Q1/Q2/Q3 segment times. Same timing-tower
// styling as the race table; the three time columns are monospace + right-aligned
// so segments line up for comparison.
export function QualifyingTable({ year, round }: Props) {
  const [rows, setRows] = useState<Qualifying[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.qualifying(year, round).then((r) => {
      setRows(r);
      setLoading(false);
    });
  }, [year, round]);

  if (loading) return <p className="notice">Loading qualifying…</p>;
  if (rows.length === 0)
    return <p className="notice">No qualifying data for this race.</p>;

  return (
    <table className="timing">
      <thead>
        <tr>
          <th className="col-pos">Pos.</th>
          <th className="col-driver">Driver</th>
          <th className="col-team">Team</th>
          <th className="col-time">Q1</th>
          <th className="col-time">Q2</th>
          <th className="col-time">Q3</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i}>
            <td className="col-pos">
              <span className="pos-marker">{r.position ?? "—"}</span>
            </td>
            <td className="col-driver">
              {r.driver_code && (
                <span className="driver-code">{r.driver_code}</span>
              )}
              <span className="driver-name">{r.driver_name}</span>
            </td>
            <td className="col-team">{r.constructor_name}</td>
            <td className="col-time">{formatLapTime(r.q1_time_ms)}</td>
            <td className="col-time">{formatLapTime(r.q2_time_ms)}</td>
            <td className="col-time">{formatLapTime(r.q3_time_ms)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
