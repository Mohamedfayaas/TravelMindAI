import { describe, expect, it } from 'vitest';
import { formatDate, formatDateTime } from '../date-format';

describe('date formatting', () => {
  it('formats dates as day/month/year', () => {
    expect(formatDate('2026-12-10')).toBe('10/12/2026');
  });

  it('formats date-times with day/month/year', () => {
    expect(formatDateTime('2026-12-10T09:05:00')).toBe('10/12/2026 09:05');
  });
});
