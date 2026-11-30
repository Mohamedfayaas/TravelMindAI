import { useState, useCallback } from "react";
import { api } from "@/services/api";

interface BookingLinks {
  destination: string;
  start_date: string;
  end_date: string;
  travelers: number;
  flights: string;
  trains: string;
  buses: string;
  hotels: string;
  sightseeing: string;
}

interface LocalActivity {
  id: string;
  name: string;
  category: string;
  distance_meters: number;
  opening_hours?: string | null;
  fee?: string | null;
  charge?: string | null;
  checked_at?: string | null;
  website?: string | null;
  map_url: string;
  source: string;
  klook_url: string;
}

interface RouteEstimate {
  day_number: number;
  distance_meters: number;
  duration_seconds: number;
  google_maps_url: string;
}

interface RouteEstimates {
  source: string;
  includes_live_traffic: boolean;
  days: RouteEstimate[];
}

export function useTripTools() {
  const [bookingLinks, setBookingLinks] = useState<BookingLinks | null>(null);
  const [localActivities, setLocalActivities] = useState<LocalActivity[]>([]);
  const [localActivitiesError, setLocalActivitiesError] = useState<string | null>(null);
  const [routeEstimates, setRouteEstimates] = useState<RouteEstimates | null>(null);
  const [routeEstimatesError, setRouteEstimatesError] = useState<string | null>(null);
  const [emergency, setEmergency] = useState<any | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingActivities, setIsLoadingActivities] = useState(false);
  const [isLoadingRoutes, setIsLoadingRoutes] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadBookingLinks = useCallback(async (tripId: number, origin = "") => {
    setIsLoading(true);
    setError(null);
    try {
      const { data } = await api.get<BookingLinks>(`/trips/${tripId}/booking-links`, {
        params: { origin },
      });
      setBookingLinks(data);
      return data;
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const loadLocalActivities = useCallback(async (tripId: number) => {
    setIsLoadingActivities(true);
    setLocalActivitiesError(null);
    try {
      const { data } = await api.get<{ activities: LocalActivity[] }>(`/trips/${tripId}/local-activities`);
      setLocalActivities(data.activities);
      return data.activities;
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      setLocalActivitiesError(message);
      return [];
    } finally {
      setIsLoadingActivities(false);
    }
  }, []);

  const loadRouteEstimates = useCallback(async (tripId: number) => {
    setIsLoadingRoutes(true);
    setRouteEstimatesError(null);
    try {
      const { data } = await api.get<RouteEstimates>(`/trips/${tripId}/route-estimates`);
      setRouteEstimates(data);
      return data;
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      setRouteEstimatesError(message);
      return null;
    } finally {
      setIsLoadingRoutes(false);
    }
  }, []);

  const loadEmergency = useCallback(async (tripId: number) => {
    setIsLoading(true);
    setError(null);
    try {
      const { data } = await api.get(`/trips/${tripId}/emergency-info`);
      setEmergency(data);
      return data;
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return {
    bookingLinks,
    localActivities,
    localActivitiesError,
    routeEstimates,
    routeEstimatesError,
    emergency,
    isLoading,
    isLoadingActivities,
    isLoadingRoutes,
    error,
    loadBookingLinks,
    loadLocalActivities,
    loadRouteEstimates,
    loadEmergency,
  };
}
