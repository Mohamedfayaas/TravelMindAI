import { describe, expect, it } from "vitest";
import type { Activity } from "@/types";
import { getActivityCostEstimate } from "../activity-cost-estimate";

function activity(overrides: Partial<Activity> = {}): Activity {
  return {
    id: "activity-1",
    time: "09:00",
    title: "Visit",
    description: "Explore the place.",
    type: "sightseeing",
    cost: 0,
    duration: "1 hour",
    ...overrides,
  };
}

describe("getActivityCostEstimate", () => {
  it("uses the listed fee charge for all travelers", () => {
    const estimate = getActivityCostEstimate(
      activity({
        location: {
          lat: 8.7,
          lng: 77.6,
          name: "Museum",
          charge: "₹250 per person",
        },
      }),
      2,
    );

    expect(estimate.amount).toBe(500);
    expect(estimate.note).toContain("listed venue charge");
  });

  it("estimates missing museum fees by category", () => {
    const estimate = getActivityCostEstimate(
      activity({
        location: {
          lat: 8.7,
          lng: 77.6,
          name: "City Museum",
          category: "Museum",
        },
      }),
      2,
    );

    expect(estimate.amount).toBe(300);
    expect(estimate.note).toContain("2 traveler(s)");
  });

  it("uses zero for listed no-fee venues and keeps existing itinerary costs", () => {
    const freeEstimate = getActivityCostEstimate(
      activity({
        location: {
          lat: 8.7,
          lng: 77.6,
          name: "Temple",
          fee: "no",
        },
      }),
      2,
    );
    const existingEstimate = getActivityCostEstimate(activity({ cost: 450 }), 2);

    expect(freeEstimate.amount).toBe(0);
    expect(existingEstimate.amount).toBe(450);
  });
});
