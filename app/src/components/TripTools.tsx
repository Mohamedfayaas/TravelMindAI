import { useEffect } from "react";
import { useTripTools } from "@/hooks/use-trip-tools";
import { Button } from "@/components/ui/button";

interface Props {
  tripId: number | string;
}

export function TripTools({ tripId }: Props) {
  const { bookingLinks, events, emergency, loadBookingLinks, loadEvents, loadEmergency, isLoading } =
    useTripTools();

  useEffect(() => {
    if (!tripId) return;
    const numericTripId = Number(tripId);
    if (!Number.isFinite(numericTripId)) return;
    loadBookingLinks(numericTripId);
    loadEvents(numericTripId);
    loadEmergency(numericTripId);
  }, [tripId, loadBookingLinks, loadEvents, loadEmergency]);

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold">Travel Tools</h3>

      <div>
        <h4 className="font-medium">Booking</h4>
        {isLoading && !bookingLinks ? (
          <div>Loading...</div>
        ) : bookingLinks ? (
          <div className="flex gap-2">
            <Button asChild>
              <a href={bookingLinks.skyscanner} target="_blank" rel="noreferrer">Skyscanner</a>
            </Button>
            <Button asChild>
              <a href={bookingLinks.booking} target="_blank" rel="noreferrer">Booking.com</a>
            </Button>
          </div>
        ) : (
          <div className="text-sm text-gray-500">No booking links available</div>
        )}
      </div>

      <div>
        <h4 className="font-medium">Local Events</h4>
        {events.length === 0 ? (
          <div className="text-sm text-gray-500">No events found for your dates.</div>
        ) : (
          <ul className="list-disc ml-5">
            {events.map((ev: any) => (
              <li key={ev.id}>
                <strong>{ev.title}</strong> — {ev.date} @ {ev.venue}
              </li>
            ))}
          </ul>
        )}
      </div>

      <div>
        <h4 className="font-medium">Emergency Info</h4>
        {emergency ? (
          <div className="text-sm">
            <div>Police: {emergency.police}</div>
            <div>Ambulance: {emergency.ambulance}</div>
            <div>{emergency.embassy_advice}</div>
          </div>
        ) : (
          <div className="text-sm text-gray-500">Emergency info unavailable</div>
        )}
      </div>
    </div>
  );
}
