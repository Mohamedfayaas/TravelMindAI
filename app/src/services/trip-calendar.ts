import type { Activity, DayItinerary, Trip } from "@/types";

export interface CalendarPackingItem {
  item_name: string;
  is_checked: boolean;
}

export interface TripCalendarOptions {
  weatherAlerts?: string[];
  packingItems?: CalendarPackingItem[];
}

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

export function parseActivityTimeMinutes(value: string): number | null {
  const match = value.match(/(?:^|\b)(\d{1,2}):(\d{2})(?:\s*(AM|PM))?/i);
  if (!match) return null;
  let hour = Number(match[1]);
  const minute = Number(match[2]);
  const meridiem = match[3]?.toUpperCase();
  if (minute > 59) return null;
  if (meridiem) {
    if (hour < 1 || hour > 12) return null;
    hour = (hour % 12) + (meridiem === "PM" ? 12 : 0);
  } else if (hour > 23) {
    return null;
  }
  return hour * 60 + minute;
}

export function durationInMinutes(value: string) {
  const hours = value.match(/(\d+(?:\.\d+)?)\s*(?:h|hours?)/i);
  const minutes = value.match(/(\d+(?:\.\d+)?)\s*(?:m|min(?:utes?)?)/i);
  const total =
    (hours ? Number(hours[1]) * 60 : 0) +
    (minutes ? Number(minutes[1]) : 0);
  return total > 0 ? Math.round(total) : 60;
}

function parseActivityTime(value: string) {
  const minutes = parseActivityTimeMinutes(value);
  if (minutes === null) return { hour: 9, minute: 0 };
  return { hour: Math.floor(minutes / 60), minute: minutes % 60 };
}

function formatDateTime(date: Date, hour: number, minute: number) {
  return `${formatDate(date)}T${String(hour).padStart(2, "0")}${String(minute).padStart(2, "0")}00`;
}

function activityEvent(
  trip: Trip,
  day: DayItinerary,
  activity: Activity,
  index: number,
  weatherAlerts: string[],
) {
  const date = dateForDay(trip.start_date, day.day_number);
  const dateString = `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, "0")}-${String(date.getUTCDate()).padStart(2, "0")}`;
  const { hour, minute } = parseActivityTime(activity.time);
  const endTime = hour * 60 + minute + durationInMinutes(activity.duration);
  const endDate = new Date(date);
  endDate.setUTCDate(endDate.getUTCDate() + Math.floor(endTime / (24 * 60)));
  const endMinutes = endTime % (24 * 60);
  const description = [
    `Day ${day.day_number}: ${day.title}`,
    activity.description,
    ...weatherAlerts.filter((alert) => alert.includes(dateString)).map((alert) => `Weather alert: ${alert}`),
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

function weatherAlertEvent(alert: string, dateString: string, index: number) {
  const date = new Date(`${dateString}T00:00:00Z`);
  const nextDate = new Date(date);
  nextDate.setUTCDate(nextDate.getUTCDate() + 1);
  const title = "Weather heads-up";
  const description = `${alert}\nConsider an indoor alternative and check the local forecast again.`;
  return [
    "BEGIN:VEVENT",
    `UID:weather-${encodeURIComponent(dateString)}-${index}@travelmind.local`,
    `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "")}`,
    `DTSTART;VALUE=DATE:${formatDate(date)}`,
    `DTEND;VALUE=DATE:${formatDate(nextDate)}`,
    `SUMMARY:${escapeCalendarText(title)}`,
    `DESCRIPTION:${escapeCalendarText(description)}`,
    "BEGIN:VALARM",
    "ACTION:DISPLAY",
    `DESCRIPTION:${escapeCalendarText(title)}`,
    "TRIGGER:-PT12H",
    "END:VALARM",
    "END:VEVENT",
  ];
}

function packingPreparationEvent(trip: Trip, items: CalendarPackingItem[]) {
  const [year, month, day] = trip.start_date.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  date.setUTCDate(date.getUTCDate() - 1);
  const uncheckedItems = items.filter((item) => !item.is_checked);
  const description = uncheckedItems.length > 0
    ? `Still to pack:\n${uncheckedItems.map((item) => `- ${item.item_name}`).join("\n")}`
    : items.length > 0
      ? "All items in your TravelMind packing checklist are marked as packed."
      : "Review your TravelMind packing checklist before departure.";

  return [
    "BEGIN:VEVENT",
    `UID:packing-${encodeURIComponent(String(trip.id))}@travelmind.local`,
    `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "")}`,
    `DTSTART:${formatDateTime(date, 18, 0)}`,
    `DTEND:${formatDateTime(date, 18, 30)}`,
    `SUMMARY:${escapeCalendarText(`Pack for ${trip.destination}`)}`,
    `DESCRIPTION:${escapeCalendarText(description)}`,
    `LOCATION:${escapeCalendarText(trip.destination)}`,
    "END:VEVENT",
  ];
}

export function buildTripCalendar(trip: Trip, options: TripCalendarOptions = {}) {
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//TravelMindAI//Trip Itinerary//EN",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
  ];
  (trip.itinerary_days || []).forEach((day) => {
    day.activities.forEach((activity, index) => {
      lines.push(...activityEvent(trip, day, activity, index, options.weatherAlerts ?? []));
    });
  });
  for (const [index, alert] of (options.weatherAlerts ?? []).entries()) {
    const dateMatch = alert.match(/\b(\d{4}-\d{2}-\d{2})\b/);
    if (dateMatch) lines.push(...weatherAlertEvent(alert, dateMatch[1], index));
  }
  if (options.packingItems) {
    lines.push(...packingPreparationEvent(trip, options.packingItems));
  }
  lines.push("END:VCALENDAR");
  return `${lines.map(foldCalendarLine).join("\r\n")}\r\n`;
}

export function buildGoogleCalendarUrl(trip: Trip) {
  const [year, month, day] = trip.end_date.split("-").map(Number);
  const exclusiveEndDate = new Date(Date.UTC(year, month - 1, day + 1));
  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: `${trip.destination} trip`,
    dates: `${trip.start_date.replace(/-/g, "")}/${formatDate(exclusiveEndDate)}`,
    details: "Trip overview created with TravelMind. Download the itinerary calendar for individual activities.",
    location: trip.destination,
  });
  return `https://calendar.google.com/calendar/render?${params.toString()}`;
}

export function downloadTripCalendar(trip: Trip, options: TripCalendarOptions = {}) {
  const calendar = buildTripCalendar(trip, options);
  const blob = new Blob([calendar], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `travelmind-${trip.destination.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.ics`;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
