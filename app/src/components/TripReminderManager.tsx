import { useEffect } from "react";
import { useAuth } from "@/context/AuthContext";
import { getDueTripReminders, removeTripReminder } from "@/services/trip-reminders";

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
    };

    checkReminders();
    const timer = window.setInterval(checkReminders, 60_000);
    return () => window.clearInterval(timer);
  }, [user?.id]);

  return null;
}
