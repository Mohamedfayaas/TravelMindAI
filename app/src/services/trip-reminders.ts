import type { Trip } from "@/types";

const REMINDER_PREFIX = "travelmind:trip-reminder:";

export interface TripReminder {
  userId: string;
  tripId: string;
  destination: string;
  fireAt: number;
}

function reminderKey(userId: string, tripId: string) {
  return `${REMINDER_PREFIX}${encodeURIComponent(userId)}:${tripId}`;
}

export function scheduleTripReminder(userId: string, trip: Trip) {
  const [year, month, day] = trip.start_date.split("-").map(Number);
  const tripStart = new Date(year, month - 1, day, 9);
  const fireAt = tripStart.getTime() - 24 * 60 * 60 * 1000;
  if (fireAt <= Date.now()) {
    throw new Error("The one-day-before reminder time has already passed.");
  }

  const reminder: TripReminder = {
    userId,
    tripId: String(trip.id),
    destination: trip.destination,
    fireAt,
  };
  localStorage.setItem(
    reminderKey(userId, String(trip.id)),
    JSON.stringify(reminder)
  );
  return new Date(fireAt);
}

export function getTripReminder(userId: string, tripId: string) {
  const serialized = localStorage.getItem(reminderKey(userId, tripId));
  if (!serialized) return null;
  try {
    const value: unknown = JSON.parse(serialized);
    if (
      !value ||
      typeof value !== "object" ||
      !("fireAt" in value) ||
      !("destination" in value) ||
      typeof value.fireAt !== "number" ||
      typeof value.destination !== "string"
    ) {
      localStorage.removeItem(reminderKey(userId, tripId));
      return null;
    }
    return value.fireAt;
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    localStorage.removeItem(reminderKey(userId, tripId));
    return null;
  }
}

export function getDueTripReminders(userId: string, now = Date.now()) {
  const userPrefix = `${REMINDER_PREFIX}${encodeURIComponent(userId)}:`;
  const due: TripReminder[] = [];
  for (const key of Object.keys(localStorage)) {
    if (!key.startsWith(userPrefix)) continue;
    const serialized = localStorage.getItem(key);
    if (!serialized) continue;
    try {
      const value: unknown = JSON.parse(serialized);
      if (
        !value ||
        typeof value !== "object" ||
        !("userId" in value) ||
        !("tripId" in value) ||
        !("destination" in value) ||
        !("fireAt" in value) ||
        value.userId !== userId ||
        typeof value.tripId !== "string" ||
        typeof value.destination !== "string" ||
        typeof value.fireAt !== "number"
      ) {
        localStorage.removeItem(key);
        continue;
      }
      if (value.fireAt <= now) due.push(value as TripReminder);
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
      localStorage.removeItem(key);
    }
  }
  return due;
}

export function removeTripReminder(userId: string, tripId: string) {
  localStorage.removeItem(reminderKey(userId, tripId));
}
