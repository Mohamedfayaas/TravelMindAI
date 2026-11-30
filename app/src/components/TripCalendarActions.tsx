import { useEffect, useState } from "react";
import { Bell, BellOff, CalendarPlus } from "lucide-react";
import toast from "react-hot-toast";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import { downloadTripCalendar } from "@/services/trip-calendar";
import {
  getTripReminder,
  removeTripReminder,
  scheduleTripReminder,
} from "@/services/trip-reminders";
import type { Trip } from "@/types";

interface Props {
  trip: Trip;
}

export function TripCalendarActions({ trip }: Props) {
  const { user } = useAuth();
  const [reminderAt, setReminderAt] = useState<number | null>(null);

  useEffect(() => {
    if (!user?.id) return;
    setReminderAt(getTripReminder(user.id, String(trip.id)));
  }, [user?.id, trip.id]);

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
      toast.success(
        `Reminder set for ${scheduledAt.toLocaleString()}. TravelMind must be open in this browser to deliver it.`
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
    toast.success("Trip reminder cancelled.");
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Button variant="outline" onClick={() => downloadTripCalendar(trip)}>
        <CalendarPlus className="mr-2 h-4 w-4" />
        Download calendar (.ics)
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
      <p className="w-full text-xs text-slate-500">
        Calendar times use the itinerary’s clock times. Browser reminders are stored on this device and require TravelMind to be open.
      </p>
    </div>
  );
}
