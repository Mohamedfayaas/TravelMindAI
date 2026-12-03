import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Loader2, RefreshCw } from 'lucide-react';
import { api } from '@/services/api';
import type { Trip } from '@/types';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';

type BookingStatus = {
  provider: string;
  status: 'pending' | 'confirmed' | 'cancelled';
};

type PackingList = {
  items: Array<{ is_checked: boolean }>;
};

interface TripReadinessCardProps {
  trip: Trip;
  reminderSet: boolean;
  weatherAlerts: string[] | null | undefined;
}

function ReadinessItem({
  title,
  detail,
  complete,
  loading,
  action,
}: {
  title: string;
  detail: string;
  complete: boolean;
  loading: boolean;
  action: ReactNode;
}) {
  const Icon = loading ? Loader2 : complete ? CheckCircle2 : AlertCircle;

  return (
    <div className="flex items-start gap-3 rounded-xl border border-slate-200 p-3">
      <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${loading ? 'animate-spin text-slate-400' : complete ? 'text-emerald-600' : 'text-amber-600'}`} />
      <div className="min-w-0 flex-1">
        <p className="font-medium text-slate-900">{title}</p>
        <p className="mt-1 text-sm text-slate-600">{detail}</p>
        <div className="mt-2">{action}</div>
      </div>
    </div>
  );
}

export function TripReadinessCard({ trip, reminderSet, weatherAlerts }: TripReadinessCardProps) {
  const [bookingStatuses, setBookingStatuses] = useState<BookingStatus[] | null>(null);
  const [packingItems, setPackingItems] = useState<PackingList['items'] | null>(null);
  const [bookingError, setBookingError] = useState<string | null>(null);
  const [packingError, setPackingError] = useState<string | null>(null);
  const [reloadVersion, setReloadVersion] = useState(0);

  useEffect(() => {
    let active = true;
    setBookingStatuses(null);
    setPackingItems(null);
    setBookingError(null);
    setPackingError(null);

    void Promise.allSettled([
      api.get<BookingStatus[]>(`/trips/${trip.id}/booking-status`),
      api.get<PackingList>(`/trips/${trip.id}/packing-items`),
    ]).then(([bookingResult, packingResult]) => {
      if (!active) return;

      if (bookingResult.status === 'fulfilled') {
        setBookingStatuses(bookingResult.value.data);
      } else {
        setBookingError(bookingResult.reason instanceof Error
          ? bookingResult.reason.message
          : String(bookingResult.reason));
      }

      if (packingResult.status === 'fulfilled') {
        setPackingItems(packingResult.value.data.items);
      } else {
        setPackingError(packingResult.reason instanceof Error
          ? packingResult.reason.message
          : String(packingResult.reason));
      }
    });

    return () => {
      active = false;
    };
  }, [trip.id, reloadVersion]);

  const confirmedBookings = bookingStatuses?.filter((item) => item.status === 'confirmed').length ?? 0;
  const pendingBookings = bookingStatuses?.filter((item) => item.status === 'pending').length ?? 0;
  const cancelledBookings = bookingStatuses?.filter((item) => item.status === 'cancelled').length ?? 0;
  const checkedItems = packingItems?.filter((item) => item.is_checked).length ?? 0;
  const bookingReady = bookingStatuses !== null &&
    bookingStatuses.length > 0 &&
    bookingStatuses.every((item) => item.status === 'confirmed');
  const packingReady = packingItems !== null &&
    packingItems.length > 0 &&
    checkedItems === packingItems.length;
  const weatherReady = weatherAlerts?.length === 0;
  const checksReady = [bookingReady, packingReady, weatherReady, reminderSet].filter(Boolean).length;

  const bookingDetail = bookingError
    ? `Could not load booking statuses: ${bookingError}`
    : bookingStatuses === null
      ? 'Loading booking statuses…'
      : bookingStatuses.length === 0
        ? 'No booking statuses have been recorded yet.'
        : `${confirmedBookings} confirmed · ${pendingBookings} pending · ${cancelledBookings} cancelled`;
  const packingDetail = packingError
    ? `Could not load the packing checklist: ${packingError}`
    : packingItems === null
      ? 'Loading packing checklist…'
      : packingItems.length === 0
        ? 'Your packing checklist has not been started.'
        : `${checkedItems} of ${packingItems.length} items packed`;
  const weatherDetail = weatherAlerts === undefined
    ? 'Checking destination weather and safety alerts…'
    : weatherAlerts === null
      ? 'Weather and safety alerts could not be checked.'
      : weatherAlerts.length === 0
        ? 'No active weather or air-quality alerts.'
        : `${weatherAlerts.length} alert${weatherAlerts.length === 1 ? '' : 's'}: ${weatherAlerts[0]}`;

  return (
    <Card className="rounded-2xl border-slate-200 shadow-sm">
      <CardHeader className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <CardTitle className="text-lg">Trip readiness</CardTitle>
            <p className="mt-1 text-sm text-slate-600">
              A quick check of bookings, packing, weather, and your departure reminder.
            </p>
          </div>
          <span className="rounded-full bg-teal-50 px-3 py-1 text-sm font-semibold text-teal-800">
            {checksReady} of 4 ready
          </span>
        </div>
        <Progress value={checksReady * 25} aria-label={`${checksReady} of 4 trip readiness checks complete`} />
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-2">
          <ReadinessItem
            title="Bookings"
            detail={bookingDetail}
            complete={bookingReady}
            loading={bookingStatuses === null && !bookingError}
            action={
              <a href="#trip-tools" className="text-sm font-medium text-teal-700 hover:underline">
                Review booking statuses
              </a>
            }
          />
          <ReadinessItem
            title="Packing"
            detail={packingDetail}
            complete={packingReady}
            loading={packingItems === null && !packingError}
            action={
              <Link to={`/trip/${trip.id}/packing-assistant`} className="text-sm font-medium text-teal-700 hover:underline">
                Open packing checklist
              </Link>
            }
          />
          <ReadinessItem
            title="Weather & safety"
            detail={weatherDetail}
            complete={weatherReady}
            loading={weatherAlerts === undefined}
            action={
              <a href="#trip-weather-safety" className="text-sm font-medium text-teal-700 hover:underline">
                Review weather and safety
              </a>
            }
          />
          <ReadinessItem
            title="Departure reminder"
            detail={reminderSet
              ? 'A reminder is saved on this browser.'
              : 'No departure reminder is set on this browser.'}
            complete={reminderSet}
            loading={false}
            action={
              <a href="#trip-calendar-actions" className="text-sm font-medium text-teal-700 hover:underline">
                {reminderSet ? 'Manage reminder' : 'Set a reminder'}
              </a>
            }
          />
        </div>
        <div className="flex justify-end">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setReloadVersion((version) => version + 1)}
          >
            <RefreshCw className="mr-2 h-4 w-4" />
            Refresh bookings & packing
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
