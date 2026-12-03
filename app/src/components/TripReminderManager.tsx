import { useEffect } from "react";
import { useAuth } from "@/context/AuthContext";
import {
  getDueTripReminders,
  getDueWeatherReminders,
  removeTripReminder,
  removeWeatherReminder,
} from "@/services/trip-reminders";

export function TripReminderManager() {
  const { user } = useAuth();

  useEffect(() => {
    if (!user?.id || !("Notification" in window)) return;

    const checkReminders = () => {
      if (Notification.permission !== "granted") return;
      getDueTripReminders(user.id).forEach((reminder) => {
        try {
          const notification = new Notification(
            `${reminder.destination} starts tomorrow`,
            { body: "Open TravelMind to review your itinerary." }
          );
          notification.onclick = () => {
            window.location.assign(`/trip/${reminder.tripId}`);
          };
        } catch (error) {
          console.error("Could not display the trip reminder notification.", error);
        } finally {
          removeTripReminder(user.id, reminder.tripId);
        }
      });
      getDueWeatherReminders(user.id).forEach((reminder) => {
        try {
          const notification = new Notification(
            `${reminder.destination} weather heads-up`,
            { body: reminder.alerts.join(" ") }
          );
          notification.onclick = () => {
            window.location.assign(`/trip/${reminder.tripId}`);
          };
        } catch (error) {
          console.error("Could not display the weather alert notification.", error);
        } finally {
          removeWeatherReminder(user.id, reminder.tripId, reminder.date);
        }
      });
    };

    checkReminders();
    const timer = window.setInterval(checkReminders, 60_000);
    return () => window.clearInterval(timer);
  }, [user?.id]);

  return null;
}
