import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Trip } from "@/types";
import {
  getDueWeatherReminders,
  removeWeatherReminder,
  scheduleWeatherReminders,
} from "../trip-reminders";

const trip: Trip = {
  id: "42",
  destination: "Ooty",
  start_date: "2027-01-10",
  end_date: "2027-01-12",
  budget: 10000,
  interests: [],
  travelers: 1,
  created_at: "2026-12-01",
  status: "completed",
};

const storedValues = new Map<string, string>();

beforeEach(() => {
  storedValues.clear();
  vi.stubGlobal("localStorage", {
    get length() {
      return storedValues.size;
    },
    key(index: number) {
      return Array.from(storedValues.keys())[index] ?? null;
    },
    getItem(key: string) {
      return storedValues.get(key) ?? null;
    },
    setItem(key: string, value: string) {
      storedValues.set(key, String(value));
    },
    removeItem(key: string) {
      storedValues.delete(key);
    },
    clear() {
      storedValues.clear();
    },
  });
});

afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

describe("weather-aware trip reminders", () => {
  it("schedules only dated forecast alerts within the trip and removes them after delivery", () => {
    const now = new Date(2027, 0, 9, 10).getTime();
    const scheduled = scheduleWeatherReminders(
      "user-1",
      trip,
      [
        "Heavy rain forecast for 2027-01-10 (12 mm).",
        "Heavy rain forecast for 2027-01-13 (10 mm).",
        "Current weather is windy.",
      ],
      now,
    );

    expect(scheduled).toBe(1);
    const due = getDueWeatherReminders(
      "user-1",
      new Date(2027, 0, 10, 8, 1).getTime(),
    );
    expect(due).toHaveLength(1);
    expect(due[0].date).toBe("2027-01-10");

    removeWeatherReminder("user-1", "42", "2027-01-10");
    expect(getDueWeatherReminders("user-1", Date.now())).toHaveLength(0);
  });
});
