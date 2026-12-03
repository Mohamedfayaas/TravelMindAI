import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertCircle, AlertTriangle, Sparkles, TrendingDown, Wallet } from 'lucide-react';
import { tripsAPI } from '@/services/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { formatCurrency, normalizeCurrencyCode } from '@/services/destination-currency';

interface BudgetOptimizerCardProps {
  tripId: string;
}

interface BudgetAnalysis {
  currency_code: string;
  budget_score: number;
  budget_status: string;
  projected_total_cost: number;
  estimated_remaining_budget: number;
  savings_potential: number;
  summary: string;
  daily_spending_prediction: Array<{
    day_number: number;
    predicted_cost: number;
    accommodation_cost: number;
    food_cost: number;
    transport_cost: number;
    activity_cost: number;
    status: string;
  }>;
  cheaper_alternatives: Array<{
    title: string;
    description: string;
    estimated_savings: number;
    impact: string;
  }>;
  ai_recommendations: Array<{
    title: string;
    description: string;
    estimated_savings: number;
  }>;
}

export function BudgetOptimizerCard({ tripId }: BudgetOptimizerCardProps) {
  const [analysis, setAnalysis] = useState<BudgetAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const loadAnalysis = async () => {
      try {
        setError(null);
        const data = await tripsAPI.getBudgetAnalysis(tripId);
        if (mounted) setAnalysis(data);
      } catch (err) {
        if (mounted) {
          setAnalysis(null);
          setError(err instanceof Error ? err.message : 'Unable to load budget analysis right now.');
        }
      } finally {
        if (mounted) setLoading(false);
      }
    };

    loadAnalysis();
    return () => {
      mounted = false;
    };
  }, [tripId]);

  if (loading) {
    return (
      <Card className="rounded-2xl border-slate-200">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-teal-600" /> Realistic Trip Budget
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-5 w-full" />
          <Skeleton className="h-5 w-3/4" />
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="rounded-2xl border-amber-200 bg-amber-50 shadow-sm">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg text-amber-900">
            <AlertCircle className="h-5 w-5" /> Realistic Trip Budget
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-amber-800">{error}</p>
        </CardContent>
      </Card>
    );
  }

  if (!analysis) {
    return null;
  }

  const currencyCode = normalizeCurrencyCode(analysis.currency_code);
  const amount = (value: number) => formatCurrency(value, currencyCode);

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
      <Card className="rounded-2xl border-slate-200 shadow-sm">
        <CardHeader>
          <div className="flex items-center justify-between gap-3">
            <CardTitle className="flex items-center gap-2 text-lg">
              <Wallet className="h-5 w-5 text-teal-600" /> Realistic Trip Budget
            </CardTitle>
            <Badge variant="secondary" className="rounded-full">
              {analysis.budget_status}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="text-sm text-slate-600">{analysis.summary}</p>
            {analysis.budget_status === 'Budget Not Set' && (
              <p className="mt-2 text-xs font-medium uppercase tracking-wide text-amber-600">
                Add a budget to unlock richer savings insights.
              </p>
            )}
            <div className="mt-3 flex items-center gap-4">
              <div>
                <p className="text-2xl font-semibold text-slate-900">{analysis.budget_score}/100</p>
                <p className="text-xs uppercase tracking-wide text-slate-500">Budget score</p>
              </div>
              <div>
                <p className="text-2xl font-semibold text-slate-900">{amount(analysis.projected_total_cost)}</p>
                <p className="text-xs uppercase tracking-wide text-slate-500">Projected total</p>
              </div>
            </div>
          </div>

          {analysis.budget_status === 'Over Budget' && (
            <div role="alert" className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <p>
                The estimated trip cost is over budget by{' '}
                <strong>{amount(analysis.savings_potential)}</strong>. Review the alternatives below.
              </p>
            </div>
          )}

          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 p-3">
              <p className="text-sm font-medium text-slate-700">Remaining budget</p>
              <p className="mt-1 text-xl font-semibold text-emerald-600">{amount(analysis.estimated_remaining_budget)}</p>
            </div>
            <div className="rounded-2xl border border-slate-200 p-3">
              <p className="text-sm font-medium text-slate-700">Savings potential</p>
              <p className="mt-1 text-xl font-semibold text-amber-600">{amount(analysis.savings_potential)}</p>
            </div>
          </div>

          <div>
            <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-700">
              <TrendingDown className="h-4 w-4" /> Daily spending prediction
            </h3>
            <p className="mb-2 text-xs text-slate-500">
              Group estimate includes a basic stay, three meals, local transport, and listed paid activities. It is a planning estimate, not a live quote.
            </p>
            <div className="space-y-2">
              {analysis.daily_spending_prediction.map((day) => (
                <div key={day.day_number} className="rounded-xl bg-slate-50 px-3 py-2 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span>Day {day.day_number}</span>
                    <span className="font-semibold">{amount(day.predicted_cost)}</span>
                    <span className="text-slate-500">{day.status}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Stay {amount(day.accommodation_cost)} · Meals {amount(day.food_cost)} ·
                    Local travel {amount(day.transport_cost)} · Activities {amount(day.activity_cost)}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-700">
              <AlertTriangle className="h-4 w-4" /> Cheaper alternatives
            </h3>
            <div className="space-y-2">
              {analysis.cheaper_alternatives.map((item) => (
                <div key={item.title} className="rounded-xl border border-slate-200 p-3 text-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-slate-800">{item.title}</span>
                    <Badge variant="outline" className="rounded-full">{item.impact}</Badge>
                  </div>
                  <p className="mt-1 text-slate-600">{item.description}</p>
                  <p className="mt-2 text-xs text-emerald-600">Estimated savings: {amount(item.estimated_savings)}</p>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-2 text-sm font-semibold text-slate-700">AI recommendations</h3>
            <div className="space-y-2">
              {analysis.ai_recommendations.map((item) => (
                <div key={item.title} className="rounded-xl border border-slate-200 p-3 text-sm">
                  <p className="font-medium text-slate-800">{item.title}</p>
                  <p className="mt-1 text-slate-600">{item.description}</p>
                  <p className="mt-2 text-xs text-emerald-600">Potential savings: {amount(item.estimated_savings)}</p>
                </div>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
