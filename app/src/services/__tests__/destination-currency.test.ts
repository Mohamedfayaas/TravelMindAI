import { describe, expect, it } from 'vitest';
import {
  formatCurrency,
  getBudgetProfile,
  getCurrencyCode,
  getCurrencyName,
} from '../destination-currency';

describe('destination currency', () => {
  it('uses INR and Indian budget presets for Indian destinations', () => {
    expect(getCurrencyCode('Nagercoil, Tamil Nadu, India')).toBe('INR');
    expect(getCurrencyName('INR')).toBe('Indian Rupee');
    expect(getBudgetProfile('INR')).toMatchObject({
      max: 500_000,
      presets: [50_000, 100_000, 250_000, 500_000],
    });
    expect(formatCurrency(25_000, 'INR')).toContain('₹');
  });

  it('uses the destination country currency and scale for international locations', () => {
    expect(getCurrencyCode('Paris, France')).toBe('EUR');
    expect(getCurrencyCode('Tokyo, Japan')).toBe('JPY');
    expect(getCurrencyCode('Bali, Indonesia')).toBe('IDR');
    expect(getBudgetProfile('IDR').max).toBeGreaterThan(100_000);
    expect(formatCurrency(2_000, 'EUR')).toContain('€');
  });

  it('keeps Indian Rupees as the safe default for an unrecognized destination', () => {
    expect(getCurrencyCode('Somewhere not listed')).toBe('INR');
  });
});
