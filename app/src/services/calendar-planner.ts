import type { Activity, Trip } from "@/types";
import { durationInMinutes, parseActivityTimeMinutes } from "@/services/trip-calendar";

export interface CalendarScheduleWarning {
  dayNumber: number;
  kind: "overlap" | "travel-buffer";
  message: string;
}

interface TimedActivity {
  activity: Activity;
  startMinutes: number;
  endMinutes: number;
}

function distanceInKilometers(
  first: NonNullable<Activity["location"]>,
  second: NonNullable<Activity["location"]>,
): number {
  const radians = (degrees: number) => degrees * Math.PI / 180;
  const latitudeDifference = radians(second.lat - first.lat);
  const longitudeDifference = radians(second.lng - first.lng);
  const firstLatitude = radians(first.lat);
  const secondLatitude = radians(second.lat);
  const haversine =
    Math.sin(latitudeDifference / 2) ** 2 +
    Math.cos(firstLatitude) *
    Math.cos(secondLatitude) *
    Math.sin(longitudeDifference / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(haversine), Math.sqrt(1 - haversine));
}

export function analyzeTripSchedule(trip: Trip): CalendarScheduleWarning[] {
  const warnings: CalendarScheduleWarning[] = [];

  for (const day of trip.itinerary_days ?? []) {
    const timedActivities: TimedActivity[] = day.activities
      .map((activity) => {
        const startMinutes = parseActivityTimeMinutes(activity.time);
        if (startMinutes === null) return null;
        return {
          activity,
          startMinutes,
          endMinutes: startMinutes + durationInMinutes(activity.duration),
        };
      })
      .filter((activity): activity is TimedActivity => activity !== null)
      .sort((first, second) => first.startMinutes - second.startMinutes);

    for (let index = 1; index < timedActivities.length; index += 1) {
      const previous = timedActivities[index - 1];
      const current = timedActivities[index];
      const gapMinutes = current.startMinutes - previous.endMinutes;

      if (gapMinutes < 0) {
        warnings.push({
          dayNumber: day.day_number,
          kind: "overlap",
          message: `${previous.activity.title} and ${current.activity.title} overlap by ${Math.abs(gapMinutes)} minutes.`,
        });
        continue;
      }

      if (!previous.activity.location || !current.activity.location) continue;
      const distance = distanceInKilometers(
        previous.activity.location,
        current.activity.location,
      );
      if (distance < 0.5) continue;

      const estimatedBuffer = Math.ceil(15 + (distance / 20) * 60);
      if (gapMinutes < estimatedBuffer) {
        warnings.push({
          dayNumber: day.day_number,
          kind: "travel-buffer",
          message: `${current.activity.title} has ${gapMinutes} minutes after ${previous.activity.title}; allow about ${estimatedBuffer} minutes to move between places (${distance.toFixed(1)} km straight-line estimate).`,
        });
      }
    }
  }

  return warnings;
}
