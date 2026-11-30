import type { ReactNode } from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import DashboardPage from '../DashboardPage';
import { tripsAPI } from '@/services/api';

vi.mock('@/services/api', () => ({
  tripsAPI: {
    getTrips: vi.fn(),
    deleteTrip: vi.fn(),
  },
}));

vi.mock('@/services/destination-images', () => ({
  getDestinationImage: vi.fn().mockResolvedValue(null),
}));

vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: { children: ReactNode }) => <div>{children}</div> },
  AnimatePresence: ({ children }: { children: ReactNode }) => children,
}));

describe('DashboardPage', () => {
  beforeEach(() => {
    vi.mocked(tripsAPI.getTrips).mockResolvedValue([
      {
        id: 'trip-1',
        destination: 'New Delhi',
        start_date: '2099-12-01',
        end_date: '2099-12-03',
        budget: 120000,
        interests: ['Culture'],
        travelers: 2,
        thumbnail: 'https://images.example.test/new-delhi.jpg',
        created_at: '2099-01-01',
        status: 'completed',
      },
    ]);
  });

  it('shows destination imagery, trip timing, duration, and a localized budget', async () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(await screen.findByRole('heading', { name: 'New Delhi' })).toBeTruthy();
    expect(screen.getByRole('img', { name: 'New Delhi trip destination' }).getAttribute('src'))
      .toBe('https://images.example.test/new-delhi.jpg');
    expect(screen.getByText('Upcoming')).toBeTruthy();
    expect(screen.getByText('Dec 1 – Dec 3, 2099')).toBeTruthy();
    expect(screen.getByText('3 days')).toBeTruthy();
    expect(screen.getByText('₹1,20,000')).toBeTruthy();
  });
});
