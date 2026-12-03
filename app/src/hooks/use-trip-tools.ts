import { useState, useCallback } from "react";
import axios from "axios";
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

type BookingProvider = "flights" | "trains" | "buses" | "hotels" | "sightseeing";
type BookingStatusValue = "pending" | "confirmed" | "cancelled";

interface BookingStatus {
  id: number;
  provider: BookingProvider;
  status: BookingStatusValue;
  note?: string | null;
  updated_at: string;
}

export interface LocalActivity {
  id: string;
  name: string;
  category: string;
  address?: string | null;
  lat?: number | null;
  lon?: number | null;
  distance_meters: number;
  opening_hours?: string | null;
  cuisine?: string | null;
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
  recommended_duration_seconds: number;
  stops: Array<{ name: string; lat: number; lon: number }>;
  google_maps_url: string;
}

interface RouteEstimates {
  source: string;
  includes_live_traffic: boolean;
  days: RouteEstimate[];
}

export function useTripTools() {
  const [bookingLinks, setBookingLinks] = useState<BookingLinks | null>(null);
  const [bookingStatuses, setBookingStatuses] = useState<BookingStatus[]>([]);
  const [bookingStatusError, setBookingStatusError] = useState<string | null>(null);
  const [savingBookingProvider, setSavingBookingProvider] = useState<BookingProvider | null>(null);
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

  const loadBookingStatuses = useCallback(async (tripId: number) => {
    setBookingStatusError(null);
    try {
      const { data } = await api.get<BookingStatus[]>(`/trips/${tripId}/booking-status`);
      setBookingStatuses(data);
      return data;
    } catch (err) {
      setBookingStatusError(err instanceof Error ? err.message : String(err));
      return [];
    }
  }, []);

  const saveBookingStatus = useCallback(async (
    tripId: number,
    provider: BookingProvider,
    status: BookingStatusValue,
  ) => {
    setSavingBookingProvider(provider);
    setBookingStatusError(null);
    try {
      const { data } = await api.put<BookingStatus>(
        `/trips/${tripId}/booking-status/${provider}`,
        { status },
      );
      setBookingStatuses((current) => [
        ...current.filter((item) => item.provider !== provider),
        data,
      ]);
      return data;
    } catch (err) {
      setBookingStatusError(err instanceof Error ? err.message : String(err));
      return null;
    } finally {
      setSavingBookingProvider(null);
    }
  }, []);

  const loadLocalActivities = useCallback(async (tripId: number) => {
    setIsLoadingActivities(true);
    setLocalActivitiesError(null);
    try {
      const { data } = await api.get<{ activities: LocalActivity[] }>(
        `/trips/${tripId}/local-activities`,
        { timeout: 45_000 },
      );
      setLocalActivities(data.activities);
      return data.activities;
    } catch (err) {
      const message = axios.isAxiosError(err)
        ? err.code === "ECONNABORTED" || err.code === "ETIMEDOUT"
          ? "Nearby place search took too long. Showing saved itinerary places; please try again."
          : err.response?.status === 502
          ? "The OpenStreetMap place search is temporarily unavailable. Please try again shortly."
          : typeof err.response?.data?.detail === "string"
            ? err.response.data.detail
            : err.message
        : err instanceof Error
          ? err.message
          : String(err);
      setLocalActivitiesError(message);
      return [];
    } finally {
      setIsLoadingActivities(false);
    }
  }, []);

  const refreshLocalActivities = useCallback((tripId: number) => {
    if (Number.isFinite(tripId)) void loadLocalActivities(tripId);
  }, [loadLocalActivities]);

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
    bookingStatuses,
    bookingStatusError,
    savingBookingProvider,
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
    loadBookingStatuses,
    saveBookingStatus,
    loadLocalActivities,
    refreshLocalActivities,
    loadRouteEstimates,
    loadEmergency,
  };
}
