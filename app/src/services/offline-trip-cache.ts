import type { Trip } from "@/types";
import { clearTripJournalEntries } from "@/services/trip-journal";

const OFFLINE_TRIP_PREFIX = "travelmind:offline-trip:";
const REMINDER_PREFIX = "travelmind:trip-reminder:";
const TRIP_ORGANIZER_PREFIX = "travelmind:trip-organizer:";

function tripStorageKey(userId: string, tripId: string) {
  return `${OFFLINE_TRIP_PREFIX}${encodeURIComponent(userId)}:${tripId}`;
}

export function saveOfflineTrip(userId: string, trip: Trip) {
  localStorage.setItem(tripStorageKey(userId, String(trip.id)), JSON.stringify(trip));
}

function isTrip(value: unknown): value is Trip {
  if (!value || typeof value !== "object") return false;
  const trip = value as Record<string, unknown>;
  return (
    (typeof trip.id === "string" || typeof trip.id === "number") &&
    typeof trip.destination === "string" &&
    typeof trip.start_date === "string" &&
    typeof trip.end_date === "string" &&
    Array.isArray(trip.itinerary_days)
  );
}

export function getOfflineTrip(userId: string, tripId: string): Trip | null {
  const key = tripStorageKey(userId, tripId);
  const serialized = localStorage.getItem(key);
  if (!serialized) return null;

  try {
    const value: unknown = JSON.parse(serialized);
    if (!isTrip(value)) {
      localStorage.removeItem(key);
      return null;
    }
    return value;
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    localStorage.removeItem(key);
    return null;
  }
}

export function clearPrivateTripData(userId?: string) {
  const prefixes = userId
    ? [
        `${OFFLINE_TRIP_PREFIX}${encodeURIComponent(userId)}:`,
        `${REMINDER_PREFIX}${encodeURIComponent(userId)}:`,
        `${TRIP_ORGANIZER_PREFIX}${encodeURIComponent(userId)}:`,
      ]
    : [OFFLINE_TRIP_PREFIX, REMINDER_PREFIX, TRIP_ORGANIZER_PREFIX];
  const keysToRemove = Object.keys(localStorage).filter((key) =>
    prefixes.some((prefix) => key.startsWith(prefix))
  );
  keysToRemove.forEach((key) => localStorage.removeItem(key));
  void clearTripJournalEntries(userId).catch((error) => {
    console.error("Could not clear private trip journal data.", error);
  });
}
