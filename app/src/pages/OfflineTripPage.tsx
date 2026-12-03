import { Link, useParams } from "react-router-dom";
import { ArrowLeft, WifiOff } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { getOfflineTrip } from "@/services/offline-trip-cache";
import { formatDate } from "@/services/date-format";

export default function OfflineTripPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const trip = user?.id && id ? getOfflineTrip(user.id, id) : null;

  if (!trip) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center">
        <p className="text-slate-600">This offline draft is not available on this device.</p>
        <Link to="/plan" className="mt-4 inline-flex items-center gap-2 text-teal-700 hover:underline">
          <ArrowLeft className="h-4 w-4" />
          Return to trip planning
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <Link to="/plan" className="mb-6 inline-flex items-center gap-2 text-sm font-medium text-teal-700 hover:underline">
        <ArrowLeft className="h-4 w-4" />
        Plan another trip
      </Link>
      <div className="mb-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-amber-950">
        <div className="flex items-start gap-3">
          <WifiOff className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-semibold">Offline draft · saved only on this device</p>
            <p className="mt-1 text-sm">
              These are general planning ideas, not live AI recommendations. Venues, opening hours,
              safety details, and costs have not been verified. This draft is not uploaded to your account.
            </p>
          </div>
        </div>
      </div>

      <header className="mb-8">
        <p className="text-sm font-semibold uppercase tracking-wide text-teal-700">Offline itinerary draft</p>
        <h1 className="mt-2 text-3xl font-bold text-slate-950">{trip.destination}</h1>
        <p className="mt-2 text-slate-600">
          {formatDate(trip.start_date)} – {formatDate(trip.end_date)} · {trip.travelers} traveler{trip.travelers === 1 ? "" : "s"}
        </p>
        {trip.interests.length > 0 && (
          <p className="mt-2 text-sm text-slate-600">Interests: {trip.interests.join(", ")}</p>
        )}
      </header>

      <div className="space-y-5">
        {(trip.itinerary_days ?? []).map((day, index) => {
          const date = new Date(`${trip.start_date}T00:00:00Z`);
          date.setUTCDate(date.getUTCDate() + index);
          return (
          <section key={day.day_number} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-950">{day.title}</h2>
            <p className="mt-1 text-sm text-slate-500">
              {formatDate(date.toISOString().slice(0, 10))}
            </p>
            <ol className="mt-4 space-y-4">
              {day.activities.map((activity) => (
                <li key={activity.id} className="border-l-2 border-teal-200 pl-4">
                  <p className="text-sm font-semibold text-slate-900">{activity.time} · {activity.title}</p>
                  <p className="mt-1 text-sm text-slate-600">{activity.description}</p>
                </li>
              ))}
            </ol>
            <div className="mt-4 rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
              <p>{day.meal_suggestions.breakfast}</p>
              <p className="mt-1">{day.meal_suggestions.lunch}</p>
              <p className="mt-1">{day.meal_suggestions.dinner}</p>
            </div>
          </section>
          );
        })}
      </div>
    </div>
  );
}
