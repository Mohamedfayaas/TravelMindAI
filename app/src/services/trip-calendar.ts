import type { Activity, DayItinerary, Trip } from "@/types";

function escapeCalendarText(value: string) {
  return value
    .replace(/\\/g, "\\\\")
    .replace(/\r?\n/g, "\\n")
    .replace(/,/g, "\\,")
    .replace(/;/g, "\\;");
}

function foldCalendarLine(line: string) {
  const encoder = new TextEncoder();
  const folded: string[] = [];
  let segment = "";
  let segmentBytes = 0;

  for (const character of line) {
    const characterBytes = encoder.encode(character).length;
    if (segmentBytes + characterBytes > 73 && segment) {
      folded.push(segment);
      segment = ` ${character}`;
      segmentBytes = 1 + characterBytes;
    } else {
      segment += character;
      segmentBytes += characterBytes;
    }
  }
  if (segment) folded.push(segment);
  return folded.join("\r\n");
}

function formatDate(date: Date) {
  return [
    date.getUTCFullYear(),
    String(date.getUTCMonth() + 1).padStart(2, "0"),
    String(date.getUTCDate()).padStart(2, "0"),
  ].join("");
}

function dateForDay(startDate: string, dayNumber: number) {
  const [year, month, day] = startDate.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  date.setUTCDate(date.getUTCDate() + dayNumber - 1);
  return date;
}

function parseActivityTime(value: string) {
  const match = value.match(/(?:^|\b)(\d{1,2}):(\d{2})/);
  if (!match) return { hour: 9, minute: 0 };
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (hour > 23 || minute > 59) return { hour: 9, minute: 0 };
  return { hour, minute };
}

function durationInMinutes(value: string) {
  const hours = value.match(/(\d+(?:\.\d+)?)\s*(?:h|hours?)/i);
  const minutes = value.match(/(\d+(?:\.\d+)?)\s*(?:m|min(?:utes?)?)/i);
  const total =
    (hours ? Number(hours[1]) * 60 : 0) +
    (minutes ? Number(minutes[1]) : 0);
  return total > 0 ? Math.round(total) : 60;
}

function formatDateTime(date: Date, hour: number, minute: number) {
  return `${formatDate(date)}T${String(hour).padStart(2, "0")}${String(minute).padStart(2, "0")}00`;
}

function activityEvent(trip: Trip, day: DayItinerary, activity: Activity, index: number) {
  const date = dateForDay(trip.start_date, day.day_number);
  const { hour, minute } = parseActivityTime(activity.time);
  const endTime = hour * 60 + minute + durationInMinutes(activity.duration);
  const endDate = new Date(date);
  endDate.setUTCDate(endDate.getUTCDate() + Math.floor(endTime / (24 * 60)));
  const endMinutes = endTime % (24 * 60);
  const description = [
    `Day ${day.day_number}: ${day.title}`,
    activity.description,
    "Time is based on the itinerary; confirm the destination time zone.",
  ]
    .filter(Boolean)
    .join("\n");
  const uid = encodeURIComponent(`${trip.id}-${day.day_number}-${activity.id || index}`);

  return [
    "BEGIN:VEVENT",
    `UID:${uid}@travelmind.local`,
    `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "")}`,
    `DTSTART:${formatDateTime(date, hour, minute)}`,
    `DTEND:${formatDateTime(endDate, Math.floor(endMinutes / 60), endMinutes % 60)}`,
    `SUMMARY:${escapeCalendarText(`${trip.destination}: ${activity.title}`)}`,
    `DESCRIPTION:${escapeCalendarText(description)}`,
    `LOCATION:${escapeCalendarText(activity.location?.name || trip.destination)}`,
    "END:VEVENT",
  ];
}

export function buildTripCalendar(trip: Trip) {
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//TravelMindAI//Trip Itinerary//EN",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
  ];
  (trip.itinerary_days || []).forEach((day) => {
    day.activities.forEach((activity, index) => {
      lines.push(...activityEvent(trip, day, activity, index));
    });
  });
  lines.push("END:VCALENDAR");
  return `${lines.map(foldCalendarLine).join("\r\n")}\r\n`;
}

export function downloadTripCalendar(trip: Trip) {
  const calendar = buildTripCalendar(trip);
  const blob = new Blob([calendar], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `travelmind-${trip.destination.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.ics`;
  link.click();
  URL.revokeObjectURL(url);
}
