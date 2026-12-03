import { describe, expect, it } from "vitest";
import { analyzeTripSchedule } from "../calendar-planner";
import type { Trip } from "@/types";

describe("analyzeTripSchedule", () => {
  it("detects overlapping activities and insufficient travel buffers", () => {
    const trip: Trip = {
      id: "schedule-trip",
      destination: "Chennai",
      start_date: "2026-12-01",
      end_date: "2026-12-01",
      budget: 10000,
      interests: [],
      travelers: 1,
      created_at: "2026-01-01",
      status: "completed",
      itinerary_days: [
        {
          day_number: 1,
          title: "Sightseeing",
          estimated_cost: 0,
          meal_suggestions: {},
          activities: [
            {
              id: "a",
              time: "9:00 AM",
              title: "Museum",
              description: "",
              type: "culture",
              cost: 0,
              duration: "1 hour",
              location: { lat: 13.0827, lng: 80.2707, name: "Museum" },
            },
            {
              id: "b",
              time: "10:10 AM",
              title: "Beach",
              description: "",
              type: "sightseeing",
              cost: 0,
              duration: "1 hour",
              location: { lat: 13.1827, lng: 80.2707, name: "Beach" },
            },
            {
              id: "c",
              time: "10:30 AM",
              title: "Lunch",
              description: "",
              type: "food",
              cost: 0,
              duration: "1 hour",
            },
          ],
        },
      ],
    };

    const warnings = analyzeTripSchedule(trip);

    expect(warnings.map((warning) => warning.kind)).toEqual([
      "travel-buffer",
      "overlap",
    ]);
  });
});
