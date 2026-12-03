import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "@/services/api";
import { formatDateTime } from "@/services/date-format";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

type TransportMode = "flight" | "train";

interface TransportTracker {
  id: number;
  trip_id: number;
  mode: TransportMode;
  identifier: string;
  travel_date: string;
  alert_enabled: boolean;
  status: string | null;
  delay_minutes: number | null;
  current_location: string | null;
  origin: string | null;
  destination: string | null;
  scheduled_departure: string | null;
  estimated_departure: string | null;
  scheduled_arrival: string | null;
  estimated_arrival: string | null;
  provider_name: string | null;
  provider_configured: boolean;
  last_checked_at: string | null;
  alert_triggered: boolean;
}

interface Props {
  tripId: number | string;
  defaultTravelDate?: string;
}

function decodeVapidPublicKey(value: string): ArrayBuffer {
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized + "=".repeat((4 - normalized.length % 4) % 4);
  const decoded = window.atob(padded);
  const bytes = new Uint8Array(decoded.length);
  for (let index = 0; index < decoded.length; index += 1) {
    bytes[index] = decoded.charCodeAt(index);
  }
  return bytes.buffer;
}

function getErrorMessage(error: unknown): string {
  if (
    typeof error === "object" &&
    error !== null &&
    "response" in error &&
    typeof error.response === "object" &&
    error.response !== null &&
    "data" in error.response &&
    typeof error.response.data === "object" &&
    error.response.data !== null &&
    "detail" in error.response.data &&
    typeof error.response.data.detail === "string"
  ) {
    return error.response.data.detail;
  }
  return error instanceof Error ? error.message : "The request could not be completed.";
}

function localDateString(): string {
  const date = new Date();
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 10);
}

export function TransportStatusTrackerPanel({ tripId, defaultTravelDate }: Props) {
  const [trackers, setTrackers] = useState<TransportTracker[]>([]);
  const [mode, setMode] = useState<TransportMode>("flight");
  const [identifier, setIdentifier] = useState("");
  const [travelDate, setTravelDate] = useState(defaultTravelDate || localDateString());
  const [alertsEnabled, setAlertsEnabled] = useState(true);
  const [isLoading, setIsLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [refreshingTrackerId, setRefreshingTrackerId] = useState<number | null>(null);
  const [backgroundAlertsEnabled, setBackgroundAlertsEnabled] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const notifyIfNeeded = useCallback((tracker: TransportTracker) => {
    if (!tracker.alert_triggered) return;
    const delay = tracker.delay_minutes;
    const message = delay && delay >= 15
      ? `${tracker.mode === "flight" ? "Flight" : "Train"} ${tracker.identifier} is delayed by ${delay} minutes.`
      : `${tracker.mode === "flight" ? "Flight" : "Train"} ${tracker.identifier} has been cancelled.`;
    setNotice(message);

    if ("Notification" in window && Notification.permission === "granted") {
      try {
        new Notification("TravelMind travel alert", { body: message });
      } catch (notificationError) {
        console.error("Could not display the transport alert notification.", notificationError);
      }
    }
  }, []);

  const loadTrackers = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { data } = await api.get<TransportTracker[]>(`/trips/${tripId}/transport-status`);
      setTrackers(data);
    } catch (loadError) {
      setError(getErrorMessage(loadError));
    } finally {
      setIsLoading(false);
    }
  }, [tripId]);

  const refreshTracker = useCallback(async (trackerId: number) => {
    setRefreshingTrackerId(trackerId);
    setError(null);
    try {
      const { data } = await api.post<TransportTracker>(
        `/trips/${tripId}/transport-status/${trackerId}/refresh`,
      );
      setTrackers((current) => current.map((item) => item.id === data.id ? data : item));
      notifyIfNeeded(data);
    } catch (refreshError) {
      setError(getErrorMessage(refreshError));
    } finally {
      setRefreshingTrackerId(null);
    }
  }, [tripId, notifyIfNeeded]);

  useEffect(() => {
    void loadTrackers();
  }, [loadTrackers]);

  useEffect(() => {
    const now = Date.now();
    trackers
      .filter((tracker) => {
        if (!tracker.provider_configured) return false;
        if (!tracker.last_checked_at) return true;
        return now - new Date(tracker.last_checked_at).getTime() >= 15 * 60 * 1000;
      })
      .forEach((tracker) => void refreshTracker(tracker.id));
  }, [trackers, refreshTracker]);

  useEffect(() => {
    if (!trackers.some((tracker) => tracker.provider_configured)) return;
    const timer = window.setInterval(() => {
      trackers
        .filter((tracker) => tracker.provider_configured)
        .forEach((tracker) => void refreshTracker(tracker.id));
    }, 15 * 60 * 1000);
    return () => window.clearInterval(timer);
  }, [trackers, refreshTracker]);

  const handleAddTracker = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const { data } = await api.post<TransportTracker>(`/trips/${tripId}/transport-status`, {
        mode,
        identifier,
        travel_date: travelDate,
        alert_enabled: alertsEnabled,
      });
      setTrackers((current) => [
        ...current.filter((item) => item.id !== data.id),
        data,
      ]);
      setIdentifier("");
      if (data.provider_configured) {
        await refreshTracker(data.id);
      } else {
        setError(
          mode === "flight"
            ? "Flight status is unavailable until an Aviationstack API key is configured on the backend."
            : "Train status is unavailable until an Indian Rail API key is configured on the backend.",
        );
      }
    } catch (saveError) {
      setError(getErrorMessage(saveError));
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteTracker = async (trackerId: number) => {
    setError(null);
    try {
      await api.delete(`/trips/${tripId}/transport-status/${trackerId}`);
      setTrackers((current) => current.filter((item) => item.id !== trackerId));
    } catch (deleteError) {
      setError(getErrorMessage(deleteError));
    }
  };

  const handleEnableNotifications = async () => {
    if (!("Notification" in window) || !("serviceWorker" in navigator) || !("PushManager" in window)) {
      setError("This browser does not support background push alerts.");
      return;
    }
    try {
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        setError("Allow browser notifications to receive background travel alerts.");
        return;
      }

      const { data } = await api.get<{ public_key: string }>(
        "/notifications/push/vapid-public-key",
      );
      const registration = await navigator.serviceWorker.getRegistration();
      if (!registration) {
        setError("Background alerts need the installed app service worker; use the production or preview app.");
        return;
      }
      const existingSubscription = await registration.pushManager.getSubscription();
      const subscription =
        existingSubscription ??
        (await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: decodeVapidPublicKey(data.public_key),
        }));
      await api.post(
        "/notifications/push/subscriptions",
        subscription.toJSON(),
      );
      setBackgroundAlertsEnabled(true);
      setNotice("Background travel alerts are enabled on this device.");
    } catch (permissionError) {
      console.error("Could not enable background travel alerts.", permissionError);
      setError(
        "Background alerts could not be enabled. Check the server's push and transport provider settings.",
      );
    }
  };

  const handleDisableNotifications = async () => {
    setError(null);
    try {
      const registration = await navigator.serviceWorker.getRegistration();
      if (!registration) {
        setBackgroundAlertsEnabled(false);
        return;
      }
      const subscription = await registration.pushManager.getSubscription();
      if (subscription) {
        await api.delete("/notifications/push/subscriptions", {
          data: { endpoint: subscription.endpoint },
        });
        await subscription.unsubscribe();
      }
      setBackgroundAlertsEnabled(false);
      setNotice("Background travel alerts are disabled on this device.");
    } catch (disableError) {
      console.error("Could not disable background travel alerts.", disableError);
      setError("Background alerts could not be disabled. Please try again.");
    }
  };

  return (
    <section aria-labelledby="transport-status-heading">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h4 id="transport-status-heading" className="font-medium">Flight and train status</h4>
        <div className="flex flex-wrap gap-2">
          <Button type="button" size="sm" variant="outline" onClick={() => void handleEnableNotifications()}>
            Enable background alerts
          </Button>
          {backgroundAlertsEnabled && (
            <Button type="button" size="sm" variant="outline" onClick={() => void handleDisableNotifications()}>
              Disable alerts
            </Button>
          )}
        </div>
      </div>
      <p className="mb-3 text-xs text-gray-500">
        Track a flight or Indian train by its public number. The backend checks every 15 minutes and can send alerts while this itinerary is closed. No PNR or passenger details are needed.
      </p>

      <form onSubmit={handleAddTracker} className="mb-4 flex flex-wrap items-end gap-2 rounded-lg border border-slate-200 p-3">
        <label className="min-w-32 text-sm font-medium">
          Transport
          <select
            aria-label="Transport type"
            className="mt-1 h-10 w-full rounded-md border border-slate-300 bg-white px-3"
            value={mode}
            onChange={(event) => {
              const nextMode = event.target.value;
              if (nextMode === "flight" || nextMode === "train") setMode(nextMode);
            }}
          >
            <option value="flight">Flight</option>
            <option value="train">Indian train</option>
          </select>
        </label>
        <label className="min-w-36 flex-1 text-sm font-medium">
          {mode === "flight" ? "Flight code" : "Train number"}
          <Input
            value={identifier}
            onChange={(event) => setIdentifier(event.target.value)}
            placeholder={mode === "flight" ? "e.g. AI123" : "e.g. 12631"}
            required
            maxLength={20}
          />
        </label>
        <label className="min-w-36 text-sm font-medium">
          Travel date
          <Input
            type="date"
            value={travelDate}
            onChange={(event) => setTravelDate(event.target.value)}
            required
          />
        </label>
        <label className="flex h-10 items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={alertsEnabled}
            onChange={(event) => setAlertsEnabled(event.target.checked)}
          />
          Delay alerts
        </label>
        <Button type="submit" disabled={saving || !identifier.trim() || !travelDate}>
          {saving ? "Adding..." : "Track"}
        </Button>
      </form>

      {notice && <p role="status" className="mb-2 text-sm text-amber-800">{notice}</p>}
      {error && <p role="alert" className="mb-2 text-sm text-red-600">{error}</p>}

      {isLoading ? (
        <p className="text-sm text-gray-500">Loading tracked journeys...</p>
      ) : trackers.length === 0 ? (
        <p className="text-sm text-gray-500">No flight or train journeys are being tracked yet.</p>
      ) : (
        <ul className="space-y-2">
          {trackers.map((tracker) => (
            <li key={tracker.id} className="rounded-lg border border-slate-200 p-3 text-sm">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="font-semibold">
                    {tracker.mode === "flight" ? "Flight" : "Train"} {tracker.identifier} · {tracker.travel_date}
                  </p>
                  <p className="text-gray-600">
                    {tracker.status || (tracker.provider_configured ? "Not checked yet" : "Provider not configured")}
                    {tracker.delay_minutes !== null && tracker.delay_minutes > 0
                      ? ` · ${tracker.delay_minutes} min delay`
                      : ""}
                  </p>
                  {(tracker.origin || tracker.destination) && (
                    <p className="text-xs text-gray-500">
                      {tracker.origin || "Origin unavailable"} → {tracker.destination || "Destination unavailable"}
                    </p>
                  )}
                  {tracker.current_location && (
                    <p className="text-xs text-gray-500">Current location: {tracker.current_location}</p>
                  )}
                  {tracker.last_checked_at && (
                    <p className="text-xs text-gray-500">
                      Updated {formatDateTime(tracker.last_checked_at)}{tracker.provider_name ? ` · ${tracker.provider_name}` : ""}
                    </p>
                  )}
                  {!tracker.provider_configured && (
                    <p className="text-xs text-amber-700">Configure the provider API key on the backend to load live status.</p>
                  )}
                </div>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={!tracker.provider_configured || refreshingTrackerId === tracker.id}
                    onClick={() => void refreshTracker(tracker.id)}
                  >
                    {refreshingTrackerId === tracker.id ? "Checking..." : "Refresh"}
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => void handleDeleteTracker(tracker.id)}
                  >
                    Remove
                  </Button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
