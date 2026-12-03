import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { loadTripOrganizer, saveTripOrganizer } from "@/services/trip-organizer";

describe("trip travel organizer", () => {
  const entries = new Map<string, string>();
  let storage: Storage;

  beforeEach(() => {
    entries.clear();
    storage = {
      get length() {
        return entries.size;
      },
      clear: () => entries.clear(),
      getItem: (key: string) => entries.get(key) ?? null,
      key: (index: number) => Array.from(entries.keys())[index] ?? null,
      removeItem: (key: string) => {
        entries.delete(key);
      },
      setItem: (key: string, value: string) => {
        entries.set(key, String(value));
      },
    };
    vi.stubGlobal("localStorage", storage);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("keeps checklists and emergency contacts scoped to a user and trip", () => {
    const data = {
      contacts: [{ id: "contact-1", name: "Alex", relationship: "Sibling", phone: "+1 555 0100" }],
      checkedDocuments: { "Passport or travel ID": true },
    };
    saveTripOrganizer("user one", "trip-1", data);

    expect(loadTripOrganizer("user one", "trip-1")).toEqual(data);
    expect(loadTripOrganizer("user two", "trip-1")).toEqual({ contacts: [], checkedDocuments: {} });
  });

  it("reports corrupted local organizer data instead of hiding the failure", () => {
    storage.setItem("travelmind:trip-organizer:user:trip-1", "{");

    expect(() => loadTripOrganizer("user", "trip-1")).toThrow(/unreadable/i);
  });
});
