import { api, formatLapTime, type Result, type Stint } from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";
import {
  compoundColor, groupByDriver, maxLap, usableSegments,
} from "../api/tyres.ts";

interface Props {
  year: number;
  round: number;
  // Sprint shares the same row shape as the main race; only the source differs.
  kind?: "race" | "sprint";
  // "results" shows the classification columns,
  // "strategy" replaces the data columns (keeping Pos + Driver) with the tyre-stint chart.
  view?: "results" | "strategy";
}

export function ResultsTable({
  year, round, kind = "race", view = "results",
}: Props) {
  if (view === "strategy") {
    return <StrategyView year={year} round={round} kind={kind} />;
  }
  return <ResultsView year={year} round={round} kind={kind} />;
}

function ResultsView({ year, round, kind }: Required<Omit<Props, "view">>) {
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

function StrategyView({ year, round, kind }: Required<Omit<Props, "view">>) {
  const { data: stints, loading, error } = useFetch<Stint[]>(
    () => (kind === "sprint"
      ? api.sprintStints(year, round)
      : api.stints(year, round)),
    [year, round, kind],
  );

  if (loading) return <p className="notice">Loading strategy…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!stints || stints.length === 0) {
    // OpenF1 only has tyre data from 2023 on.
    const reason =
      year < 2023
        ? "Tyre data is only available from 2023 onward."
        : "No tyre data ingested for this session yet.";
    return <p className="notice">{reason}</p>;
  }

  const drivers = groupByDriver(stints);
  const lastLap = maxLap(stints) || 1;

  return (
    <>
      <table className="timing">
        <thead>
          <tr>
            <th className="col-pos">Pos.</th>
            <th className="col-driver">Driver</th>
            <th>Tyre strategy (lap 1 → {lastLap})</th>
          </tr>
        </thead>
        <tbody>
          {drivers.map((d, i) => (
            <tr key={i}>
              <td className="col-pos">
                <span className="pos-marker">{d.position ?? "—"}</span>
              </td>
              <td className="col-driver">
                {d.driverCode && (
                  <span className="driver-code">{d.driverCode}</span>
                )}
                <span className="driver-name">{d.driverName}</span>
              </td>
              <td className="strategy-cell">
                <StintBar stints={d.stints} lastLap={lastLap} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <TyreLegend />
    </>
  );
}

// One driver's row: an SVG strip of compound-coloured segments along the lap axis.
// Each segment spans lap_start to lap_end, with the change lap labelled on hover.
function StintBar({ stints, lastLap }: { stints: Stint[]; lastLap: number }) {
  const width = 100;  // percent-based viewBox; scales to the cell
  const height = 16;
  const MIN_W = 0.8;  // minimum drawn width so 1-lap stints stay visible
  const GAP = 0.5;  // separation between segments when there is room

  // Every stint is a real pit-stop boundary, only NULL-lap fragments are dropped).
  // Segments tile from the previous end lap.
  const segments = usableSegments(stints);

  // Anchor the axis at the FIRST stint's start lap (not an arbitrary 0) and measure every segment relative to it.
  // This keeps a 1-lap stint the same width wherever it sits — anchoring the first at 0 while using its real
  // lap_end made the opening stint render double-width.
  const originLap = segments.length > 0 ? segments[0].lapStart : 0;
  const span = Math.max(lastLap - originLap + 1, 1);

  return (
    <svg
      className="stint-bar"
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      role="img"
    >
      {segments.map((seg, i, all) => {
        const startLap = (i === 0 ? originLap : all[i - 1].lapEnd) - originLap;
        const endLap = seg.lapEnd - originLap;
        const x = (startLap / span) * width;
        const rawW = ((endLap - startLap) / span) * width;
        // Only carve a gap when the segment is comfortably wider than the minimum,
        // otherwise keep its full (min) width so rapid stops (e.g. laps 2-3-4) remain visible as distinct bars.
        const w = rawW > MIN_W + GAP ? rawW - GAP : Math.max(rawW, MIN_W);
        return (
          <rect
            key={i}
            x={x}
            y={0}
            width={w}
            height={height}
            fill={compoundColor(seg.compound)}
          >
            <title>
              {`${seg.compound ?? "?"}: lap ${seg.lapStart}–${seg.lapEnd}`}
            </title>
          </rect>
        );
      })}
    </svg>
  );
}

function TyreLegend() {
  const items: Array<[string, string]> = [
    ["Soft", "var(--tyre-soft)"],
    ["Medium", "var(--tyre-medium)"],
    ["Hard", "var(--tyre-hard)"],
    ["Inter", "var(--tyre-intermediate)"],
    ["Wet", "var(--tyre-wet)"],
  ];
  return (
    <div className="tyre-legend">
      {items.map(([label, color]) => (
        <span key={label} className="tyre-legend__item">
          <span className="tyre-legend__swatch" style={{ background: color }} />
          {label}
        </span>
      ))}
    </div>
  );
}