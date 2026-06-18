import { api, type Race } from "../api/client.ts";
import { useFetch } from "../api/useFetch.ts";

interface Props {
  year: number;
  selectedRound: number | null;
  onSelect: (round: number) => void;
}

// The season calendar: one entry per round (round number, GP name, venue).
export function RaceCalendar({ year, selectedRound, onSelect }: Props) {
  const { data: races, loading, error } = useFetch<Race[]>(
    () => api.races(year),
    [year],
  );

  if (loading) return <p className="notice">Loading calendar…</p>;
  if (error) return <p className="notice notice--error">{error}</p>;
  if (!races || races.length === 0)
    return <p className="notice">No races ingested for {year} yet.</p>;

  return (
    <section className="calendar" aria-label={`${year} calendar`}>
      <h2 className="panel-title">{year} Season</h2>
      <ol className="calendar__list">
        {races.map((race) => (
          <li key={race.round}>
            <button
              className={`race-row${
                race.round === selectedRound ? " race-row--active" : ""
              }`}
              onClick={() => onSelect(race.round)}
            >
              <span className="race-row__round">{race.round}</span>
              <span className="race-row__body">
                <span className="race-row__name">{race.name}</span>
                <span className="race-row__venue">
                  {race.circuit_name}
                  {race.country ? ` · ${race.country}` : ""}
                </span>
              </span>
              <span className="race-row__date">{race.race_date ?? ""}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}
