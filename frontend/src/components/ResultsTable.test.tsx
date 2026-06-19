import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { ResultsTable } from "./ResultsTable.tsx";
import { api } from "../api/client.ts";

// Mock the API module so the component renders without a backend.
vi.mock("../api/client.ts", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api/client.ts")>();
  return {
    ...actual, // keep formatLapTime
    api: {
      results: vi.fn(),
      sprint: vi.fn(),
      stints: vi.fn(),
      sprintStints: vi.fn(),
    },
  };
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("ResultsTable", () => {
  it("renders race classification rows", async () => {
    vi.mocked(api.results).mockResolvedValue([
      {
        position: 1, position_text: "1", driver_code: "VER",
        driver_name: "Max Verstappen", constructor_name: "Red Bull",
        grid: 1, laps: 53, points: 25, status: "Finished",
        fastest_lap_ms: 82145,
      },
    ]);
    render(<ResultsTable year={2024} round={1} kind="race" view="results" />);
    expect(await screen.findByText("Max Verstappen")).toBeInTheDocument();
    expect(screen.getByText("VER")).toBeInTheDocument();
    expect(api.results).toHaveBeenCalledWith(2024, 1);
  });

  it("renders the tyre strategy view and fetches stints", async () => {
    vi.mocked(api.stints).mockResolvedValue([
      {
        driver_code: "VER", driver_name: "Max Verstappen", position: 1,
        stint_number: 1, compound: "MEDIUM", lap_start: 1, lap_end: 30,
      },
    ]);
    render(<ResultsTable year={2024} round={1} kind="race" view="strategy" />);
    expect(await screen.findByText("Max Verstappen")).toBeInTheDocument();
    expect(api.stints).toHaveBeenCalledWith(2024, 1);
    // the results endpoint must NOT be called in strategy view
    expect(api.results).not.toHaveBeenCalled();
  });

  it("shows the pre-2023 message when no stints exist", async () => {
    vi.mocked(api.stints).mockResolvedValue([]);
    render(<ResultsTable year={2021} round={1} kind="race" view="strategy" />);
    await waitFor(() =>
      expect(
        screen.getByText(/only available from 2023/i),
      ).toBeInTheDocument(),
    );
  });
});
