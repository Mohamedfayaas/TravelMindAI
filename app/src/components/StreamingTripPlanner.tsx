/**
 * StreamingTripPlanner Component
 *
 * Demonstrates WebSocket-based streaming trip generation with real-time UI updates.
 * Shows a form for trip parameters and displays days as they're generated.
 */

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useTripStream, type TripGenerationParams } from "@/hooks/use-trip-stream";
import { AlertCircle, Loader2 } from "lucide-react";
import {
  formatCurrency,
  getBudgetProfile,
  getCurrencyCode,
  getCurrencyName,
} from "@/services/destination-currency";

interface StreamingTripPlannerProps {
  onTripComplete?: (tripData: any) => void;
}

export function StreamingTripPlanner({
  onTripComplete,
}: StreamingTripPlannerProps) {
  const { days, status, startGeneration, reset } = useTripStream();
  const [formData, setFormData] = useState({
    destination: "Paris",
    start_date: "2024-08-01",
    end_date: "2024-08-05",
    budget: 3000,
    interests: ["culture", "food", "art"],
    travelers: 2,
  });
  const currencyCode = getCurrencyCode(formData.destination);
  const budgetProfile = getBudgetProfile(currencyCode);
  const previousCurrency = useRef(currencyCode);

  useEffect(() => {
    if (previousCurrency.current === currencyCode) return;
    previousCurrency.current = currencyCode;
    setFormData((previous) => ({ ...previous, budget: budgetProfile.defaultBudget }));
  }, [budgetProfile.defaultBudget, currencyCode]);

  const handleStartGeneration = async () => {
    await startGeneration({
      destination: formData.destination,
      start_date: formData.start_date,
      end_date: formData.end_date,
      budget: formData.budget,
      interests: formData.interests,
      travelers: formData.travelers,
    } as TripGenerationParams);
  };

  if (status.isStreaming || status.isComplete) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-bold">
            {status.isStreaming ? "Generating Itinerary..." : "Itinerary Ready"}
          </h2>
          {status.isStreaming && <Loader2 className="h-6 w-6 animate-spin" />}
        </div>

        <div className="text-sm text-gray-600">
          Days generated: {status.daysGenerated}
          {status.totalTokensUsed && ` | Tokens: ${status.totalTokensUsed}`}
        </div>

        {/* Display generated days */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {days.map((item) => (
            <Card key={item.day_number}>
              <CardHeader>
                <CardTitle className="text-lg">
                  Day {item.day_number}: {item.day.title}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {item.day.location && (
                  <p className="text-sm font-semibold">
                    📍 {item.day.location.name}
                  </p>
                )}
                <p className="text-sm text-gray-600">
                  {item.day.activities.length} activities
                </p>
                <p className="text-sm font-medium">
                  Estimated: {formatCurrency(item.day.estimated_cost, currencyCode)}
                </p>

                {/* Activities preview */}
                <div className="mt-2 space-y-1 text-xs">
                  {item.day.activities.slice(0, 3).map((activity, idx) => (
                    <div key={idx} className="truncate text-gray-600">
                      {activity.time} - {activity.title}
                    </div>
                  ))}
                  {item.day.activities.length > 3 && (
                    <div className="text-gray-500">
                      +{item.day.activities.length - 3} more
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {status.isComplete && (
          <div className="flex gap-2">
            <Button
              onClick={() => {
                if (onTripComplete) {
                  onTripComplete({ days: days.map((d) => d.day) });
                }
              }}
            >
              Save Trip
            </Button>
            <Button variant="outline" onClick={reset}>
              Generate Another
            </Button>
          </div>
        )}
      </div>
    );
  }

  if (status.isError) {
    return (
      <Card className="border-red-200 bg-red-50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-red-900">
            <AlertCircle className="h-5 w-5" />
            Generation Error
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-red-800">{status.errorMessage}</p>
          <Button onClick={reset} variant="outline">
            Try Again
          </Button>
        </CardContent>
      </Card>
    );
  }

  // Rendering the form for trip input
  return (
    <Card>
      <CardHeader>
        <CardTitle>Plan Your Trip</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <Label htmlFor="destination">Destination</Label>
            <Input
              id="destination"
              value={formData.destination}
              onChange={(e) =>
                setFormData({ ...formData, destination: e.target.value })
              }
            />
          </div>

          <div>
            <Label htmlFor="budget">Budget · {currencyCode} ({getCurrencyName(currencyCode)})</Label>
            <Input
              id="budget"
              type="number"
              min={budgetProfile.min}
              max={budgetProfile.max}
              step={budgetProfile.step}
              value={formData.budget}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  budget: Math.max(budgetProfile.min, Math.min(
                    budgetProfile.max,
                    parseInt(e.target.value) || budgetProfile.min,
                  )),
                })
              }
            />
          </div>

          <div>
            <Label htmlFor="start_date">Start Date</Label>
            <Input
              id="start_date"
              type="date"
              value={formData.start_date}
              onChange={(e) =>
                setFormData({ ...formData, start_date: e.target.value })
              }
            />
          </div>

          <div>
            <Label htmlFor="end_date">End Date</Label>
            <Input
              id="end_date"
              type="date"
              value={formData.end_date}
              onChange={(e) =>
                setFormData({ ...formData, end_date: e.target.value })
              }
            />
          </div>

          <div>
            <Label htmlFor="travelers">Travelers</Label>
            <Input
              id="travelers"
              type="number"
              min="1"
              value={formData.travelers}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  travelers: parseInt(e.target.value) || 1,
                })
              }
            />
          </div>

          <div>
            <Label htmlFor="interests">Interests (comma-separated)</Label>
            <Input
              id="interests"
              value={formData.interests.join(", ")}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  interests: e.target.value
                    .split(",")
                    .map((i) => i.trim())
                    .filter((i) => i),
                })
              }
            />
          </div>
        </div>

        <Button
          onClick={handleStartGeneration}
          disabled={status.isConnecting}
          className="w-full"
        >
          {status.isConnecting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Connecting...
            </>
          ) : (
            "Generate Trip with Streaming"
          )}
        </Button>
      </CardContent>
    </Card>
  );
}
