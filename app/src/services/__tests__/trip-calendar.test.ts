import { describe, expect, it } from "vitest";
import { buildGoogleCalendarUrl, buildTripCalendar } from "../trip-calendar";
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

  it("adds dated weather alerts and unchecked packing tasks to the export", () => {
    const trip: Trip = {
      id: "trip-8",
      destination: "Ooty",
      start_date: "2026-12-01",
      end_date: "2026-12-03",
      budget: 10000,
      interests: ["nature"],
      travelers: 2,
      created_at: "2026-01-01",
      status: "completed",
      itinerary_days: [
        {
          day_number: 2,
          title: "Outdoor day",
          estimated_cost: 100,
          meal_suggestions: {},
          activities: [
            {
              id: "garden",
              time: "1:00 PM",
              title: "Botanical garden",
              description: "Walk the gardens.",
              type: "sightseeing",
              cost: 0,
              duration: "1 hour",
            },
          ],
        },
      ],
    };

    const calendar = buildTripCalendar(trip, {
      weatherAlerts: ["Heavy rain forecast for 2026-12-02 (about 12 mm)."],
      packingItems: [
        { item_name: "Rain jacket", is_checked: false },
        { item_name: "Camera", is_checked: true },
      ],
    });

    expect(calendar).toContain("DTSTART:20261202T130000");
    expect(calendar).toContain("SUMMARY:Weather heads-up");
    expect(calendar).toContain("TRIGGER:-PT12H");
    expect(calendar).toContain("SUMMARY:Pack for Ooty");
    expect(calendar).toContain("Rain jacket");
    expect(calendar).not.toContain("Camera");
  });

  it("creates a Google Calendar trip overview using an exclusive end date", () => {
    const trip: Trip = {
      id: "trip-9",
      destination: "Chennai",
      start_date: "2026-12-01",
      end_date: "2026-12-03",
      budget: 10000,
      interests: [],
      travelers: 1,
      created_at: "2026-01-01",
      status: "completed",
    };

    const url = new URL(buildGoogleCalendarUrl(trip));

    expect(url.hostname).toBe("calendar.google.com");
    expect(url.searchParams.get("dates")).toBe("20261201/20261204");
  });
});
