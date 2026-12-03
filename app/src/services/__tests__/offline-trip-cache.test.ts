import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('@/services/trip-journal', () => ({
  clearTripJournalEntries: vi.fn().mockResolvedValue(undefined),
}));

import {
  clearPrivateTripData,
  getOfflineTrip,
  saveOfflineTrip,
} from '@/services/offline-trip-cache';
import type { Trip } from '@/types';

const trip: Trip = {
  id: 'trip-1',
  destination: 'Nagercoil',
  start_date: '2026-12-10',
  end_date: '2026-12-11',
  budget: 10000,
  interests: ['culture'],
  travelers: 2,
  created_at: '2026-12-01T00:00:00Z',
  status: 'completed',
  itinerary_days: [],
};

describe('offline itinerary cache', () => {
  const entries = new Map<string, string>();
  let storage: Storage;

  beforeEach(() => {
    entries.clear();
    storage = {
      get length() {
        return entries.size;
      },
      clear: () => {
        entries.clear();
        Object.keys(storage).forEach((key) => Reflect.deleteProperty(storage, key));
      },
      getItem: (key: string) => entries.get(key) ?? null,
      key: (index: number) => Array.from(entries.keys())[index] ?? null,
      removeItem: (key: string) => {
        entries.delete(key);
        Reflect.deleteProperty(storage, key);
      },
      setItem: (key: string, value: string) => {
        entries.set(key, String(value));
        Object.defineProperty(storage, key, { value: String(value), enumerable: true, configurable: true });
      },
    };
    vi.stubGlobal('localStorage', storage);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('stores itinerary copies separately for each user', () => {
    saveOfflineTrip('user one', trip);

    expect(getOfflineTrip('user one', 'trip-1')).toEqual(trip);
    expect(getOfflineTrip('user two', 'trip-1')).toBeNull();
  });

  it('clears only the signed-out user itinerary copies', () => {
    saveOfflineTrip('user one', trip);
    saveOfflineTrip('user two', { ...trip, id: 'trip-2' });
    localStorage.setItem('travelmind:trip-organizer:user%20one:trip-1', '{"contacts":[]}');
    localStorage.setItem('travelmind:trip-organizer:user%20two:trip-2', '{"contacts":[]}');

    clearPrivateTripData('user one');

    expect(getOfflineTrip('user one', 'trip-1')).toBeNull();
    expect(getOfflineTrip('user two', 'trip-2')).toEqual({ ...trip, id: 'trip-2' });
    expect(localStorage.getItem('travelmind:trip-organizer:user%20one:trip-1')).toBeNull();
    expect(localStorage.getItem('travelmind:trip-organizer:user%20two:trip-2')).not.toBeNull();
  });
});
