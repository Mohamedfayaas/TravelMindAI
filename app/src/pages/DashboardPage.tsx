import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { differenceInCalendarDays, isAfter, isBefore, parseISO, startOfToday } from 'date-fns';
import { tripsAPI } from '@/services/api';
import { formatDate } from '@/services/date-format';
import { formatCurrency, getCurrencyCode } from '@/services/destination-currency';
import {
  getCuratedDestinationImage,
  getDestinationImage,
  type DestinationImage,
} from '@/services/destination-images';
import type { Trip } from '@/types';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Calendar,
  MapPin,
  Users,
  Trash2,
  Compass,
  ArrowRight,
  DollarSign,
  Sparkles,
  Plus,
  Plane,
} from 'lucide-react';
import toast from 'react-hot-toast';

function TripDestinationImage({ destination }: { destination: string }) {
  const [image, setImage] = useState<DestinationImage | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let isActive = true;
    setImage(null);
    setIsLoading(true);

    const curatedImage = getCuratedDestinationImage(destination);
    if (curatedImage) {
      setImage(curatedImage);
      setIsLoading(false);
      return () => {
        isActive = false;
      };
    }

    void getDestinationImage(destination)
      .then((destinationImage) => {
        if (isActive && destinationImage) setImage(destinationImage);
      })
      .catch(() => {
        if (isActive) setImage(null);
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, [destination]);

  return (
    <>
      {image ? (
        <img
          src={image.url}
          alt={image.alt}
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
          onError={() => setImage(null)}
        />
      ) : (
        <div
          className="flex h-full w-full items-center justify-center bg-gradient-to-br from-teal-100 via-cyan-50 to-amber-50 px-5 text-center"
          role="img"
          aria-label={isLoading ? `Finding a photo for ${destination}` : `No destination photo found for ${destination}`}
        >
          <div className="max-w-xs">
            <MapPin className="mx-auto mb-2 h-7 w-7 text-teal-700" />
            <p className="font-semibold text-slate-800">{destination}</p>
            <p className="mt-1 text-xs text-slate-600">
              {isLoading ? 'Finding a photo for this location…' : 'No matching location photo found.'}
            </p>
          </div>
        </div>
      )}
      {image?.attributionUrl && (
        <div className="absolute bottom-2 right-2 z-10 rounded bg-black/55 px-1.5 py-1 text-[10px] text-white/90">
          {image.attributionText ? (
            <>
              <a
                href={image.attributionUrl}
                target="_blank"
                rel="noreferrer"
                className="hover:underline"
                onClick={(event) => event.stopPropagation()}
              >
                Photo: {image.attributionText}
              </a>
              {image.licenseUrl && (
                <>
                  {' · '}
                  <a
                    href={image.licenseUrl}
                    target="_blank"
                    rel="noreferrer"
                    onClick={(event) => event.stopPropagation()}
                    className="underline"
                  >
                    {image.licenseText || 'License'}
                  </a>
                </>
              )}
            </>
          ) : (
            <a
              href={image.attributionUrl}
              target="_blank"
              rel="noreferrer"
              className="hover:underline"
              onClick={(event) => event.stopPropagation()}
            >
              Wikimedia Commons
            </a>
          )}
        </div>
      )}
    </>
  );
}

type TripTimingStatus = 'Upcoming' | 'In progress' | 'Completed';

function getTripTimingStatus(trip: Trip): TripTimingStatus {
  const today = startOfToday();
  if (isBefore(parseISO(trip.end_date), today)) return 'Completed';
  if (isAfter(parseISO(trip.start_date), today)) return 'Upcoming';
  return 'In progress';
}

function formatTripDateRange(trip: Trip): string {
  return `${formatDate(trip.start_date)} – ${formatDate(trip.end_date)}`;
}

function getTripDurationDays(trip: Trip): number {
  return Math.max(1, differenceInCalendarDays(parseISO(trip.end_date), parseISO(trip.start_date)) + 1);
}

function getTripDeleteErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return 'Unable to reach the server. Check your connection and try again.';
    }

    if (error.response.status === 403) {
      return "You don't have permission to delete this trip.";
    }

    if (error.response.status === 404) {
      return 'This trip could not be found. Refresh the page and try again.';
    }
  }

  return "We couldn't delete this trip right now. Please try again.";
}

type PendingTripDeletion = {
  trip: Trip;
  index: number;
};

export default function DashboardPage() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [deleteTripId, setDeleteTripId] = useState<string | null>(null);
  const [pendingDeletion, setPendingDeletion] = useState<PendingTripDeletion | null>(null);
  const pendingDeletionTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const isMounted = useRef(false);

  useEffect(() => {
    isMounted.current = true;
    return () => {
      isMounted.current = false;
    };
  }, []);

  useEffect(() => {
    let isActive = true;
    void tripsAPI
      .getTrips()
      .then((data) => {
        if (isActive) setTrips(data);
      })
      .catch(() => {
        if (isActive) toast.error('Failed to load trips');
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, []);

  const restoreTrip = (pending: PendingTripDeletion) => {
    setTrips((currentTrips) => {
      if (currentTrips.some((trip) => trip.id === pending.trip.id)) return currentTrips;
      const restoredTrips = [...currentTrips];
      restoredTrips.splice(Math.min(pending.index, restoredTrips.length), 0, pending.trip);
      return restoredTrips;
    });
  };

  const handleUndoDelete = () => {
    if (!pendingDeletion) return;
    if (pendingDeletionTimer.current) clearTimeout(pendingDeletionTimer.current);
    pendingDeletionTimer.current = null;
    restoreTrip(pendingDeletion);
    setPendingDeletion(null);
    toast.success('Trip restored.');
  };

  const handleDelete = () => {
    if (!deleteTripId || pendingDeletion) return;
    const tripId = deleteTripId;
    const trip = trips.find((candidate) => candidate.id === tripId);
    if (!trip) return;

    const pending = { trip, index: trips.findIndex((candidate) => candidate.id === tripId) };
    setTrips((currentTrips) => currentTrips.filter((candidate) => candidate.id !== tripId));
    setPendingDeletion(pending);
    setDeleteTripId(null);
    toast.success(`Trip to ${trip.destination} removed. You can undo this for 5 seconds.`);

    pendingDeletionTimer.current = setTimeout(async () => {
      pendingDeletionTimer.current = null;
      try {
        await tripsAPI.deleteTrip(tripId);
        if (isMounted.current) {
          setPendingDeletion(null);
          toast.success(`Trip to ${trip.destination} deleted.`);
        }
      } catch (error) {
        if (isMounted.current) {
          restoreTrip(pending);
          setPendingDeletion(null);
        }
        toast.error(getTripDeleteErrorMessage(error));
      }
    }, 5000);
  };

  const upcomingTrips = trips.filter(
    (trip) => new Date(trip.end_date) >= new Date()
  ).length;
  const totalTravelers = trips.reduce((total, trip) => total + trip.travelers, 0);

  if (isLoading) {
    return (
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <Skeleton className="h-10 w-64 mb-2" />
          <Skeleton className="h-5 w-96" />
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="bg-white rounded-2xl overflow-hidden shadow-sm border border-slate-100"
            >
              <Skeleton className="h-48 w-full" />
              <div className="p-5 space-y-3">
                <Skeleton className="h-6 w-3/4" />
                <Skeleton className="h-4 w-1/2" />
                <Skeleton className="h-4 w-2/3" />
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (trips.length === 0 && !pendingDeletion) {
    return (
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-16">
        <motion.div
          className="text-center max-w-md mx-auto"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="inline-flex items-center justify-center w-20 h-20 rounded-3xl bg-gradient-to-br from-teal-100 to-cyan-100 mb-6">
            <Compass className="h-10 w-10 text-teal-600" />
          </div>
          <h2 className="text-2xl font-bold text-slate-900 mb-3">
            No trips yet
          </h2>
          <p className="text-slate-600 mb-8 leading-relaxed">
            Start your adventure by creating your first AI-powered trip
            itinerary. It's quick, easy, and personalized just for you.
          </p>
          <Button
            asChild
            className="bg-gradient-to-r from-teal-500 to-cyan-600 hover:from-teal-600 hover:to-cyan-700 text-white px-6 py-5 rounded-xl shadow-lg shadow-teal-500/25"
          >
            <Link to="/plan" className="flex items-center gap-2">
              <Sparkles className="h-5 w-5" />
              Plan Your First Trip
            </Link>
          </Button>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-[calc(100vh-4rem)] bg-[#f5f8f7]">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="mb-8 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="mb-2 text-sm font-semibold uppercase tracking-[0.18em] text-teal-700">Your travel desk</p>
          <h1 className="text-4xl font-bold tracking-tight text-slate-950">My trips</h1>
          <p className="mt-2 max-w-xl text-slate-600">
            Keep every route, reservation, and good idea in one beautifully organized place.
          </p>
        </div>
        <Button
          asChild
          className="h-12 rounded-xl bg-slate-950 px-5 text-white shadow-lg shadow-slate-900/15 hover:bg-teal-700"
        >
          <Link to="/plan" className="flex items-center gap-2">
            <Plus className="h-4 w-4" />
            Plan New Trip
          </Link>
        </Button>
      </div>

      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { label: 'Saved journeys', value: trips.length, icon: MapPin, tone: 'text-teal-700 bg-teal-100' },
          { label: 'Upcoming trips', value: upcomingTrips, icon: Plane, tone: 'text-cyan-700 bg-cyan-100' },
          { label: 'Travelers planned', value: totalTravelers, icon: Users, tone: 'text-amber-700 bg-amber-100' },
        ].map((stat) => (
          <div key={stat.label} className="flex items-center gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
            <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${stat.tone}`}>
              <stat.icon className="h-5 w-5" />
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-950">{stat.value}</p>
              <p className="text-sm text-slate-500">{stat.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Trip Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <AnimatePresence mode="popLayout">
          {trips.map((trip, index) => {
            const timingStatus = getTripTimingStatus(trip);
            const statusStyles: Record<TripTimingStatus, string> = {
              Upcoming: 'bg-white/95 text-teal-800',
              'In progress': 'bg-emerald-500 text-white',
              Completed: 'bg-slate-900/75 text-white',
            };
            const durationDays = getTripDurationDays(trip);
            return (
            <motion.div
              key={trip.id}
              layout
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9 }}
              transition={{ delay: index * 0.05 }}
              className="group bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl border border-slate-100 hover:border-teal-100 transition-all duration-300"
            >
              {/* Thumbnail */}
              <div className="relative h-48 overflow-hidden">
                <TripDestinationImage destination={trip.destination} />
                <div className="absolute inset-0 bg-gradient-to-t from-black/50 to-transparent" />
                <span className={`absolute left-3 top-3 rounded-full px-3 py-1 text-xs font-semibold shadow-sm ${statusStyles[timingStatus]}`}>
                  {timingStatus}
                </span>
                <div className="absolute bottom-3 left-3 right-3">
                  <h3 className="text-lg font-bold text-white flex items-center gap-2">
                    <MapPin className="h-4 w-4 text-teal-400" />
                    {trip.destination}
                  </h3>
                </div>
                {/* Delete Button */}
                  <button
                  type="button"
                  aria-label={`Delete trip to ${trip.destination}`}
                  title="Delete trip"
                  onClick={() => setDeleteTripId(trip.id)}
                  disabled={!!pendingDeletion}
                  className="absolute top-3 right-3 p-2 rounded-lg bg-white/20 backdrop-blur-sm text-white opacity-100 focus-visible:opacity-100 sm:opacity-0 sm:group-hover:opacity-100 hover:bg-red-500/80 transition-all duration-200"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              {/* Content */}
              <div className="p-5">
                <div className="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-slate-600">
                  <span className="flex items-center gap-1.5">
                    <Calendar className="h-4 w-4 text-teal-500" />
                    {formatTripDateRange(trip)}
                  </span>
                  <span className="text-xs text-slate-400">
                    {durationDays} {durationDays === 1 ? 'day' : 'days'}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Users className="h-4 w-4 text-cyan-500" />
                    {trip.travelers} {trip.travelers === 1 ? 'traveler' : 'travelers'}
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-1.5 text-sm text-slate-700">
                    <DollarSign className="h-4 w-4 text-emerald-500" />
                    <span className="font-semibold">
                      {formatCurrency(trip.budget, trip.currency_code ?? getCurrencyCode(trip.destination))}
                    </span>
                    <span className="text-slate-400">total budget</span>
                  </div>
                  <Link
                    to={`/trip/${trip.id}`}
                    className="flex items-center gap-1 text-sm font-medium text-teal-600 hover:text-teal-700 transition-colors"
                  >
                    View Details
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>

                {/* Interests */}
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {trip.interests.slice(0, 3).map((interest) => (
                    <span
                      key={interest}
                      className="px-2.5 py-1 rounded-full bg-teal-50 text-teal-700 text-xs font-medium"
                    >
                      {interest}
                    </span>
                  ))}
                  {trip.interests.length > 3 && (
                    <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 text-xs">
                      +{trip.interests.length - 3}
                    </span>
                  )}
                </div>
              </div>
            </motion.div>
            );
          })}
        </AnimatePresence>
      </div>

      {pendingDeletion && (
        <div
          role="status"
          className="fixed bottom-6 left-1/2 z-50 flex w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-xl"
        >
          <p className="text-sm text-slate-700">
            Trip to <span className="font-semibold">{pendingDeletion.trip.destination}</span> will be permanently deleted in 5 seconds.
          </p>
          <Button variant="outline" onClick={handleUndoDelete} className="shrink-0 rounded-lg">
            Undo
          </Button>
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      <Dialog
        open={!!deleteTripId}
        onOpenChange={(open) => {
          if (!open) setDeleteTripId(null);
        }}
      >
        <DialogContent className="rounded-2xl">
          <DialogHeader>
            <DialogTitle className="text-xl">
              Delete trip to {trips.find((trip) => trip.id === deleteTripId)?.destination}?
            </DialogTitle>
            <DialogDescription>
              The itinerary and related trip details will be deleted. You can undo this for 5 seconds after confirming.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2">
            <Button
              variant="outline"
              onClick={() => setDeleteTripId(null)}
              className="rounded-xl"
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDelete}
              className="rounded-xl"
            >
              <Trash2 className="h-4 w-4 mr-2" />
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
}
