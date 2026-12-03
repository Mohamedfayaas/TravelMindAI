import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { TripJournal } from '../TripJournal';
import { getTripJournalEntry, saveTripJournalEntry } from '@/services/trip-journal';
import type { DayItinerary } from '@/types';

vi.mock('@/services/trip-journal', () => ({
  getTripJournalEntry: vi.fn(),
  saveTripJournalEntry: vi.fn(),
}));

const days: DayItinerary[] = [
  { day_number: 1, title: 'Arrival', activities: [], meal_suggestions: {}, estimated_cost: 0 },
  { day_number: 2, title: 'Sightseeing', activities: [], meal_suggestions: {}, estimated_cost: 0 },
];

let originalCreateObjectUrl: PropertyDescriptor | undefined;
let originalRevokeObjectUrl: PropertyDescriptor | undefined;

beforeEach(() => {
  vi.mocked(getTripJournalEntry).mockResolvedValue(null);
  vi.mocked(saveTripJournalEntry).mockResolvedValue(undefined);
  originalCreateObjectUrl = Object.getOwnPropertyDescriptor(URL, 'createObjectURL');
  originalRevokeObjectUrl = Object.getOwnPropertyDescriptor(URL, 'revokeObjectURL');
  Object.defineProperty(URL, 'createObjectURL', {
    configurable: true,
    value: vi.fn(() => 'blob:trip-journal-photo'),
  });
  Object.defineProperty(URL, 'revokeObjectURL', {
    configurable: true,
    value: vi.fn(),
  });
});

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  if (originalCreateObjectUrl) {
    Object.defineProperty(URL, 'createObjectURL', originalCreateObjectUrl);
  } else {
    delete (URL as Partial<typeof URL>).createObjectURL;
  }
  if (originalRevokeObjectUrl) {
    Object.defineProperty(URL, 'revokeObjectURL', originalRevokeObjectUrl);
  } else {
    delete (URL as Partial<typeof URL>).revokeObjectURL;
  }
});

describe('TripJournal', () => {
  it('saves notes to the selected itinerary day', async () => {
    render(<TripJournal tripId="trip-7" userId="user-2" days={days} />);

    const notes = await screen.findByRole('textbox', { name: 'Day journal notes' });
    fireEvent.change(notes, { target: { value: 'The sunset by the lake was beautiful.' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save notes' }));

    await waitFor(() => {
      expect(saveTripJournalEntry).toHaveBeenCalledWith(expect.objectContaining({
        userId: 'user-2',
        tripId: 'trip-7',
        dayNumber: 1,
        notes: 'The sunset by the lake was beautiful.',
      }));
    });
  });

  it('stores an image as a local journal photo', async () => {
    render(<TripJournal tripId="trip-7" userId="user-2" days={days} />);

    const photo = new File(['image'], 'sunset.jpg', { type: 'image/jpeg' });
    fireEvent.change(await screen.findByLabelText('Add journal photos'), {
      target: { files: [photo] },
    });

    await waitFor(() => {
      expect(saveTripJournalEntry).toHaveBeenCalledWith(expect.objectContaining({
        dayNumber: 1,
        photos: [expect.objectContaining({
          fileName: 'sunset.jpg',
          blob: photo,
        })],
      }));
    });
    expect(await screen.findByRole('img', { name: 'sunset.jpg' })).toBeTruthy();
  });

  it('loads a separate journal entry when changing itinerary days', async () => {
    vi.mocked(getTripJournalEntry).mockImplementation(async (_userId, _tripId, dayNumber) => ({
      userId: 'user-2',
      tripId: 'trip-7',
      dayNumber,
      notes: `Notes for day ${dayNumber}`,
      photos: [],
      updatedAt: '2026-12-01T10:00:00Z',
    }));

    render(<TripJournal tripId="trip-7" userId="user-2" days={days} />);

    const daySelect = await screen.findByRole('combobox', { name: 'Journal itinerary day' });
    fireEvent.change(daySelect, { target: { value: '2' } });

    expect(await screen.findByDisplayValue('Notes for day 2')).toBeTruthy();
  });
});
