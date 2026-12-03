import { AxiosHeaders } from 'axios';
import { cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { TripReadinessCard } from '../TripReadinessCard';
import { api } from '@/services/api';
import type { Trip } from '@/types';

const trip: Trip = {
  id: '42',
  destination: 'Ooty, India',
  start_date: '2027-01-10',
  end_date: '2027-01-12',
  budget: 50000,
  interests: ['nature'],
  travelers: 2,
  created_at: '2026-12-01T10:00:00Z',
  status: 'completed',
};

let originalAdapter: typeof api.defaults.adapter;
let bookingStatuses: Array<{ provider: string; status: 'pending' | 'confirmed' | 'cancelled' }>;
let packingItems: Array<{ is_checked: boolean }>;

beforeEach(() => {
  vi.stubGlobal('localStorage', {
    getItem: () => null,
    removeItem: () => undefined,
    setItem: () => undefined,
  });
  originalAdapter = api.defaults.adapter;
  bookingStatuses = [
    { provider: 'flights', status: 'confirmed' },
    { provider: 'hotels', status: 'pending' },
  ];
  packingItems = [{ is_checked: true }, { is_checked: false }];
  api.defaults.adapter = async (config) => ({
    data: config.url?.endsWith('/booking-status')
      ? bookingStatuses
      : { items: packingItems },
    status: 200,
    statusText: 'OK',
    headers: new AxiosHeaders(),
    config,
  });
});

afterEach(() => {
  cleanup();
  api.defaults.adapter = originalAdapter;
  vi.unstubAllGlobals();
});

describe('TripReadinessCard', () => {
  it('summarizes pending bookings, packing, weather, and reminders', async () => {
    render(
      <MemoryRouter>
        <TripReadinessCard
          trip={trip}
          reminderSet={false}
          weatherAlerts={['Heavy rain is forecast during the trip.']}
        />
      </MemoryRouter>,
    );

    expect(await screen.findByText('1 confirmed · 1 pending · 0 cancelled')).toBeTruthy();
    expect(screen.getByText('1 of 2 items packed')).toBeTruthy();
    expect(screen.getByText(/Heavy rain is forecast/)).toBeTruthy();
    expect(screen.getByText('No departure reminder is set on this browser.')).toBeTruthy();
    expect(screen.getByText('0 of 4 ready')).toBeTruthy();
  });

  it('marks all checks ready when bookings, packing, weather, and reminder are clear', async () => {
    bookingStatuses = [{ provider: 'flights', status: 'confirmed' }];
    packingItems = [{ is_checked: true }];

    render(
      <MemoryRouter>
        <TripReadinessCard trip={trip} reminderSet weatherAlerts={[]} />
      </MemoryRouter>,
    );

    expect(await screen.findByText('4 of 4 ready')).toBeTruthy();
    expect(screen.getByText('1 of 1 items packed')).toBeTruthy();
  });
});
