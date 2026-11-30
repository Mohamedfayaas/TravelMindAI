import { useEffect, useState, type FormEvent } from "react";
import { useTripTools } from "@/hooks/use-trip-tools";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface Props {
  tripId: number | string;
}

export function TripTools({ tripId }: Props) {
  const [origin, setOrigin] = useState("");
  const {
    bookingLinks,
    localActivities,
    localActivitiesError,
    routeEstimates,
    routeEstimatesError,
    emergency,
    loadBookingLinks,
    loadLocalActivities,
    loadRouteEstimates,
    loadEmergency,
    isLoading,
    isLoadingActivities,
    isLoadingRoutes,
  } =
    useTripTools();

  const handleBookingSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const numericTripId = Number(tripId);
    if (Number.isFinite(numericTripId)) {
      void loadBookingLinks(numericTripId, origin.trim());
    }
  };

  useEffect(() => {
    if (!tripId) return;
    const numericTripId = Number(tripId);
    if (!Number.isFinite(numericTripId)) return;
    loadBookingLinks(numericTripId);
    loadLocalActivities(numericTripId);
    loadRouteEstimates(numericTripId);
    loadEmergency(numericTripId);
  }, [tripId, loadBookingLinks, loadLocalActivities, loadRouteEstimates, loadEmergency]);

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold">Travel Tools</h3>

      <div>
        <h4 className="font-medium">Live travel booking searches</h4>
        {isLoading && !bookingLinks ? (
          <div>Loading...</div>
        ) : bookingLinks ? (
          <div className="space-y-3">
            <p className="text-sm text-gray-600">
              {origin.trim() ? `From ${origin.trim()} · ` : ""}
              To {bookingLinks.destination} · {bookingLinks.start_date} to {bookingLinks.end_date} · {bookingLinks.travelers} travelers
            </p>
            <form onSubmit={handleBookingSearch} className="flex flex-wrap items-end gap-2">
              <label className="min-w-52 flex-1 text-sm font-medium" htmlFor="booking-origin">
                Starting city for flights
                <Input
                  id="booking-origin"
                  value={origin}
                  onChange={(event) => setOrigin(event.target.value)}
                  placeholder="Optional, e.g. Chennai"
                  maxLength={120}
                />
              </label>
              <Button type="submit" variant="outline" disabled={isLoading}>
                Update flight search
              </Button>
            </form>
            <div className="flex flex-wrap gap-2">
              <Button asChild>
                <a href={bookingLinks.flights} target="_blank" rel="noreferrer">Flights · Google Flights</a>
              </Button>
              <Button asChild variant="outline">
                <a href={bookingLinks.trains} target="_blank" rel="noreferrer">Trains · IRCTC</a>
              </Button>
              <Button asChild variant="outline">
                <a href={bookingLinks.buses} target="_blank" rel="noreferrer">Buses · redBus</a>
              </Button>
              <Button asChild variant="outline">
                <a href={bookingLinks.hotels} target="_blank" rel="noreferrer">Hotels · Booking.com</a>
              </Button>
              <Button asChild variant="outline">
                <a href={bookingLinks.sightseeing} target="_blank" rel="noreferrer">Sightseeing · Klook</a>
              </Button>
            </div>
            <p className="text-xs text-gray-500">
              Live availability and final prices are shown by each provider. Train and bus sites may ask you to re-enter the route. Complete booking and payment on the provider site.
            </p>
          </div>
        ) : (
          <div className="text-sm text-gray-500">
            {isLoading ? "Loading..." : "Live booking searches are unavailable right now."}
          </div>
        )}
      </div>

      <div>
        <h4 className="font-medium">Drive-time route estimates</h4>
        <p className="mb-2 text-xs text-gray-500">
          OSRM road estimates between mapped stops; driving only, with no live traffic data.
        </p>
        {isLoadingRoutes ? (
          <div className="text-sm text-gray-500">Calculating routes...</div>
        ) : routeEstimatesError ? (
          <div className="text-sm text-red-600">
            Route estimates unavailable: {routeEstimatesError}
          </div>
        ) : routeEstimates?.days.length ? (
          <ul className="space-y-2">
            {routeEstimates.days.map((route) => (
              <li key={route.day_number} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3 text-sm">
                <span>
                  Day {route.day_number} · {(route.distance_meters / 1000).toFixed(1)} km · about {Math.max(1, Math.round(route.duration_seconds / 60))} min driving
                </span>
                <a
                  href={route.google_maps_url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-medium text-teal-700 hover:underline"
                >
                  Open route in Google Maps
                </a>
              </li>
            ))}
          </ul>
        ) : (
          <div className="text-sm text-gray-500">
            No route estimate yet; at least two mapped itinerary stops are needed on a day.
          </div>
        )}
      </div>

      <div>
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h4 className="font-medium">Nearby places from OpenStreetMap</h4>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={isLoadingActivities}
            onClick={() => {
              const numericTripId = Number(tripId);
              if (Number.isFinite(numericTripId)) void loadLocalActivities(numericTripId);
            }}
          >
            {isLoadingActivities ? "Refreshing..." : "Refresh places"}
          </Button>
        </div>
        <p className="mb-2 text-xs text-gray-500">
          OSM listings are community-maintained, not official venue confirmation. Verify hours and fees before visiting.
        </p>
        {localActivities.length === 0 ? (
          <div className="text-sm text-gray-500">
            {isLoadingActivities
              ? "Finding nearby places..."
              : localActivitiesError
                ? `Live activity search failed: ${localActivitiesError}`
                : "No mapped activities were found for this destination."}
          </div>
        ) : (
          <ul className="space-y-2">
            {localActivities.map((activity) => (
              <li key={activity.id} className="rounded-lg border border-slate-200 p-3 text-sm">
                <a href={activity.map_url} target="_blank" rel="noreferrer" className="font-semibold text-teal-700 hover:underline">
                  {activity.name}
                </a>
                <div className="text-gray-600">
                  {activity.category} · {(activity.distance_meters / 1000).toFixed(1)} km away
                </div>
                <div className="text-xs text-gray-500">
                  Opening hours: {activity.opening_hours || "Not listed"}
                </div>
                <div className="text-xs text-gray-500">
                  Entry fee: {activity.charge
                    ? `Listed charge: ${activity.charge}`
                    : activity.fee?.toLowerCase() === "no"
                      ? "Listed as no fee"
                      : activity.fee?.toLowerCase() === "yes"
                        ? "Fee applies; amount not listed"
                        : activity.fee
                          ? `Listed fee: ${activity.fee}`
                          : "Not listed"}
                </div>
                {activity.checked_at && (
                  <div className="text-xs text-gray-500">
                    OSM listing checked {new Date(activity.checked_at).toLocaleString()}
                  </div>
                )}
                {activity.website && (
                  <a
                    href={activity.website}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-1 inline-block text-xs font-medium text-teal-700 hover:underline"
                  >
                    Venue website
                  </a>
                )}
                <a
                  href={activity.klook_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-block text-xs font-medium text-teal-700 hover:underline"
                >
                  Search tickets and tours on Klook
                </a>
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
