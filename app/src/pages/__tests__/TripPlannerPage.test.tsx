import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import TripPlannerPage from '../TripPlannerPage';
import { realtimeAPI, userAPI } from '@/services/api';

const { startGeneration } = vi.hoisted(() => ({
  startGeneration: vi.fn(),
}));

vi.mock('@/services/api', () => ({
  realtimeAPI: {
    geocode: vi.fn(),
    getRate: vi.fn(),
    getWeather: vi.fn(),
    getAirQuality: vi.fn(),
    getForecast: vi.fn(),
  },
  tripsAPI: {
    surpriseDestination: vi.fn(),
  },
  userAPI: {
    getPreferences: vi.fn(),
  },
}));

vi.mock('@/context/AuthContext', () => ({
  useAuth: () => ({ user: { id: 'test-user' } }),
}));

vi.mock('@/hooks/use-trip-stream', () => ({
  useTripStream: () => ({
    days: [],
    status: {
      isConnecting: false,
      isStreaming: false,
      isComplete: false,
      isError: false,
      errorMessage: null,
      fallbackNotice: null,
      daysGenerated: 0,
      totalTokensUsed: null,
      tripId: null,
    },
    startGeneration,
  }),
}));

vi.mock('framer-motion', () => ({
  motion: {
    div: ({ children, ...props }: HTMLAttributes<HTMLDivElement> & { children?: ReactNode }) => (
      <div {...props}>{children}</div>
    ),
    form: ({ children, ...props }: HTMLAttributes<HTMLFormElement> & { children?: ReactNode }) => (
      <form {...props}>{children}</form>
    ),
    h2: ({ children, ...props }: HTMLAttributes<HTMLHeadingElement> & { children?: ReactNode }) => (
      <h2 {...props}>{children}</h2>
    ),
    button: ({
      children,
      ...props
    }: ButtonHTMLAttributes<HTMLButtonElement> & { children?: ReactNode }) => (
      <button {...props}>{children}</button>
    ),
  },
  AnimatePresence: ({ children }: { children: ReactNode }) => children,
}));

vi.mock('@/components/VoiceControl', () => ({ VoiceControl: () => null }));
vi.mock('@/components/realtime/InteractiveMapPanel', () => ({ default: () => null }));
vi.mock('@/components/ui/slider', () => ({
  Slider: ({
    value,
    min,
    max,
    step,
    onValueChange,
  }: {
    value: number[];
    min: number;
    max: number;
    step: number;
    onValueChange: (value: number[]) => void;
  }) => (
    <input
      aria-label="Trip budget slider"
      type="range"
      min={min}
      max={max}
      step={step}
      value={value[0]}
      onChange={(event) => onValueChange([Number(event.target.value)])}
    />
  ),
}));

describe('TripPlannerPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(userAPI.getPreferences).mockResolvedValue({
      dietary_restrictions: ['vegetarian'],
      travel_style: 'budget',
      preferred_pace: 'relaxed',
      experience_preferences: ['local_food', 'nature'],
      accessibility_needs: ['low_walking'],
      preferred_transport: 'public_transit',
      sustainability_priority: true,
    });
    vi.mocked(realtimeAPI.geocode).mockResolvedValue({ raw: [] } as never);
    vi.mocked(realtimeAPI.getRate).mockResolvedValue({
      base: 'USD',
      target: 'INR',
      rate: 80,
    });
    startGeneration.mockResolvedValue(undefined);
  });

  it('shows the saved profile and preselects matching trip interests', async () => {
    render(
      <MemoryRouter>
        <TripPlannerPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText(/budget style · relaxed pace/i)).toBeTruthy();
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Food' }).getAttribute('aria-pressed')).toBe('true');
      expect(screen.getByRole('button', { name: 'Nature' }).getAttribute('aria-pressed')).toBe('true');
    });
    expect(screen.getByRole('link', { name: 'Edit preferences' }).getAttribute('href')).toBe('/preferences');
  });

  it('supports the higher budget cap and shows a smart category plan', async () => {
    render(
      <MemoryRouter>
        <TripPlannerPage />
      </MemoryRouter>,
    );

    const slider = screen.getByRole('slider', { name: 'Trip budget slider' }) as HTMLInputElement;
    expect(slider.max).toBe('500000');
    expect(await screen.findByText('Smart budget plan')).toBeTruthy();
    expect(screen.getByText('Emergency buffer')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: /Maximum flexibility/ }));
    await waitFor(() => expect(slider.value).toBe('500000'));
  });

  it('converts an INR budget to USD when the destination changes to the United States', async () => {
    render(
      <MemoryRouter>
        <TripPlannerPage />
      </MemoryRouter>,
    );

    const destination = screen.getByRole('textbox', { name: 'Where do you want to go?' });
    fireEvent.change(destination, { target: { value: 'New York, USA' } });

    await waitFor(() => {
      expect(realtimeAPI.getRate).toHaveBeenCalledWith('USD', 'INR');
      expect(screen.getByRole('slider', { name: 'Trip budget slider' })).toHaveProperty('value', '125');
    });
    expect(screen.getByText(/1 USD = ₹80/i)).toBeTruthy();
  });

  it('fills inclusive dates from a quick trip duration', async () => {
    const { container } = render(
      <MemoryRouter>
        <TripPlannerPage />
      </MemoryRouter>,
    );
    await screen.findByText(/budget style · relaxed pace/i);

    fireEvent.click(screen.getByRole('button', { name: '3 days' }));

    const startDate = container.querySelector<HTMLInputElement>('#start_date')?.value ?? '';
    const endDate = container.querySelector<HTMLInputElement>('#end_date')?.value ?? '';
    expect(startDate).not.toBe('');
    expect(endDate).not.toBe('');
    expect((Date.parse(`${endDate}T00:00:00Z`) - Date.parse(`${startDate}T00:00:00Z`)) / 86_400_000 + 1).toBe(3);
    expect(screen.getByText('3-day trip')).toBeTruthy();
  });

  it('shows destination search failures and keeps the entered destination', async () => {
    vi.mocked(realtimeAPI.geocode)
      .mockRejectedValueOnce(new Error('Network unavailable'))
      .mockResolvedValueOnce({
        raw: [{ display_name: 'Windhoek, Namibia', lat: '-22.56', lon: '17.08' }],
      } as never);
    render(
      <MemoryRouter>
        <TripPlannerPage />
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByRole('textbox', { name: 'Where do you want to go?' }), {
      target: { value: 'Windhoek' },
    });

    expect((await screen.findByRole('alert')).textContent).toMatch(/destination search failed/i);
    expect(
      (screen.getByRole('textbox', { name: 'Where do you want to go?' }) as HTMLInputElement).value,
    ).toBe('Windhoek');
    fireEvent.click(screen.getByRole('button', { name: 'Retry search' }));
    expect(await screen.findByRole('button', { name: 'Windhoek, Namibia' })).toBeTruthy();
  });

  it('allows a same-day itinerary', async () => {
    const { container } = render(
      <MemoryRouter>
        <TripPlannerPage />
      </MemoryRouter>,
    );
    await screen.findByText(/budget style · relaxed pace/i);
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Food' }).getAttribute('aria-pressed')).toBe('true');
    });

    const destinationInput = screen.getByRole('textbox', { name: 'Where do you want to go?' });
    fireEvent.change(destinationInput, { target: { value: 'Paris' } });
    fireEvent.change(container.querySelector('#start_date')!, {
      target: { value: '2026-12-10' },
    });
    fireEvent.change(container.querySelector('#end_date')!, {
      target: { value: '2026-12-10' },
    });
    fireEvent.submit(screen.getByRole('button', { name: 'Generate Itinerary' }).closest('form')!);

    await waitFor(() => {
      expect(startGeneration).toHaveBeenCalledWith(
        expect.objectContaining({
          destination: 'Paris',
          start_date: '2026-12-10',
          end_date: '2026-12-10',
        }),
      );
    });
  });
});
