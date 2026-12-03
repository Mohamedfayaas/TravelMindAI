import { useEffect, useState, type FormEvent } from "react";
import { useTripTools, type LocalActivity } from "@/hooks/use-trip-tools";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatDateTime } from "@/services/date-format";
import { TransportStatusTrackerPanel } from "@/components/TransportStatusTracker";

const bookingProviders = [
  { id: "flights", label: "Flights" },
  { id: "trains", label: "Trains" },
  { id: "buses", label: "Buses" },
  { id: "hotels", label: "Hotels" },
  { id: "sightseeing", label: "Sightseeing" },
] as const;

const bookingStatusLabels = {
  pending: "Confirmation pending",
  confirmed: "Confirmed",
  cancelled: "Cancelled",
} as const;

function buildModeRouteUrl(
  stops: Array<{ lat: number; lon: number }>,
  mode: "walking" | "transit",
) {
  const params = new URLSearchParams({
    api: "1",
    origin: `${stops[0].lat},${stops[0].lon}`,
    destination: `${stops[stops.length - 1].lat},${stops[stops.length - 1].lon}`,
    travelmode: mode,
  });
  if (stops.length > 2) {
    params.set(
      "waypoints",
      stops.slice(1, -1).map((stop) => `${stop.lat},${stop.lon}`).join("|"),
    );
  }
  return `https://www.google.com/maps/dir/?${params.toString()}`;
}

interface Props {
  tripId: number | string;
  defaultTravelDate?: string;
  onLocalActivitiesChange?: (
    activities: LocalActivity[],
    isLoading: boolean,
    error: string | null,
    refresh: () => void,
  ) => void;
}

export function TripTools({ tripId, defaultTravelDate, onLocalActivitiesChange }: Props) {
  const [origin, setOrigin] = useState("");
  const {
    bookingLinks,
    bookingStatuses,
    bookingStatusError,
    savingBookingProvider,
    localActivities,
    localActivitiesError,
    routeEstimates,
    routeEstimatesError,
    emergency,
    loadBookingLinks,
    loadBookingStatuses,
    saveBookingStatus,
    loadLocalActivities,
    refreshLocalActivities,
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
    void loadBookingStatuses(numericTripId);
    loadLocalActivities(numericTripId);
    loadRouteEstimates(numericTripId);
    loadEmergency(numericTripId);
  }, [tripId, loadBookingLinks, loadBookingStatuses, loadLocalActivities, loadRouteEstimates, loadEmergency]);

  useEffect(() => {
    const numericTripId = Number(tripId);
    onLocalActivitiesChange?.(
      localActivities,
      isLoadingActivities,
      localActivitiesError,
      () => refreshLocalActivities(numericTripId),
    );
  }, [
    tripId,
    localActivities,
    isLoadingActivities,
    localActivitiesError,
    onLocalActivitiesChange,
    refreshLocalActivities,
  ]);

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-semibold">Travel Tools</h3>

      <TransportStatusTrackerPanel tripId={tripId} defaultTravelDate={defaultTravelDate} />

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
        <h4 className="font-medium">Booking confirmation tracker</h4>
        <p className="mb-3 text-xs text-gray-500">
          Record the status you received from the provider. TravelMind does not verify bookings or payments.
        </p>
        <ul className="space-y-2">
          {bookingProviders.map((provider) => {
            const savedStatus = bookingStatuses.find((item) => item.provider === provider.id);
            return (
              <li key={provider.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3 text-sm">
                <div>
                  <span className="font-medium">{provider.label}</span>
                  {savedStatus && (
                    <span className="ml-2 text-xs text-gray-500">
                      {bookingStatusLabels[savedStatus.status]} · {formatDateTime(savedStatus.updated_at)}
                    </span>
                  )}
                </div>
                <label className="flex items-center gap-2">
                  <span className="sr-only">{provider.label} booking status</span>
                  <select
                    aria-label={`${provider.label} booking status`}
                    className="rounded-md border border-slate-300 bg-white px-2 py-1.5"
                    value={savedStatus?.status ?? ""}
                    disabled={savingBookingProvider === provider.id}
                    onChange={(event) => {
                      const statusValue = event.target.value;
                      if (
                        statusValue === "pending" ||
                        statusValue === "confirmed" ||
                        statusValue === "cancelled"
                      ) {
                        const numericTripId = Number(tripId);
                        if (Number.isFinite(numericTripId)) {
                          void saveBookingStatus(numericTripId, provider.id, statusValue);
                        }
                      }
                    }}
                  >
                    <option value="" disabled>
                      Update status…
                    </option>
                    <option value="pending">Confirmation pending</option>
                    <option value="confirmed">Confirmed</option>
                    <option value="cancelled">Cancelled</option>
                  </select>
                </label>
              </li>
            );
          })}
        </ul>
        {bookingStatusError && (
          <p role="alert" className="mt-2 text-sm text-red-600">
            Could not save booking status: {bookingStatusError}
          </p>
        )}
      </div>

      <div>
        <h4 className="font-medium">Route and travel-mode estimates</h4>
        <p className="mb-2 text-xs text-gray-500">
          Driving distance and time use OSRM without live traffic. Walking and public-transit routes open in Google Maps for current mode-specific options.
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
                  Day {route.day_number} · {(route.distance_meters / 1000).toFixed(1)} km · about {Math.max(1, Math.round(route.duration_seconds / 60))} min driving; plan {Math.max(1, Math.round(route.recommended_duration_seconds / 60))} min with buffer
                </span>
                <div className="flex flex-wrap gap-3">
                  <a
                    href={route.google_maps_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-teal-700 hover:underline"
                  >
                    Driving
                  </a>
                  <a
                    href={buildModeRouteUrl(route.stops, "walking")}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-teal-700 hover:underline"
                  >
                    Walking
                  </a>
                  <a
                    href={buildModeRouteUrl(route.stops, "transit")}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-teal-700 hover:underline"
                  >
                    Public transit
                  </a>
                </div>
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
                ? "No nearby places to display right now."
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
                {activity.address && (
                  <div className="text-xs text-gray-500">{activity.address}</div>
                )}
                {activity.cuisine && (
                  <div className="text-xs text-gray-500">Cuisine: {activity.cuisine}</div>
                )}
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
                    OSM listing checked {formatDateTime(activity.checked_at)}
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
