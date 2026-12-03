import { describe, expect, it } from 'vitest';
import { getDestinationInterestSet, getPlannerInterestSelections } from '../destination-interests';

describe('destination-specific interests', () => {
  it('recognizes country and city names in geocoded destinations', () => {
    expect(getDestinationInterestSet('Nagercoil, Tamil Nadu, India')?.label).toBe('India');
    expect(getDestinationInterestSet('Kyoto, Japan')?.label).toBe('Japan');
    expect(getDestinationInterestSet('Paris, France')?.label).toBe('France');
  });

  it('provides local travel interests for the selected destination', () => {
    expect(getDestinationInterestSet('Tokyo, Japan')?.interests).toContain('Temples & shrines');
    expect(getDestinationInterestSet('Bali, Indonesia')?.interests).toContain('Rice terraces');
    expect(getDestinationInterestSet('London, United Kingdom')?.label).toBe('United Kingdom');
  });

  it('provides destination-contextual choices for unlisted locations', () => {
    const destination = getDestinationInterestSet('Windhoek, Namibia');

    expect(destination?.label).toBe('Windhoek, Namibia');
    expect(destination?.interests).toContain('Local food & markets');
    expect(destination?.id).toBe('destination:windhoek namibia');
  });

  it('maps saved experience preferences to matching planner interests', () => {
    expect(
      getPlannerInterestSelections(
        ['local_food', 'nature', 'hidden_gems'],
        ['Adventure', 'Food', 'Culture', 'Nature', 'Local food & markets', 'Hidden gems & local experiences'],
      ),
    ).toEqual(['Food', 'Nature', 'Hidden gems & local experiences']);
  });

  it('returns no interest set for an empty destination', () => {
    expect(getDestinationInterestSet('  ')).toBeNull();
  });
});
