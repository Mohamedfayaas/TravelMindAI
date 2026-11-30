import { useParams } from 'react-router-dom';
import { BudgetOptimizerCard } from '@/components/BudgetOptimizerCard';

export default function BudgetPage() {
  const { tripId } = useParams();
  if (!tripId) return <div className="p-6">Trip ID is required.</div>;

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <h1 className="text-2xl font-semibold">Budget Optimizer</h1>
      <p className="text-sm text-slate-500">Destination-based estimates for accommodation, meals, local travel, and activities</p>
      <div className="mt-6">
        <BudgetOptimizerCard tripId={tripId} />
      </div>
    </div>
  );
}
