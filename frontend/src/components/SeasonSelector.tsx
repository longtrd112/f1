import type { Season } from "../api/client.ts";

interface Props {
  seasons: Season[];
  selected: number | null;
  onSelect: (year: number) => void;
}

// Horizontal row of year chips.
export function SeasonSelector({ seasons, selected, onSelect }: Props) {
  if (seasons.length === 0) return <p className="notice">Loading seasons…</p>;
  return (
    <nav className="seasons" aria-label="Season">
      {seasons.map((s) => (
        <button
          key={s.year}
          className={`season-chip${s.year === selected ? " season-chip--active" : ""}`}
          onClick={() => onSelect(s.year)}
          aria-pressed={s.year === selected}
        >
          {s.year}
        </button>
      ))}
    </nav>
  );
}
