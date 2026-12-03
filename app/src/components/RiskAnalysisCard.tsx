import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, ShieldCheck, MapPin } from 'lucide-react';
import { tripsAPI } from '@/services/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Skeleton } from '@/components/ui/skeleton';

interface RiskAnalysisCardProps {
  tripId: string;
  onReadinessChange?: (alerts: string[] | null) => void;
}

interface RiskAnalysisResult {
  risk_score: number;
  risk_level: string;
  summary: string;
  safety_meter: number;
  risk_factors: string[];
  suggested_actions: string[];
  weather_alerts?: string[];
  weather_forecast_alerts?: string[];
  air_quality_index?: number | null;
  air_quality_alerts?: string[];
  emergency_contacts: {
    police: string;
    ambulance: string;
    embassy_advice: string;
  };
}

export function RiskAnalysisCard({ tripId, onReadinessChange }: RiskAnalysisCardProps) {
  const [analysis, setAnalysis] = useState<RiskAnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    const loadAnalysis = async () => {
      try {
        const data = await tripsAPI.getRiskAnalysis(tripId);
        if (mounted) {
          setAnalysis(data);
          onReadinessChange?.([
            ...(data.weather_forecast_alerts ?? []),
            ...(data.weather_alerts ?? []),
            ...(data.air_quality_alerts ?? []),
          ]);
        }
      } catch {
        if (mounted) {
          setAnalysis(null);
          onReadinessChange?.(null);
        }
      } finally {
        if (mounted) setLoading(false);
      }
    };
    loadAnalysis();
    return () => {
      mounted = false;
    };
  }, [tripId, onReadinessChange]);

  if (loading) {
    return (
      <Card className="rounded-2xl border-slate-200">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-cyan-600" /> Safety Risk Analysis
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-5 w-full" />
          <Skeleton className="h-5 w-3/4" />
        </CardContent>
      </Card>
    );
  }

  if (!analysis) {
    return null;
  }

  const hasEnvironmentalAlerts =
    (analysis.weather_alerts?.length ?? 0) > 0 ||
    (analysis.weather_forecast_alerts?.length ?? 0) > 0 ||
    (analysis.air_quality_alerts?.length ?? 0) > 0;

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
      <Card className="rounded-2xl border-slate-200 shadow-sm">
        <CardHeader>
          <div className="flex items-center justify-between gap-3">
            <CardTitle className="flex items-center gap-2 text-lg">
              <ShieldCheck className="h-5 w-5 text-cyan-600" /> Safety Risk Analysis
            </CardTitle>
            <Badge variant="secondary" className="rounded-full">
              {analysis.risk_level}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="rounded-2xl bg-slate-50 p-4">
            <p className="text-sm text-slate-600">{analysis.summary}</p>
            <div className="mt-3 space-y-3">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-2xl font-semibold text-slate-900">{analysis.risk_score}</p>
                  <p className="text-xs uppercase tracking-wide text-slate-500">Risk score</p>
                </div>
                <div>
                  <p className="text-2xl font-semibold text-slate-900">{analysis.safety_meter}%</p>
                  <p className="text-xs uppercase tracking-wide text-slate-500">Safety meter</p>
                </div>
              </div>
              <Progress value={analysis.safety_meter} className="h-3 rounded-full" />
            </div>
          </div>

          {hasEnvironmentalAlerts && (
            <section
              aria-label="Weather-aware itinerary alerts"
              className="rounded-2xl border border-amber-200 bg-amber-50 p-4"
            >
              <h3 className="flex items-center gap-2 text-sm font-semibold text-amber-950">
                <AlertTriangle className="h-4 w-4 text-amber-700" />
                Weather-aware itinerary alerts
              </h3>
              <div className="mt-3 space-y-3 text-sm text-amber-900">
                {(analysis.weather_forecast_alerts?.length ?? 0) > 0 && (
                  <div>
                    <p className="font-medium">Forecast for your trip dates</p>
                    <ul className="mt-1 list-disc space-y-1 pl-5">
                      {analysis.weather_forecast_alerts?.map((alert) => <li key={alert}>{alert}</li>)}
                    </ul>
                  </div>
                )}
                {(analysis.weather_alerts?.length ?? 0) > 0 && (
                  <div>
                    <p className="font-medium">Current conditions</p>
                    <ul className="mt-1 list-disc space-y-1 pl-5">
                      {analysis.weather_alerts?.map((alert) => <li key={alert}>{alert}</li>)}
                    </ul>
                  </div>
                )}
                {(analysis.air_quality_alerts?.length ?? 0) > 0 && (
                  <div>
                    <p className="font-medium">
                      Air quality{analysis.air_quality_index != null ? ` (AQI ${analysis.air_quality_index})` : ''}
                    </p>
                    <ul className="mt-1 list-disc space-y-1 pl-5">
                      {analysis.air_quality_alerts?.map((alert) => <li key={alert}>{alert}</li>)}
                    </ul>
                  </div>
                )}
              </div>
              <p className="mt-3 text-xs text-amber-800">
                Forecast coverage is limited; verify conditions again near departure and keep indoor alternatives ready.
              </p>
            </section>
          )}

          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 p-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                <AlertTriangle className="h-4 w-4 text-amber-600" /> Top risk factors
              </div>
              <ul className="mt-3 space-y-2 text-sm text-slate-600">
                {analysis.risk_factors.map((factor, index) => (
                  <li key={index} className="list-disc pl-4">{factor}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-2xl border border-slate-200 p-3">
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                <MapPin className="h-4 w-4 text-teal-600" /> Emergency contacts
              </div>
              <div className="mt-3 space-y-2 text-sm text-slate-600">
                <div>Police: {analysis.emergency_contacts.police}</div>
                <div>Ambulance: {analysis.emergency_contacts.ambulance}</div>
                <div>{analysis.emergency_contacts.embassy_advice}</div>
              </div>
            </div>
          </div>

          <div>
            <h3 className="mb-2 text-sm font-semibold text-slate-700">Recommended safety actions</h3>
            <div className="space-y-2">
              {analysis.suggested_actions.map((action, index) => (
                <div key={index} className="rounded-2xl border border-slate-200 p-3 text-sm text-slate-700">
                  {action}
                </div>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
