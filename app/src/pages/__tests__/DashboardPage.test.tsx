import type { ReactNode } from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import DashboardPage from '../DashboardPage';
import { tripsAPI } from '@/services/api';
import toast from 'react-hot-toast';

vi.mock('@/services/api', () => ({
  tripsAPI: {
    getTrips: vi.fn(),
    deleteTrip: vi.fn(),
  },
}));

vi.mock('react-hot-toast', () => ({
  default: {
    error: vi.fn(),
    success: vi.fn(),
  },
}));

vi.mock('@/services/destination-images', () => ({
  getDestinationImage: vi.fn().mockResolvedValue({
    url: 'https://images.example.test/delhi-red-fort.jpg',
    alt: 'Red Fort, Delhi',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:red-fort.jpg',
  }),
  getCuratedDestinationImage: (destination: string) =>
    destination.toLowerCase().includes('tuticorn')
      ? {
          url: 'https://images.example.test/tuticorin-port.jpg',
          alt: 'Tuticorin port terminal',
          attributionUrl: 'https://commons.wikimedia.org/wiki/File:port.jpg',
        }
      : null,
}));

vi.mock('framer-motion', () => ({
  motion: { div: ({ children }: { children: ReactNode }) => <div>{children}</div> },
  AnimatePresence: ({ children }: { children: ReactNode }) => children,
}));

describe('DashboardPage', () => {
  afterEach(() => {
    vi.clearAllTimers();
    vi.useRealTimers();
  });

  beforeEach(() => {
    vi.clearAllMocks();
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

  it('uses the destination image instead of the saved thumbnail and shows trip details', async () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(await screen.findByRole('heading', { name: 'New Delhi' })).toBeTruthy();
    expect((await screen.findByRole('img', { name: 'Red Fort, Delhi' })).getAttribute('src'))
      .toBe('https://images.example.test/delhi-red-fort.jpg');
    expect(screen.getByText('Upcoming')).toBeTruthy();
    expect(screen.getByText('01/12/2099 – 03/12/2099')).toBeTruthy();
    expect(screen.getByText('3 days')).toBeTruthy();
    expect(screen.getByText('₹1,20,000')).toBeTruthy();
  });

  it('prefers curated destination imagery over the saved thumbnail', async () => {
    vi.mocked(tripsAPI.getTrips).mockResolvedValue([
      {
        id: 'trip-2',
        destination: 'Tuticorn, Tamilnadu',
        start_date: '2099-12-01',
        end_date: '2099-12-03',
        budget: 120000,
        interests: ['Culture'],
        travelers: 2,
        thumbnail: 'https://images.example.test/generic-map.jpg',
        created_at: '2099-01-01',
        status: 'completed',
      },
    ]);

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(await screen.findByRole('heading', { name: 'Tuticorn, Tamilnadu' })).toBeTruthy();
    expect(screen.getByRole('img', { name: 'Tuticorin port terminal' }).getAttribute('src'))
      .toBe('https://images.example.test/tuticorin-port.jpg');
  });

  it('allows undo before permanently deleting a trip', async () => {
    vi.mocked(tripsAPI.deleteTrip).mockResolvedValue();

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole('button', { name: 'Delete trip to New Delhi' }));
    expect(screen.getByRole('heading', { name: 'Delete trip to New Delhi?' })).toBeTruthy();
    vi.useFakeTimers();
    fireEvent.click(screen.getByRole('button', { name: /^Delete$/ }));

    expect(screen.queryByRole('heading', { name: 'New Delhi' })).toBeNull();
    expect(screen.getByRole('status').textContent).toContain('permanently deleted in 5 seconds');
    expect(tripsAPI.deleteTrip).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: 'Undo' }));

    expect(screen.getByRole('heading', { name: 'New Delhi' })).toBeTruthy();
    expect(tripsAPI.deleteTrip).not.toHaveBeenCalled();
    expect(toast.success).toHaveBeenCalledWith('Trip restored.');
  });

  it('permanently deletes a trip after the undo window expires', async () => {
    vi.mocked(tripsAPI.deleteTrip).mockResolvedValue();

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole('button', { name: 'Delete trip to New Delhi' }));
    vi.useFakeTimers();
    fireEvent.click(screen.getByRole('button', { name: /^Delete$/ }));

    await act(async () => {
      vi.advanceTimersByTime(5000);
      await Promise.resolve();
    });

    expect(tripsAPI.deleteTrip).toHaveBeenCalledWith('trip-1');
    expect(screen.queryByRole('heading', { name: 'New Delhi' })).toBeNull();
    expect(toast.success).toHaveBeenCalledWith('Trip to New Delhi deleted.');
  });

  it('keeps the trip and shows a clear message when deletion fails', async () => {
    vi.mocked(tripsAPI.deleteTrip).mockRejectedValue(new Error('Request failed'));

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole('button', { name: 'Delete trip to New Delhi' }));
    vi.useFakeTimers();
    fireEvent.click(screen.getByRole('button', { name: /^Delete$/ }));

    await act(async () => {
      vi.advanceTimersByTime(5000);
      await Promise.resolve();
    });

    expect(toast.error).toHaveBeenCalledWith(
      "We couldn't delete this trip right now. Please try again.",
    );
    expect(screen.getByRole('heading', { name: 'New Delhi' })).toBeTruthy();
  });
});
