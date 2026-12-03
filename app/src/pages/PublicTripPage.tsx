/**
 * PublicTripPage Component
 *
 * Page for viewing a publicly shared trip (accessible without authentication).
 * Displays the itinerary and provides an option to copy the trip if logged in.
 */

import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Loader2, Copy, MapPin, Calendar, DollarSign } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { formatDate } from "@/services/date-format";
import { formatCurrency, getCurrencyCode } from "@/services/destination-currency";

interface PublicTrip {
  id: number;
  destination: string;
  start_date: string;
  end_date: string;
  budget: number;
  currency_code?: string;
  interests: string[];
  travelers: number;
  itinerary_days: any[];
  shared_at: string;
}

const BASE_API = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export function PublicTripPage() {
  const { token: shareToken } = useParams<{ token: string }>();
  const { user, token: authToken } = useAuth();
  const [trip, setTrip] = useState<PublicTrip | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isCopying, setIsCopying] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);
  const [copySuccess, setCopySuccess] = useState(false);

  useEffect(() => {
    const fetchTrip = async () => {
      try {
        const response = await fetch(`${BASE_API}/public/trips/${shareToken}`);
        if (!response.ok) {
          const data = await response.json();
          setError(data.detail || "Failed to load trip");
          return;
        }

        const data: PublicTrip = await response.json();
        setTrip(data);
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Failed to load trip"
        );
      } finally {
        setIsLoading(false);
      }
    };

    if (shareToken) {
      fetchTrip();
    }
  }, [shareToken]);

  const handleCopyTrip = async () => {
    if (!user || !authToken) return;

    setIsCopying(true);
    setCopyError(null);
    setCopySuccess(false);

    try {
      const response = await fetch(`${BASE_API}/public/trips/${shareToken}/copy`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${authToken}`,
        },
      });

      if (!response.ok) {
        const data = await response.json();
        setCopyError(data.detail || "Failed to copy trip");
        return;
      }

      const data = await response.json();
      setCopySuccess(true);

      // Optionally redirect to the new trip
      setTimeout(() => {
        window.location.href = `/trip/${data.new_trip_id}`;
      }, 2000);
    } catch (err) {
      setCopyError(
        err instanceof Error ? err.message : "Failed to copy trip"
      );
    } finally {
      setIsCopying(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-4xl mx-auto p-4">
        <Card className="border-red-200 bg-red-50">
          <CardHeader>
            <CardTitle className="text-red-900">Trip Not Found</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-red-800">{error}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!trip) {
    return null;
  }

  const startDate = formatDate(trip.start_date);
  const endDate = formatDate(trip.end_date);
  const currencyCode = trip.currency_code ?? getCurrencyCode(trip.destination);

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6">
      {/* Header */}
      <div className="space-y-2">
        <h1 className="text-4xl font-bold">{trip.destination}</h1>
        <div className="flex flex-wrap gap-4 text-sm text-gray-600">
          <div className="flex items-center gap-1">
            <Calendar className="h-4 w-4" />
            {startDate} to {endDate}
          </div>
          <div className="flex items-center gap-1">
            <DollarSign className="h-4 w-4" />
            {formatCurrency(trip.budget, currencyCode)} budget
          </div>
          <div className="flex items-center gap-1">
            <MapPin className="h-4 w-4" />
            {trip.travelers} {trip.travelers === 1 ? "traveler" : "travelers"}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {trip.interests.map((interest) => (
            <span
              key={interest}
              className="inline-block bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs"
            >
              {interest}
            </span>
          ))}
        </div>
      </div>

      {/* Copy button (if authenticated) */}
      {user && (
        <div className="space-y-2">
          {copySuccess && (
            <div className="rounded-md bg-green-50 p-3 text-sm text-green-800">
              ✅ Trip copied! Redirecting...
            </div>
          )}
          {copyError && (
            <div className="rounded-md bg-red-50 p-3 text-sm text-red-800">
              {copyError}
            </div>
          )}
          <Button
            onClick={handleCopyTrip}
            disabled={isCopying || copySuccess}
            className="gap-2"
          >
            {isCopying ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Copying...
              </>
            ) : copySuccess ? (
              "Copying..."
            ) : (
              <>
                <Copy className="h-4 w-4" />
                Copy This Trip to My Account
              </>
            )}
          </Button>
        </div>
      )}

      {!user && (
        <Card className="bg-blue-50 border-blue-200">
          <CardContent className="p-4">
            <p className="text-sm text-blue-900">
              👤 <a href="/login" className="font-semibold underline">
                Sign in
              </a>{" "}
              to copy this trip into your account
            </p>
          </CardContent>
        </Card>
      )}

      {/* Itinerary */}
      <div className="space-y-4">
        <h2 className="text-2xl font-bold">Itinerary</h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {trip.itinerary_days.map((day) => (
            <Card key={day.id}>
              <CardHeader>
                <CardTitle className="text-lg">
                  Day {day.day_number}: {day.title}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {day.location_name && (
                  <p className="text-sm font-semibold">📍 {day.location_name}</p>
                )}

                <div className="space-y-2">
                  <h4 className="font-semibold text-sm">Activities</h4>
                  {day.activities.slice(0, 4).map((activity: any, idx: number) => (
                    <div key={idx} className="text-xs text-gray-700">
                      <div className="font-medium">{activity.time} - {activity.title}</div>
                      <div className="text-gray-600">{activity.description}</div>
                    </div>
                  ))}
                  {day.activities.length > 4 && (
                    <div className="text-xs text-gray-500">
                      +{day.activities.length - 4} more activities
                    </div>
                  )}
                </div>

                <div className="text-sm font-medium">
                  Activity fees: {formatCurrency(day.estimated_cost, currencyCode)}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
