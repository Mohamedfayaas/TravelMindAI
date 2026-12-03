import { describe, expect, it } from "vitest";
import {
  allocateTripBudget,
  getTripBudgetSummary,
  getTripDayCount,
} from "../budget-allocation";

describe("allocateTripBudget", () => {
  it("allocates the entered trip budget across days and expense types without losing the remainder", () => {
    const days = [1, 2].map((day) => allocateTripBudget(10_001, 2, day));

    expect(days.map((allocation) => allocation.total)).toEqual([5_001, 5_000]);
    expect(
      days.reduce(
        (sum, allocation) =>
          sum +
          allocation.transport +
          allocation.accommodation +
          allocation.meals +
          allocation.activities +
          allocation.buffer,
        0
      )
    ).toBe(10_001);
  });

  it("calculates a daily target and an emergency buffer while allocating the full trip budget", () => {
    const summary = getTripBudgetSummary(10_001, 2);

    expect(summary.dailyTarget).toBe(5_000.5);
    expect(summary.emergencyBuffer).toBe(501);
    expect(
      summary.transport + summary.accommodation + summary.meals +
      summary.activities + summary.emergencyBuffer
    ).toBe(10_001);
  });

  it("counts travel dates inclusively, including a one-day trip", () => {
    expect(getTripDayCount("2026-12-03", "2026-12-03")).toBe(1);
    expect(getTripDayCount("2026-12-03", "2026-12-05")).toBe(3);
    expect(getTripDayCount("2026-12-05", "2026-12-03")).toBeNull();
  });
});
