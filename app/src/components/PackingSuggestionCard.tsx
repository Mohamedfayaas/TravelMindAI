import { Badge } from '@/components/ui/badge';
import type { PackingSuggestionItem } from '@/types';

interface PackingSuggestionCardProps {
  item: PackingSuggestionItem;
}

export function PackingSuggestionCard({ item }: PackingSuggestionCardProps) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-slate-900">{item.item_name}</p>
          <p className="mt-1 text-sm text-slate-500">{item.reason}</p>
        </div>
        <Badge variant="outline" className="rounded-full text-xs uppercase">
          {item.category}
        </Badge>
      </div>
    </div>
  );
}
