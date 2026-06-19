import { api, type DriverStandings, type DriverStandingLine } from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";
import { teamColor } from "../api/teamColors.ts";

interface Props {
  year: number;
}

// Cumulative championship-points chart across the season's rounds.
// One line per driver, colored by team; teammates are distinguished by line style
// (first solid, second dashed, 3rd+ dotted) via teammate_order.
export function StandingsChart({ year }: Props) {
  const { data, loading, error } = useFetch<DriverStandings>(
    () => api.driverStandings(year),
    [year],
  );

  if (loading) return <p className="notice">Loading standings…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!data || data.rounds.length === 0 || data.lines.length === 0)
    return <p className="notice">No standings data for {year} yet.</p>;

  // Resolve a line's colour: prefer the API value (OpenF1 team_colour, hex without '#'),
  // falling back to the hardcoded map for seasons whose colours haven't been ingested yet.
  const lineColor = (line: DriverStandingLine): string =>
    line.colour ? `#${line.colour}` : teamColor(line.constructor_ref);

  const W = 900;
  const H = 460;
  const padL = 44; // y-axis labels
  const padR = 12;
  const padT = 16;
  const padB = 34; // x-axis labels
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const rounds = data.rounds;
  const maxPoints = Math.max(
    ...data.lines.map((l) => l.total),
    1,
  );
  // round the y-max up to a "nice" number for the axis
  const yMax = niceCeil(maxPoints);

  // map a round (by its index in rounds[]) and a points value to x/y pixels
  const xFor = (roundIndex: number) =>
    padL + (rounds.length === 1 ? 0 : (roundIndex / (rounds.length - 1)) * plotW);
  const yFor = (points: number) => padT + plotH - (points / yMax) * plotH;

  const dashFor = (teammateOrder: number) => {
    if (teammateOrder === 0) return undefined; // solid
    if (teammateOrder === 1) return "6 4"; // dashed
    return "2 3"; // dotted (3rd+ driver)
  };

  const yTicks = axisTicks(yMax, 5);

  return (
    <section className="standings" aria-label={`${year} drivers' championship`}>
      <h2 className="panel-title">{year} Drivers' Championship</h2>
      <svg
        className="standings-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label="Cumulative points by round"
      >
        {/* y gridlines + labels */}
        {yTicks.map((t) => (
          <g key={t}>
            <line
              x1={padL} y1={yFor(t)} x2={W - padR} y2={yFor(t)}
              className="chart-grid"
            />
            <text x={padL - 6} y={yFor(t) + 3} className="chart-axis-label" textAnchor="end">
              {t}
            </text>
          </g>
        ))}

        {/* x labels (round numbers) */}
        {rounds.map((rnd, i) => (
          <text
            key={rnd}
            x={xFor(i)} y={H - padB + 18}
            className="chart-axis-label" textAnchor="middle"
          >
            {rnd}
          </text>
        ))}

        {/* one group per driver: the visible line, a wide invisible hover
            target over it, and a marker at each round (the reliable hover
            target). Native <title> shows the driver code + points on hover. */}
        {data.lines.map((line) => {
          const coords = line.points.map((p) => ({
            x: xFor(rounds.indexOf(p.round)),
            y: yFor(p.cumulative_points),
            round: p.round,
            pts: p.cumulative_points,
          }));
          const polyPoints = coords.map((c) => `${c.x},${c.y}`).join(" ");
          const label = line.driver_code ?? line.driver_name;
          const color = lineColor(line);
          return (
            <g key={line.driver_name} className="standings-line">
              <polyline
                fill="none"
                stroke={color}
                strokeWidth={2}
                strokeDasharray={dashFor(line.teammate_order)}
                points={polyPoints}
              />
              {/* wide transparent overlay so hovering near the line works too */}
              <polyline
                fill="none"
                stroke="transparent"
                strokeWidth={10}
                points={polyPoints}
              >
                <title>{label}</title>
              </polyline>
              {/* per-round markers: the dependable hover targets */}
              {coords.map((c) => (
                <circle
                  key={c.round}
                  cx={c.x}
                  cy={c.y}
                  r={3}
                  fill={color}
                  className="standings-marker"
                >
                  <title>{`${label} — ${c.pts} pts (round ${c.round})`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>

      <StandingsLegend lines={data.lines} />
    </section>
  );
}

function StandingsLegend({ lines }: { lines: DriverStandingLine[] }) {
  return (
    <div className="standings-legend">
      {lines.map((line) => (
        <span key={line.driver_name} className="standings-legend__item">
          <span
            className="standings-legend__swatch"
            style={{
              background: line.colour ? `#${line.colour}` : teamColor(line.constructor_ref),
              // mirror the dashed/solid cue with a border style hint
              opacity: line.teammate_order === 0 ? 1 : 0.6,
            }}
          />
          {line.driver_code ?? line.driver_name}
          <span className="standings-legend__pts">{line.total}</span>
        </span>
      ))}
    </div>
  );
}

// Smallest "nice" number >= v (50, 100, 150, ... or 25-steps for small values).
function niceCeil(v: number): number {
  const step = v <= 100 ? 25 : 50;
  return Math.ceil(v / step) * step;
}

function axisTicks(yMax: number, count: number): number[] {
  const step = yMax / count;
  return Array.from({ length: count + 1 }, (_, i) => Math.round(i * step));
}
