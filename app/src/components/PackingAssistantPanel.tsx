import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Loader2, Sparkles, ShieldCheck, MapPin, ArrowRight } from 'lucide-react';
import { tripsAPI } from '@/services/api';
import type { PackingAssistantResult } from '@/types';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import toast from 'react-hot-toast';

interface PackingAssistantPanelProps {
  tripId: string;
}

export function PackingAssistantPanel({ tripId }: PackingAssistantPanelProps) {
  const [result, setResult] = useState<PackingAssistantResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [weather, setWeather] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void loadAssistant();
  }, [tripId]);

  const loadAssistant = async () => {
    setError(null);
    setIsLoading(true);
    try {
      const data = await tripsAPI.getPackingAssistant(tripId, weather || undefined);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load packing suggestions');
    } finally {
      setIsLoading(false);
    }
  };

  const handleApplySuggestions = async () => {
    if (!result) return;
    try {
      const items = result.items.map((item) => ({
        item_name: item.item_name,
        category: item.category,
      }));
      await tripsAPI.applyPackingAssistant(tripId, items);
      toast.success('Packing suggestions added to your checklist');
    } catch {
      toast.error('Failed to apply packing suggestions');
    }
  };

  return (
    <Card className="rounded-2xl border-slate-200 shadow-sm">
      <CardHeader>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Sparkles className="h-5 w-5 text-teal-600" /> Smart Packing Assistant
            </CardTitle>
            <p className="text-sm text-slate-600">
              Generate a personalized packing list for the destination, weather, season, and your travel style.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button onClick={loadAssistant} disabled={isLoading} size="sm" className="rounded-xl">
              {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Refresh'}
            </Button>
            <Button onClick={handleApplySuggestions} disabled={!result || isLoading} size="sm" className="rounded-xl">
              Apply Suggestions
            </Button>
            <Link
              to={`/trip/${tripId}/packing-assistant`}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-teal-200 hover:text-teal-600"
            >
              Full packing page
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
          <Textarea
            value={weather}
            onChange={(e) => setWeather(e.target.value)}
            placeholder="Optional weather summary (e.g. humid, rainy, cool nights)"
            rows={2}
          />
          <Button onClick={loadAssistant} disabled={isLoading} className="h-fit rounded-xl">
            {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Generate'}
          </Button>
        </div>

        {error ? (
          <div className="rounded-2xl bg-red-50 p-4 text-sm text-red-700">{error}</div>
        ) : isLoading || !result ? (
          <div className="flex items-center justify-center rounded-2xl bg-slate-50 p-8 text-slate-500">
            <Loader2 className="h-5 w-5 animate-spin" />
            <span className="ml-2">Loading packing suggestions…</span>
          </div>
        ) : (
          <div className="space-y-5">
            <div className="rounded-2xl bg-slate-50 p-4">
              <div className="flex items-start gap-3 text-sm text-slate-700">
                <MapPin className="h-4 w-4 text-teal-500 mt-0.5" />
                <div>
                  <div className="font-semibold">Weather summary</div>
                  <div>{result.weather_summary || 'No weather data provided'}</div>
                </div>
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2 text-sm text-slate-600">
                <div>Season: {result.season || 'Unknown'}</div>
                <div>Travelers: {result.travelers ?? '1'}</div>
                <div>Duration: {result.trip_duration_days ?? 'N/A'} day(s)</div>
                <div>Destination: {result.destination || 'Unknown'}</div>
              </div>
              {result.preferences_summary ? (
                <div className="mt-3 text-sm text-slate-600">
                  <span className="font-semibold">Preferences: </span>
                  {result.preferences_summary}
                </div>
              ) : null}
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                  <ShieldCheck className="h-4 w-4 text-teal-600" /> Recommended items
                </div>
                <div className="space-y-2">
                  {result.items.map((item) => (
                    <div key={item.item_name} className="rounded-2xl border border-slate-200 p-3">
                      <div className="flex items-center justify-between gap-4 text-sm font-semibold text-slate-900">
                        <span>{item.item_name}</span>
                        <Badge className="rounded-full bg-slate-100 text-slate-700">{item.category}</Badge>
                      </div>
                      <p className="mt-2 text-sm text-slate-600">{item.reason}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                  <ShieldCheck className="h-4 w-4 text-cyan-600" /> Expert tips
                </div>
                <div className="space-y-2">
                  {result.recommendations.map((tip) => (
                    <div key={tip} className="rounded-2xl border border-slate-200 p-3 text-sm text-slate-700">
                      {tip}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
