// TEMPORARY hardcoded team colors
// Falls back to a neutral grey for any team not listed (e.g. older seasons)
const TEAM_COLORS: Record<string, string> = {
  mclaren: "#FF8000",
  ferrari: "#E8002D",
  red_bull: "#3671C6",
  mercedes: "#27F4D2",
  aston_martin: "#229971",
  alpine: "#0093CC",
  williams: "#64C4FF",
  rb: "#6692FF",
  sauber: "#52E252",
  haas: "#B6BABD",
};

export function teamColor(constructorRef: string): string {
  return TEAM_COLORS[constructorRef] ?? "#9aa0a6";
}
