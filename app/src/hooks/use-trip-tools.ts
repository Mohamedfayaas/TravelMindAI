import { useState, useCallback } from "react";
import { useAuth } from "@/context/AuthContext";

export function useTripTools() {
  const { token } = useAuth();
  const [bookingLinks, setBookingLinks] = useState<null | any>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [emergency, setEmergency] = useState<any | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadBookingLinks = useCallback(async (tripId: number) => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/trips/${tripId}/booking-links`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error("Failed to load booking links");
      const data = await res.json();
      setBookingLinks(data);
      return data;
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return null;
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  const loadEvents = useCallback(async (tripId: number) => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/trips/${tripId}/local-events`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error("Failed to load events");
      const data = await res.json();
      setEvents(data.events || []);
      return data.events || [];
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return [];
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  const loadEmergency = useCallback(async (tripId: number) => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/trips/${tripId}/emergency-info`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error("Failed to load emergency info");
      const data = await res.json();
      setEmergency(data);
      return data;
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return null;
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  return {
    bookingLinks,
    events,
    emergency,
    isLoading,
    error,
    loadBookingLinks,
    loadEvents,
    loadEmergency,
  };
}
