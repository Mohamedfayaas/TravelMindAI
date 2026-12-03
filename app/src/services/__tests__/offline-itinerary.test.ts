import { describe, expect, it } from "vitest";
import { createOfflineItinerary } from "@/services/offline-itinerary";

describe("createOfflineItinerary", () => {
  it("creates an inclusive, interest-aware local draft without inventing venues", () => {
    const trip = createOfflineItinerary({
      destination: "Palani",
      start_date: "2026-12-10",
      end_date: "2026-12-12",
      budget: 50_000,
      interests: ["Culture"],
      travelers: 2,
    });

    expect(trip.itinerary_days).toHaveLength(3);
    expect(trip.itinerary_days?.[0].activities[0].title).toBe("Explore a cultural site");
    expect(trip.itinerary_days?.[0].activities[0].location).toBeUndefined();
    expect(trip.itinerary_days?.[0].activities[0].cost_is_estimate).toBe(false);
    expect(trip.status).toBe("completed");
  });

  it("supports a single-day draft and rejects reversed dates", () => {
    const trip = createOfflineItinerary({
      destination: "Palani",
      start_date: "2026-12-10",
      end_date: "2026-12-10",
      budget: 50_000,
      interests: [],
      travelers: 1,
    });
    expect(trip.itinerary_days).toHaveLength(1);

    expect(() =>
      createOfflineItinerary({
        destination: "Palani",
        start_date: "2026-12-11",
        end_date: "2026-12-10",
        budget: 50_000,
        interests: [],
        travelers: 1,
      }),
    ).toThrow(/valid trip dates/i);
  });
});
