import { useEffect, useMemo, useState } from "react";
import { Bell, BellOff, CalendarPlus, CloudRain, ExternalLink, Sparkles } from "lucide-react";
import toast from "react-hot-toast";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";
import { analyzeTripSchedule } from "@/services/calendar-planner";
import {
  buildGoogleCalendarUrl,
  downloadTripCalendar,
  type CalendarPackingItem,
} from "@/services/trip-calendar";
import { formatDateTime } from "@/services/date-format";
import {
  scheduleWeatherReminders,
  getTripReminder,
  removeTripReminder,
  scheduleTripReminder,
} from "@/services/trip-reminders";
import type { Trip } from "@/types";

interface Props {
  trip: Trip;
  weatherAlerts?: string[] | null;
  onReminderChange?: (isScheduled: boolean) => void;
}

export function TripCalendarActions({ trip, weatherAlerts, onReminderChange }: Props) {
  const { user } = useAuth();
  const [reminderAt, setReminderAt] = useState<number | null>(null);
  const [packingItems, setPackingItems] = useState<CalendarPackingItem[] | null>(null);
  const [packingError, setPackingError] = useState<string | null>(null);
  const [isLoadingPacking, setIsLoadingPacking] = useState(true);
  const scheduleWarnings = useMemo(() => analyzeTripSchedule(trip), [trip]);

  useEffect(() => {
    if (!user?.id) {
      setReminderAt(null);
      onReminderChange?.(false);
      return;
    }
    const savedReminder = getTripReminder(user.id, String(trip.id));
    setReminderAt(savedReminder);
    onReminderChange?.(savedReminder !== null);
  }, [user?.id, trip.id, onReminderChange]);

  useEffect(() => {
    let active = true;
    setIsLoadingPacking(true);
    setPackingError(null);
    void api.get<{ items: CalendarPackingItem[] }>(`/trips/${trip.id}/packing-items`)
      .then(({ data }) => {
        if (active) setPackingItems(data.items);
      })
      .catch((error: unknown) => {
        if (!active) return;
        setPackingItems(null);
        setPackingError(error instanceof Error ? error.message : "Could not load the packing checklist.");
      })
      .finally(() => {
        if (active) setIsLoadingPacking(false);
      });
    return () => {
      active = false;
    };
  }, [trip.id]);

  const handleReminder = async () => {
    if (!user?.id) return;
    if (!("Notification" in window)) {
      toast.error("This browser does not support notifications.");
      return;
    }

    try {
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        toast.error("Notification permission was not granted.");
        return;
      }
      const scheduledAt = scheduleTripReminder(user.id, trip);
      setReminderAt(scheduledAt.getTime());
      onReminderChange?.(true);
      toast.success(
        `Reminder set for ${formatDateTime(scheduledAt)}. TravelMind must be open in this browser to deliver it.`
      );
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      toast.error(message);
    }
  };

  const handleCancelReminder = () => {
    if (!user?.id) return;
    removeTripReminder(user.id, String(trip.id));
    setReminderAt(null);
    onReminderChange?.(false);
    toast.success("Trip reminder cancelled.");
  };

  const handleWeatherReminders = async () => {
    if (!user?.id) {
      toast.error("Sign in to save weather reminders on this browser.");
      return;
    }
    if (!weatherAlerts?.some((alert) => /\b\d{4}-\d{2}-\d{2}\b/.test(alert))) {
      toast("No date-specific forecast warning is available to schedule right now.");
      return;
    }
    if (!("Notification" in window)) {
      toast.error("This browser does not support notifications.");
      return;
    }

    try {
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        toast.error("Notification permission was not granted.");
        return;
      }
      const count = scheduleWeatherReminders(user.id, trip, weatherAlerts);
      if (count === 0) {
        toast("No upcoming dated weather warnings need a reminder.");
        return;
      }
      toast.success(
        `${count} weather reminder${count === 1 ? "" : "s"} scheduled for 8:00 AM on affected trip days. TravelMind must remain open in this browser.`
      );
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Could not schedule weather reminders.");
    }
  };

  const handleDownloadCalendar = () => {
    downloadTripCalendar(trip, {
      weatherAlerts: weatherAlerts ?? [],
      packingItems: packingItems ?? undefined,
    });
    if (packingError) {
      toast.error(`Calendar downloaded without the packing checklist: ${packingError}`);
    } else {
      toast.success("Calendar downloaded with itinerary, weather, and packing details.");
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" onClick={handleDownloadCalendar} disabled={isLoadingPacking}>
          <CalendarPlus className="mr-2 h-4 w-4" />
          {isLoadingPacking ? "Loading checklist…" : "Download itinerary (.ics)"}
        </Button>
        <Button asChild variant="outline">
          <a href={buildGoogleCalendarUrl(trip)} target="_blank" rel="noreferrer">
            <ExternalLink className="mr-2 h-4 w-4" />
            Add trip to Google Calendar
          </a>
        </Button>
        {reminderAt ? (
          <Button variant="outline" onClick={handleCancelReminder}>
            <BellOff className="mr-2 h-4 w-4" />
            Cancel trip reminder
          </Button>
        ) : (
          <Button variant="outline" onClick={() => void handleReminder()}>
            <Bell className="mr-2 h-4 w-4" />
            Remind me 1 day before
          </Button>
        )}
        <Button
          variant="outline"
          onClick={() => void handleWeatherReminders()}
          disabled={!weatherAlerts?.some((alert) => /\b\d{4}-\d{2}-\d{2}\b/.test(alert))}
        >
          <CloudRain className="mr-2 h-4 w-4" />
          Enable weather reminders
        </Button>
      </div>
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Sparkles className="h-4 w-4 text-teal-600" />
          Smart calendar check
        </h3>
        {scheduleWarnings.length === 0 ? (
          <p className="mt-1 text-sm text-slate-600">No overlapping timed activities or short inter-location gaps were found.</p>
        ) : (
          <ul className="mt-2 space-y-1 text-sm text-amber-900">
            {scheduleWarnings.map((warning, index) => (
              <li key={`${warning.dayNumber}-${warning.kind}-${index}`}>
                Day {warning.dayNumber}: {warning.message}
              </li>
            ))}
          </ul>
        )}
        <p className="mt-2 text-xs text-slate-500">
          Travel buffers are rough straight-line estimates, not live road directions. The .ics file includes a packing reminder, dated weather heads-ups, and individual itinerary events when those details are available.
        </p>
        {isLoadingPacking && <p className="mt-1 text-xs text-slate-500">Loading packing checklist for calendar export…</p>}
      </div>
    </div>
  );
}
