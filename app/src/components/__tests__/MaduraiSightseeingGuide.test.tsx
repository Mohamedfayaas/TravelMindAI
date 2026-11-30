import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { MaduraiSightseeingGuide } from '../MaduraiSightseeingGuide';

describe('MaduraiSightseeingGuide', () => {
  it('shows the city route and switches to the second-day hill route', () => {
    render(<MaduraiSightseeingGuide />);

    expect(screen.getByRole('heading', { name: 'Meenakshi Amman Temple' })).toBeTruthy();
    expect(screen.getByRole('heading', { name: 'Vandiyur Mariamman Teppakulam' })).toBeTruthy();
    const routeUrl = screen.getByRole('link', { name: /open route in maps/i }).getAttribute('href');
    expect(routeUrl).toContain('google.com/maps/dir/');
    if (!routeUrl) throw new Error('Expected a Google Maps route URL');
    expect(new URL(routeUrl).searchParams.get('waypoints')).not.toContain('Meenakshi');

    fireEvent.click(screen.getByRole('button', { name: 'Day 2 — Alagar Hills' }));

    expect(screen.getByRole('heading', { name: 'Azhagar Kovil' })).toBeTruthy();
    expect(screen.getByRole('heading', { name: 'Noopura Ganga' })).toBeTruthy();
    expect(screen.queryByRole('heading', { name: 'Meenakshi Amman Temple' })).toBeNull();
  });

  it('filters all sightseeing stops by category and links each place to Google Maps', () => {
    render(<MaduraiSightseeingGuide />);

    fireEvent.click(screen.getByRole('button', { name: 'Explore all places' }));
    fireEvent.click(screen.getByRole('button', { name: 'Food' }));

    expect(screen.getByRole('heading', { name: 'Konar Mess' })).toBeTruthy();
    expect(screen.queryByRole('heading', { name: 'Azhagar Kovil' })).toBeNull();
    expect(screen.getByRole('link', { name: 'Open Google Maps for Konar Mess' }).getAttribute('href'))
      .toContain('google.com/maps/search/');
  });
});
