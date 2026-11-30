import { describe, expect, it } from "vitest";
import { buildTripCalendar } from "../trip-calendar";
import type { Trip } from "@/types";

describe("buildTripCalendar", () => {
  it("exports itinerary activities as calendar events with escaped details", () => {
    const trip: Trip = {
      id: "trip-7",
      destination: "Madurai",
      start_date: "2026-12-01",
      end_date: "2026-12-03",
      budget: 10000,
      interests: ["culture"],
      travelers: 2,
      created_at: "2026-01-01",
      status: "completed",
      itinerary_days: [
        {
          day_number: 2,
          title: "Temple day",
          estimated_cost: 100,
          meal_suggestions: {},
          activities: [
            {
              id: "temple",
              time: "09:30",
              title: "Temple, visit",
              description: "See the temple; take photos",
              type: "culture",
              cost: 0,
              duration: "1.5 hours",
              location: { lat: 9.9, lng: 78.1, name: "Meenakshi Temple" },
            },
          ],
        },
      ],
    };

    const calendar = buildTripCalendar(trip);

    expect(calendar).toContain("DTSTART:20261202T093000");
    expect(calendar).toContain("DTEND:20261202T110000");
    expect(calendar).toContain("SUMMARY:Madurai: Temple\\, visit");
    expect(calendar).toContain("DESCRIPTION:Day 2: Temple day\\nSee the temple\\; take photos");
    expect(calendar).toContain("LOCATION:Meenakshi Temple");
    expect(calendar).toContain("END:VCALENDAR");
  });
});
