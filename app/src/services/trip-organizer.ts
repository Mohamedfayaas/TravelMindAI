export interface EmergencyContact {
  id: string;
  name: string;
  relationship: string;
  phone: string;
}

export interface TripOrganizerData {
  contacts: EmergencyContact[];
  checkedDocuments: Record<string, boolean>;
}

export const tripDocumentChecklist = [
  "Passport or travel ID",
  "Tickets and boarding passes",
  "Accommodation confirmations",
  "Travel insurance details",
  "Visa and entry requirements",
] as const;

const STORAGE_PREFIX = "travelmind:trip-organizer:";

function getStorageKey(userId: string, tripId: string) {
  return `${STORAGE_PREFIX}${encodeURIComponent(userId)}:${encodeURIComponent(tripId)}`;
}

function isOrganizerData(value: unknown): value is TripOrganizerData {
  if (!value || typeof value !== "object") return false;
  const data = value as Record<string, unknown>;
  if (!Array.isArray(data.contacts) || !data.checkedDocuments || typeof data.checkedDocuments !== "object") {
    return false;
  }
  const validContacts = data.contacts.every((contact) => {
    if (!contact || typeof contact !== "object") return false;
    const item = contact as Record<string, unknown>;
    return ["id", "name", "relationship", "phone"].every((key) => typeof item[key] === "string");
  });
  const validChecklist = Object.entries(data.checkedDocuments).every(
    ([key, checked]) => typeof key === "string" && typeof checked === "boolean",
  );
  return validContacts && validChecklist;
}

export function loadTripOrganizer(userId: string, tripId: string): TripOrganizerData {
  const serialized = localStorage.getItem(getStorageKey(userId, tripId));
  if (!serialized) return { contacts: [], checkedDocuments: {} };

  let value: unknown;
  try {
    value = JSON.parse(serialized);
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new Error("Saved trip organizer data is unreadable. Clear this browser's site data to reset it.");
    }
    throw error;
  }
  if (!isOrganizerData(value)) {
    throw new Error("Saved trip organizer data is invalid and could not be loaded.");
  }
  return value;
}

export function saveTripOrganizer(userId: string, tripId: string, data: TripOrganizerData) {
  localStorage.setItem(getStorageKey(userId, tripId), JSON.stringify(data));
}

export function getTripOrganizerStoragePrefix() {
  return STORAGE_PREFIX;
}
