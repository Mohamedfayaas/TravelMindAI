import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Loader2, CloudRain, MapPin, ShieldCheck, ArrowLeft } from 'lucide-react';
import { tripsAPI } from '@/services/api';
import type { PackingAssistantResult } from '@/types';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Textarea } from '@/components/ui/textarea';
import { PackingSuggestionCard } from '@/components/PackingSuggestionCard';
import toast from 'react-hot-toast';

export default function PackingAssistantPage() {
  const { id } = useParams<{ id: string }>();
  const [result, setResult] = useState<PackingAssistantResult | null>(null);
  const [weather, setWeather] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (id) {
      void loadAssistant(id);
    }
  }, [id]);

  const loadAssistant = async (tripId: string) => {
    setError(null);
    setIsLoading(true);
    try {
      const data = await tripsAPI.getPackingAssistant(tripId, weather || undefined);
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to load packing assistant recommendations.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handleApply = async () => {
    if (!result || !id) return;
    try {
      const items = result.items.map((item) => ({
        item_name: item.item_name,
        category: item.category,
      }));
      await tripsAPI.applyPackingAssistant(id, items);
      toast.success('Packing suggestions applied');
    } catch {
      toast.error('Failed to apply packing suggestions');
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8 py-10">
      <div className="mb-8 text-center">
        <p className="text-sm uppercase tracking-[0.3em] text-teal-600">Smart Packing Assistant</p>
        <h1 className="mt-4 text-4xl font-bold text-slate-900">
          Pack like a pro with AI-powered recommendations
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-sm leading-7 text-slate-600">
          Generate a tailored packing list from destination, weather, trip duration and your travel preferences.
        </p>
      </div>

      <Card className="rounded-3xl border border-slate-200 shadow-sm">
        <CardHeader>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle className="text-xl font-bold text-slate-900">
                Packing assistant settings
              </CardTitle>
              <p className="text-sm text-slate-500">
                Provide optional weather context to improve packing recommendations.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button onClick={() => id && void loadAssistant(id)} disabled={isLoading} className="rounded-xl">
                {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Refresh Suggestions'}
              </Button>
              {id ? (
                <Link
                  to={`/trip/${id}/packing-assistant`}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-teal-200 hover:text-teal-600"
                >
                  <ArrowLeft className="h-4 w-4" /> Back to itinerary
                </Link>
              ) : null}
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          <Textarea
            value={weather}
            onChange={(e) => setWeather(e.target.value)}
            placeholder="Weather note (e.g. rainy evenings and cool mornings)"
            rows={3}
          />
          {error ? (
            <div className="rounded-2xl bg-red-50 p-4 text-sm text-red-700">{error}</div>
          ) : isLoading || !result ? (
            <div className="flex items-center justify-center rounded-3xl border border-dashed border-slate-200 p-10 text-slate-500">
              <Loader2 className="h-5 w-5 animate-spin" />
              <span className="ml-3">Loading packing recommendations…</span>
            </div>
          ) : (
            <div className="space-y-6">
              <div className="grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
                <div className="space-y-4">
                  <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
                    <div className="flex items-center gap-2 text-sm font-semibold text-slate-700">
                      <CloudRain className="h-4 w-4 text-teal-600" />
                      Weather summary
                    </div>
                    <p className="mt-2 text-slate-600">{result.weather_summary ?? 'No weather context provided.'}</p>
                  </div>

                  <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
                    <div className="flex items-center gap-2 text-sm font-semibold text-slate-700">
                      <MapPin className="h-4 w-4 text-cyan-600" />
                      Trip season
                    </div>
                    <p className="mt-2 text-slate-600">{result.season ?? 'Season information unavailable.'}</p>
                    <div className="mt-3 space-y-2 text-sm text-slate-600">
                      <div>Destination: {result.destination ?? 'Unknown'}</div>
                      <div>Duration: {result.trip_duration_days ?? 'N/A'} day(s)</div>
                      <div>Travelers: {result.travelers ?? 1}</div>
                    </div>
                    {result.preferences_summary ? (
                      <p className="mt-3 text-sm text-slate-600">
                        <span className="font-semibold">Preferences: </span>
                        {result.preferences_summary}
                      </p>
                    ) : null}
                  </div>
                </div>

                <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
                  <div className="flex items-center gap-2 text-sm font-semibold text-slate-700">
                    <ShieldCheck className="h-4 w-4 text-cyan-600" />
                    Expert packing tips
                  </div>
                  <div className="mt-4 space-y-3">
                    {result.recommendations.map((tip) => (
                      <div key={tip} className="rounded-2xl bg-white p-3 text-sm text-slate-700 shadow-sm">
                        {tip}
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                {result.items.map((item) => (
                  <PackingSuggestionCard key={item.item_name} item={item} />
                ))}
              </div>

              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="text-sm text-slate-500">
                  {result.items.length} recommended items generated for your trip.
                </div>
                <Button onClick={handleApply} className="rounded-xl bg-gradient-to-r from-teal-500 to-cyan-600 text-white">
                  Apply to Packing Checklist
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
