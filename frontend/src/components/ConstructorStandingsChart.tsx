import {
  api,
  type ConstructorStandings,
  type ConstructorStandingLine,
} from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";
import { teamColor } from "../api/teamColors.ts";

interface Props {
  year: number;
}

// Cumulative WCC chart
export function ConstructorStandingsChart({ year }: Props) {
  const { data, loading, error } = useFetch<ConstructorStandings>(
    () => api.constructorStandings(year),
    [year],
  );

  if (loading) return <p className="notice">Loading standings…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!data || data.rounds.length === 0 || data.lines.length === 0)
    return <p className="notice">No standings data for {year} yet.</p>;

  const lineColor = (line: ConstructorStandingLine): string =>
    line.colour ? `#${line.colour}` : teamColor(line.constructor_ref);

  const W = 900, H = 460;
  const padL = 44, padR = 12, padT = 16, padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const rounds = data.rounds;
  const yMax = niceCeil(Math.max(...data.lines.map((l) => l.total), 1));

  const xFor = (i: number) =>
    padL + (rounds.length === 1 ? 0 : (i / (rounds.length - 1)) * plotW);
  const yFor = (pts: number) => padT + plotH - (pts / yMax) * plotH;
  const yTicks = axisTicks(yMax, 5);

  return (
    <section className="standings" aria-label={`${year} constructors' championship`}>
      <h2 className="panel-title">{year} Constructors' Championship</h2>
      <svg
        className="standings-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label="Cumulative constructor points by round"
      >
        {yTicks.map((t) => (
          <g key={t}>
            <line x1={padL} y1={yFor(t)} x2={W - padR} y2={yFor(t)} className="chart-grid" />
            <text x={padL - 6} y={yFor(t) + 3} className="chart-axis-label" textAnchor="end">
              {t}
            </text>
          </g>
        ))}
        {rounds.map((rnd, i) => (
          <text key={rnd} x={xFor(i)} y={H - padB + 18} className="chart-axis-label" textAnchor="middle">
            {rnd}
          </text>
        ))}
        {data.lines.map((line) => {
          const coords = line.points.map((p) => ({
            x: xFor(rounds.indexOf(p.round)),
            y: yFor(p.cumulative_points),
            round: p.round,
            pts: p.cumulative_points,
          }));
          const polyPoints = coords.map((c) => `${c.x},${c.y}`).join(" ");
          const color = lineColor(line);
          return (
            <g key={line.constructor_ref} className="standings-line">
              <polyline fill="none" stroke={color} strokeWidth={2} points={polyPoints} />
              <polyline fill="none" stroke="transparent" strokeWidth={10} points={polyPoints}>
                <title>{line.constructor_name}</title>
              </polyline>
              {coords.map((c) => (
                <circle key={c.round} cx={c.x} cy={c.y} r={3} fill={color} className="standings-marker">
                  <title>{`${line.constructor_name} — ${c.pts} pts (round ${c.round})`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>

      <div className="standings-legend">
        {data.lines.map((line) => (
          <span key={line.constructor_ref} className="standings-legend__item">
            <span className="standings-legend__swatch" style={{ background: lineColor(line) }} />
            {line.constructor_name}
            <span className="standings-legend__pts">{line.total}</span>
          </span>
        ))}
      </div>
    </section>
  );
}

function niceCeil(v: number): number {
  const step = v <= 100 ? 25 : 50;
  return Math.ceil(v / step) * step;
}

function axisTicks(yMax: number, count: number): number[] {
  const step = yMax / count;
  return Array.from({ length: count + 1 }, (_, i) => Math.round(i * step));
}
