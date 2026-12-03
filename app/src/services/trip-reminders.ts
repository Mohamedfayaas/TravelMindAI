import type { Trip } from "@/types";

const REMINDER_PREFIX = "travelmind:trip-reminder:";
const WEATHER_REMINDER_PREFIX = "travelmind:weather-reminder:";

export interface TripReminder {
  userId: string;
  tripId: string;
  destination: string;
  fireAt: number;
}

export interface WeatherReminder {
  userId: string;
  tripId: string;
  destination: string;
  date: string;
  fireAt: number;
  alerts: string[];
}

function reminderKey(userId: string, tripId: string) {
  return `${REMINDER_PREFIX}${encodeURIComponent(userId)}:${tripId}`;
}

function weatherReminderKey(userId: string, tripId: string, date: string) {
  return `${WEATHER_REMINDER_PREFIX}${encodeURIComponent(userId)}:${tripId}:${date}`;
}

function getStorageKeys() {
  const keys: string[] = [];
  for (let index = 0; index < localStorage.length; index += 1) {
    const key = localStorage.key(index);
    if (key) keys.push(key);
  }
  return keys;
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
  for (const key of getStorageKeys()) {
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

export function scheduleWeatherReminders(
  userId: string,
  trip: Trip,
  alerts: string[],
  now = Date.now(),
) {
  const tripId = String(trip.id);
  const userPrefix = `${WEATHER_REMINDER_PREFIX}${encodeURIComponent(userId)}:${tripId}:`;
  getStorageKeys()
    .filter((key) => key.startsWith(userPrefix))
    .forEach((key) => localStorage.removeItem(key));

  const alertsByDate = new Map<string, string[]>();
  for (const alert of alerts) {
    const dateMatch = alert.match(/\b(\d{4}-\d{2}-\d{2})\b/);
    if (!dateMatch || dateMatch[1] < trip.start_date || dateMatch[1] > trip.end_date) continue;
    const dateAlerts = alertsByDate.get(dateMatch[1]) ?? [];
    dateAlerts.push(alert);
    alertsByDate.set(dateMatch[1], dateAlerts);
  }

  let scheduledCount = 0;
  for (const [date, dateAlerts] of alertsByDate) {
    const [year, month, day] = date.split("-").map(Number);
    const fireAt = new Date(year, month - 1, day, 8).getTime();
    if (fireAt <= now) continue;
    const reminder: WeatherReminder = {
      userId,
      tripId,
      destination: trip.destination,
      date,
      fireAt,
      alerts: dateAlerts,
    };
    localStorage.setItem(
      weatherReminderKey(userId, tripId, date),
      JSON.stringify(reminder),
    );
    scheduledCount += 1;
  }
  return scheduledCount;
}

export function getDueWeatherReminders(userId: string, now = Date.now()) {
  const userPrefix = `${WEATHER_REMINDER_PREFIX}${encodeURIComponent(userId)}:`;
  const due: WeatherReminder[] = [];
  for (const key of getStorageKeys()) {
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
        !("date" in value) ||
        !("fireAt" in value) ||
        !("alerts" in value) ||
        value.userId !== userId ||
        typeof value.tripId !== "string" ||
        typeof value.destination !== "string" ||
        typeof value.date !== "string" ||
        typeof value.fireAt !== "number" ||
        !Array.isArray(value.alerts) ||
        !value.alerts.every((alert) => typeof alert === "string")
      ) {
        localStorage.removeItem(key);
        continue;
      }
      if (value.fireAt <= now) due.push(value as WeatherReminder);
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
      localStorage.removeItem(key);
    }
  }
  return due;
}

export function removeWeatherReminder(userId: string, tripId: string, date: string) {
  localStorage.removeItem(weatherReminderKey(userId, tripId, date));
}
