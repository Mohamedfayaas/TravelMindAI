import type { ReactNode } from 'react';
import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { tripsAPI } from '@/services/api';
import { BudgetOptimizerCard } from '../BudgetOptimizerCard';

vi.mock('@/services/api', () => ({
  tripsAPI: {
    getBudgetAnalysis: vi.fn(),
  },
}));

vi.mock('framer-motion', () => ({
  motion: {
    div: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  },
}));

describe('BudgetOptimizerCard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('warns when the estimated trip cost exceeds the budget', async () => {
    vi.mocked(tripsAPI.getBudgetAnalysis).mockResolvedValue({
      currency_code: 'INR',
      budget_score: 40,
      budget_status: 'Over Budget',
      projected_total_cost: 150_000,
      estimated_remaining_budget: 0,
      savings_potential: 50_000,
      summary: 'The estimated trip cost exceeds the available budget.',
      daily_spending_prediction: [],
      cheaper_alternatives: [],
      ai_recommendations: [],
    });

    render(<BudgetOptimizerCard tripId="trip-1" />);

    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toMatch(/estimated trip cost is over budget by.*50,000/i);
  });
});
