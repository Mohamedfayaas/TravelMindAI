import { useState, useEffect, useRef, useCallback } from 'react';
import { Link, useParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { realtimeAPI, tripsAPI } from '@/services/api';
import { formatDate, formatDateTime } from '@/services/date-format';
import type { Trip, DayItinerary, TripVariant, ChatMessage } from '@/types';
import { Button } from '@/components/ui/button';
import { Spinner } from '@/components/ui/spinner';
import { Skeleton } from '@/components/ui/skeleton';
import { Input } from '@/components/ui/input';
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Polyline,
} from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  Calendar,
  MapPin,
  Clock,
  DollarSign,
  Utensils,
  Download,
  MessageSquare,
  Share2,
  ChevronDown,
  ChevronUp,
  LayoutGrid,
  Map,
  Send,
  Sparkles,
  GitCompare,
  Check,
  X,
  CircleDot,
  Bus,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { ShareTripDialog } from '@/components/ShareTripDialog';
import { BudgetOptimizerCard } from '@/components/BudgetOptimizerCard';
import { PackingAssistantPanel } from '@/components/PackingAssistantPanel';
import { RiskAnalysisCard } from '@/components/RiskAnalysisCard';
import { TripReadinessCard } from '@/components/TripReadinessCard';
import { TripJournal } from '@/components/TripJournal';
import { CollaborationPanel } from '@/components/CollaborationPanel';
import { DayFeedback } from '@/components/DayFeedback';
import { TripTools } from '@/components/TripTools';
import { TripCalendarActions } from '@/components/TripCalendarActions';
import { TripTravelOrganizer } from '@/components/TripTravelOrganizer';
import { allocateTripBudget, type DayBudgetAllocation } from '@/services/budget-allocation';
import { MoodBoard } from '@/components/MoodBoard';
import { MaduraiSightseeingGuide } from '@/components/MaduraiSightseeingGuide';
import { useAuth } from '@/context/AuthContext';
import { getOfflineTrip, saveOfflineTrip } from '@/services/offline-trip-cache';
import { getImportantPlaces, getItineraryPlaceCandidates } from '@/services/important-places';
import { getActivityCostEstimate } from '@/services/activity-cost-estimate';
import { formatCurrency, getCurrencyCode } from '@/services/destination-currency';
import type { LocalActivity } from '@/hooks/use-trip-tools';

const variantDisplayNames: Record<TripVariant['name'], string> = {
  Budget: 'Economy',
  'Mid-Range': 'Balanced',
  Luxury: 'Premium',
};

type DestinationMapLocation = {
  lat: number;
  lng: number;
  name: string;
};

type GeocodeResponse = {
  normalized?: {
    lat?: number | null;
    lon?: number | null;
    display_name?: string | null;
  };
};

// Fix Leaflet icons
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

const DefaultIcon = L.icon({
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});
L.Marker.prototype.options.icon = DefaultIcon;

const activityIcons: Record<string, typeof CircleDot> = {
  sightseeing: MapPin,
  food: Utensils,
  adventure: Sparkles,
  relaxation: Calendar,
  culture: CircleDot,
  shopping: Bus,
  transit: Bus,
};

const activityColors: Record<string, string> = {
  sightseeing: 'bg-blue-50 text-blue-700 border-blue-200',
  food: 'bg-orange-50 text-orange-700 border-orange-200',
  adventure: 'bg-violet-50 text-violet-700 border-violet-200',
  relaxation: 'bg-teal-50 text-teal-700 border-teal-200',
  culture: 'bg-amber-50 text-amber-700 border-amber-200',
  shopping: 'bg-pink-50 text-pink-700 border-pink-200',
  transit: 'bg-slate-50 text-slate-700 border-slate-200',
};

export default function ItineraryPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const [trip, setTrip] = useState<Trip | null>(null);
  const [weatherReadinessAlerts, setWeatherReadinessAlerts] = useState<string[] | null>();
  const [reminderSet, setReminderSet] = useState(false);
  const [isOfflineCopy, setIsOfflineCopy] = useState(false);
  const [offlineCopySaved, setOfflineCopySaved] = useState(false);
  const [destinationLocation, setDestinationLocation] = useState<DestinationMapLocation | null>(null);
  const [isLoadingDestinationLocation, setIsLoadingDestinationLocation] = useState(false);
  const [destinationLocationError, setDestinationLocationError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [viewMode, setViewMode] = useState<'cards' | 'map'>('cards');
  const [expandedDays, setExpandedDays] = useState<Set<number>>(new Set([0]));
  const [chatMessage, setChatMessage] = useState('');
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [isRefining, setIsRefining] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const [showVariants, setShowVariants] = useState(false);
  const [variants, setVariants] = useState<TripVariant[]>([]);
  const [isLoadingVariants, setIsLoadingVariants] = useState(false);
  const [isExportingPDF, setIsExportingPDF] = useState(false);
  const [isShareOpen, setIsShareOpen] = useState(false);
  const [nearbyPlaces, setNearbyPlaces] = useState<LocalActivity[]>([]);
  const [nearbyPlacesLoading, setNearbyPlacesLoading] = useState(true);
  const [nearbyPlacesError, setNearbyPlacesError] = useState<string | null>(null);
  const [retryNearbyPlaces, setRetryNearbyPlaces] = useState<(() => void) | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const handleLocalActivitiesChange = useCallback((
    activities: LocalActivity[],
    isLoadingActivities: boolean,
    error: string | null,
    retry: () => void,
  ) => {
    setNearbyPlaces(activities);
    setNearbyPlacesLoading(isLoadingActivities);
    setNearbyPlacesError(error);
    setRetryNearbyPlaces(() => retry);
  }, []);

  useEffect(() => {
    setWeatherReadinessAlerts(undefined);
  }, [trip?.id]);

  useEffect(() => {
    if (!id) return;
    let isActive = true;
    setOfflineCopySaved(false);
    setIsOfflineCopy(false);
    void tripsAPI
      .getTrip(id)
      .then((data) => {
        if (!isActive) return;
        setTrip(data);
        setIsOfflineCopy(false);
        if (user?.id) {
          try {
            saveOfflineTrip(user.id, data);
            setOfflineCopySaved(true);
          } catch (error) {
            setOfflineCopySaved(false);
            console.error('Could not save an offline trip copy.', error);
            toast.error('Trip loaded, but this browser could not save an offline copy.');
          }

        }
        if (data.itinerary_days) {
          setExpandedDays(new Set(data.itinerary_days.map((_, i) => i)));
        }
      })
      .catch(() => {
        if (!isActive) return;
        const cachedTrip = user?.id && id ? getOfflineTrip(user.id, id) : null;
        if (cachedTrip) {
          setTrip(cachedTrip);
          setIsOfflineCopy(true);
          setOfflineCopySaved(true);
          if (cachedTrip.itinerary_days) {
            setExpandedDays(new Set(cachedTrip.itinerary_days.map((_, i) => i)));
          }
          toast('Showing the saved offline itinerary. Live tools need an internet connection.');
        } else {
          toast.error('Failed to load trip. No offline copy is available on this device.');
        }
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, [id, user?.id]);

  useEffect(() => {
    if (!trip || viewMode !== 'map') return;

    const hasMappedActivities = trip.itinerary_days?.some((day) =>
      day.activities.some((activity) => activity.location)
    ) ?? false;
    if (hasMappedActivities) {
      setDestinationLocation(null);
      setIsLoadingDestinationLocation(false);
      return;
    }

    const dayLocation = trip.itinerary_days?.find(
      (day) =>
        typeof day.location_lat === 'number' &&
        Number.isFinite(day.location_lat) &&
        typeof day.location_lng === 'number' &&
        Number.isFinite(day.location_lng)
    );
    if (
      dayLocation &&
      typeof dayLocation.location_lat === 'number' &&
      typeof dayLocation.location_lng === 'number'
    ) {
      setDestinationLocation({
        lat: dayLocation.location_lat,
        lng: dayLocation.location_lng,
        name: dayLocation.location_name || trip.destination,
      });
      setDestinationLocationError(null);
      setIsLoadingDestinationLocation(false);
      return;
    }

    let isActive = true;
    setDestinationLocation(null);
    setDestinationLocationError(null);
    setIsLoadingDestinationLocation(true);

    void realtimeAPI
      .geocode(trip.destination)
      .then((result: GeocodeResponse) => {
        if (!isActive) return;
        const location = result?.normalized;
        if (
          typeof location?.lat !== 'number' ||
          !Number.isFinite(location.lat) ||
          typeof location.lon !== 'number' ||
          !Number.isFinite(location.lon)
        ) {
          setDestinationLocationError(`Could not locate ${trip.destination}.`);
          return;
        }

        setDestinationLocation({
          lat: location.lat,
          lng: location.lon,
          name: location.display_name || trip.destination,
        });
      })
      .catch(() => {
        if (isActive) {
          setDestinationLocationError(`Could not load the map for ${trip.destination}.`);
        }
      })
      .finally(() => {
        if (isActive) setIsLoadingDestinationLocation(false);
      });

    return () => {
      isActive = false;
    };
  }, [trip, viewMode]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory, isRefining]);

  const toggleDay = (index: number) => {
    setExpandedDays((prev) => {
      const next = new Set(prev);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      return next;
    });
  };

  const handleSendMessage = async () => {
    if (!chatMessage.trim() || !trip) return;

    const userMsg: ChatMessage = {
      id: `msg-${Date.now()}`,
      role: 'user',
      content: chatMessage,
      timestamp: new Date().toISOString(),
    };

    setChatHistory((prev) => [...prev, userMsg]);
    setChatMessage('');
    setIsRefining(true);

    try {
      const updatedDays = await tripsAPI.refineTrip(trip.id, userMsg.content);
      const assistantMsg: ChatMessage = {
        id: `msg-${Date.now() + 1}`,
        role: 'assistant',
        content: `I've updated your itinerary based on your request. Check out the changes in Day 1!`,
        timestamp: new Date().toISOString(),
      };
      setChatHistory((prev) => [...prev, assistantMsg]);
      setTrip((prev) => (prev ? { ...prev, itinerary_days: updatedDays } : null));
      toast.success('Itinerary updated!');
    } catch {
      toast.error('Failed to refine itinerary');
    } finally {
      setIsRefining(false);
    }
  };

  const handleExportPDF = async () => {
    if (!trip) return;
    setIsExportingPDF(true);
    let objectUrl: string | null = null;
    try {
      const blob = await tripsAPI.exportPDF(trip.id);
      if (blob.size === 0 || blob.type !== 'application/pdf') {
        throw new Error('The server did not return a valid PDF file.');
      }
      const downloadUrl = window.URL.createObjectURL(blob);
      objectUrl = downloadUrl;
      const a = document.createElement('a');
      const destinationSlug = trip.destination
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-|-$/g, '') || 'trip';
      a.href = downloadUrl;
      a.download = `itinerary-${destinationSlug}-${trip.id}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(downloadUrl), 1000);
      objectUrl = null;
      toast.success('PDF downloaded!');
    } catch {
      if (objectUrl) window.URL.revokeObjectURL(objectUrl);
      toast.error('Failed to export PDF');
    } finally {
      setIsExportingPDF(false);
    }
  };

  const handleCompareVariants = async () => {
    if (!trip) return;
    setIsLoadingVariants(true);
    setShowVariants(true);
    try {
      const data = await tripsAPI.generateVariants({
        destination: trip.destination,
        start_date: trip.start_date,
        end_date: trip.end_date,
        budget: trip.budget,
        interests: trip.interests,
        travelers: trip.travelers,
      });
      setVariants(data);
    } catch {
      toast.error('Failed to load variants');
    } finally {
      setIsLoadingVariants(false);
    }
  };

  const selectVariant = (variant: TripVariant) => {
    setTrip((prev) =>
      prev
        ? {
            ...prev,
            itinerary_days: variant.days,
            budget: variant.total_cost,
          }
        : null
    );
    setShowVariants(false);
    toast.success(`${variantDisplayNames[variant.name]} variant selected!`);
  };

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-4">
          <Skeleton className="h-10 w-3/4" />
          <Skeleton className="h-6 w-1/2" />
          <div className="mt-8 space-y-4">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-32 w-full rounded-2xl" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (!trip) {
    return (
      <div className="flex items-center justify-center min-h-[50vh]">
        <p className="text-slate-500">Trip not found</p>
      </div>
    );
  }

  const currencyCode = trip.currency_code ?? getCurrencyCode(trip.destination);
  const allLocations =
    trip.itinerary_days?.flatMap(
      (day) =>
        day.activities
          .filter((a) => a.location)
          .map((a) => ({
            ...a.location!,
            activity: a.title,
            day: day.day_number,
          })) || []
    ) || [];
  const mapCenter = allLocations.length > 0
    ? { lat: allLocations[0].lat, lng: allLocations[0].lng }
    : destinationLocation;
  const liveImportantPlaces = getImportantPlaces(nearbyPlaces, trip.destination);
  const itineraryPlaces = getImportantPlaces(
    trip.itinerary_days?.flatMap((day) => getItineraryPlaceCandidates(day.activities)) ?? [],
    trip.destination,
  );
  const isShowingItineraryPlaces = liveImportantPlaces.length === 0;
  const importantPlaces = isShowingItineraryPlaces ? itineraryPlaces : liveImportantPlaces;

  return (
    <div className="min-h-[calc(100vh-4rem)] bg-[#f5f8f7] px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
      {/* Header */}
      <motion.div
        className="mb-8"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
          <div>
            <div className="mb-2 flex items-center gap-2">
              <MapPin className="h-5 w-5 text-teal-700" />
              <h1 className="text-4xl font-bold tracking-tight text-slate-950">
                {trip.destination}
              </h1>
            </div>
            <div className="flex flex-wrap items-center gap-4 text-sm text-slate-600">
              <span className="flex items-center gap-1.5">
                <Calendar className="h-4 w-4 text-teal-500" />
                {formatDate(trip.start_date)} - {formatDate(trip.end_date)}
              </span>
              <span className="flex items-center gap-1.5">
                <DollarSign className="h-4 w-4 text-emerald-500" />
                {formatCurrency(trip.budget, currencyCode)}
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              onClick={handleCompareVariants}
              className="rounded-xl"
            >
              <GitCompare className="h-4 w-4 mr-2" />
              Compare budget styles
            </Button>
            <Button
              variant="outline"
              onClick={handleExportPDF}
              disabled={isExportingPDF}
              className="rounded-xl"
            >
              {isExportingPDF ? (
                <Spinner className="mr-2 h-4 w-4" />
              ) : (
                <Download className="mr-2 h-4 w-4" />
              )}
              {isExportingPDF ? 'Preparing PDF...' : 'Download PDF'}
            </Button>
            <Button
              variant="outline"
              onClick={() => setIsShareOpen(true)}
              className="rounded-xl"
            >
              <Share2 className="h-4 w-4 mr-2" />
              Share
            </Button>
            <Button
              onClick={() => setShowChat(!showChat)}
              className={`rounded-xl ${
                showChat
                  ? 'bg-gradient-to-r from-teal-500 to-cyan-600 text-white'
                  : ''
              }`}
            >
              <MessageSquare className="h-4 w-4 mr-2" />
              Refine
            </Button>
          </div>
        </div>
      </motion.div>

      <ShareTripDialog
        tripId={trip.id}
        destination={trip.destination}
        startDate={trip.start_date}
        endDate={trip.end_date}
        isOpen={isShareOpen}
        onOpenChange={setIsShareOpen}
      />

      {isOfflineCopy && (
        <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Offline copy · live booking, route, and nearby-place data are unavailable until you reconnect.
        </div>
      )}
      {!isOfflineCopy && offlineCopySaved && (
        <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          This itinerary is saved on this device for offline access. Live maps and travel tools still need an internet connection.
        </div>
      )}

      <section className="mb-8" aria-labelledby="important-places-heading">
        <div className="mb-3">
          <h2 id="important-places-heading" className="text-xl font-bold text-slate-950">
            Important Places to Visit
          </h2>
          <p className="text-sm text-slate-600">
            {importantPlaces.some((place) => place.source === "TravelMind curated coordinates")
              ? `Exact coordinates · OpenStreetMap and curated ${trip.destination} landmarks`
              : "Nearby mapped landmarks with exact coordinates · OpenStreetMap"}
          </p>
        </div>
        {importantPlaces.length > 0 ? (
          <>
            {isShowingItineraryPlaces && (
              <p className="mb-3 text-sm text-slate-600">
                Showing verified places from your itinerary
                {nearbyPlacesLoading ? " while nearby landmarks load." : "."}
              </p>
            )}
            {nearbyPlacesError && (
              <div className="mb-3">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => retryNearbyPlaces?.()}
                  disabled={nearbyPlacesLoading}
                >
                  {nearbyPlacesLoading ? "Refreshing…" : "Refresh nearby places"}
                </Button>
              </div>
            )}
            {importantPlaces.some((place) => place.source === "TravelMind curated coordinates") && (
              <p className="mb-3 text-sm text-slate-600">
                {trip.destination} includes curated landmarks and exact map coordinates.
              </p>
            )}
          <ul className="space-y-3">
            {importantPlaces.map((activity) => {
              const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${activity.lat},${activity.lon}`)}`;
              return (
                <li key={activity.id ?? `${activity.name}-${activity.lat}-${activity.lon}`} className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 py-3 text-sm">
                  <div>
                    <p className="font-semibold text-slate-900">{activity.name}</p>
                    {activity.address && (
                      <p className="text-slate-600">{activity.address}</p>
                    )}
                    <p className="text-slate-600">
                      {activity.category}
                      {Number.isFinite(activity.distance_meters) &&
                        ` · ${(activity.distance_meters! / 1000).toFixed(1)} km away`}
                    </p>
                    <p className="font-mono text-xs text-slate-600">
                      {activity.lat.toFixed(6)}, {activity.lon.toFixed(6)}
                    </p>
                  </div>
                  <a href={mapsUrl} target="_blank" rel="noreferrer" className="font-medium text-teal-700 hover:underline">
                    Open exact location in Google Maps
                  </a>
                </li>
              );
            })}
          </ul>
          </>
        ) : nearbyPlacesLoading ? (
          <p className="text-sm text-slate-500">Finding mapped places…</p>
        ) : nearbyPlacesError ? (
          <div>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => retryNearbyPlaces?.()}
              disabled={nearbyPlacesLoading}
            >
              Show important places
            </Button>
          </div>
        ) : (
          <p className="text-sm text-slate-500">
            No mapped sightseeing landmarks with exact coordinates were found for this destination.
          </p>
        )}
      </section>

      <div className="mb-6 space-y-6">
        <TripReadinessCard
          trip={trip}
          reminderSet={reminderSet}
          weatherAlerts={weatherReadinessAlerts}
        />
        {user?.id && (
          <TripTravelOrganizer tripId={String(trip.id)} userId={user.id} />
        )}
        {user?.id && (
          <TripJournal
            tripId={trip.id}
            userId={user.id}
            days={trip.itinerary_days ?? []}
          />
        )}
        <div className="mb-6" id="trip-calendar-actions">
          <TripCalendarActions
            trip={trip}
            weatherAlerts={weatherReadinessAlerts}
            onReminderChange={setReminderSet}
          />
        </div>
        <BudgetOptimizerCard tripId={trip.id} />
        <PackingAssistantPanel tripId={trip.id} />
        <div id="trip-weather-safety">
          <RiskAnalysisCard
            tripId={trip.id}
            onReadinessChange={setWeatherReadinessAlerts}
          />
        </div>
        <CollaborationPanel
          tripId={trip.id}
          tripBudget={trip.budget}
          currencyCode={currencyCode}
          days={trip.itinerary_days ?? []}
        />
        <div id="trip-tools">
          <TripTools
            tripId={trip.id}
            defaultTravelDate={trip.start_date}
            onLocalActivitiesChange={handleLocalActivitiesChange}
          />
        </div>
        {trip.destination.toLocaleLowerCase().includes('madurai') && (
          <MaduraiSightseeingGuide />
        )}
        <MoodBoard tripId={trip.id} />
        <div className="flex gap-3 flex-wrap">
          <Link
            to={`/trip/${trip.id}/packing-assistant`}
            className="rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm font-semibold text-teal-700 transition hover:bg-teal-100"
          >
            Explore full packing assistant
          </Link>
        </div>
      </div>

      {/* View Toggle */}
      <div className="flex items-center gap-2 mb-6">
        <Button
          variant={viewMode === 'cards' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setViewMode('cards')}
              aria-pressed={viewMode === 'cards'}
              className={`rounded-lg ${
            viewMode === 'cards'
              ? 'bg-slate-950 text-white hover:bg-teal-700'
              : ''
          }`}
        >
          <LayoutGrid className="h-4 w-4 mr-2" />
          Cards
        </Button>
        <Button
          variant={viewMode === 'map' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setViewMode('map')}
              aria-pressed={viewMode === 'map'}
              className={`rounded-lg ${
            viewMode === 'map'
              ? 'bg-slate-950 text-white hover:bg-teal-700'
              : ''
          }`}
        >
          <Map className="h-4 w-4 mr-2" />
          Map
        </Button>
      </div>

      {/* Content */}
      <AnimatePresence mode="wait">
        {viewMode === 'cards' ? (
          <motion.div
            key="cards"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="space-y-4"
          >
            {trip.itinerary_days?.map((day, index) => (
              <DayCard
                key={`${day.day_number}-${index}`}
                day={day}
                tripId={trip.id}
                index={index}
                travelers={trip.travelers}
                currencyCode={currencyCode}
                isExpanded={expandedDays.has(index)}
                onToggle={() => toggleDay(index)}
                budgetAllocation={allocateTripBudget(
                  trip.budget,
                  trip.itinerary_days?.length ?? 1,
                  day.day_number
                )}
              />
            ))}
          </motion.div>
        ) : (
          <motion.div
            key="map"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="rounded-2xl overflow-hidden border border-slate-200 shadow-lg"
          >
            {!mapCenter ? (
              <div className="flex min-h-[360px] items-center justify-center bg-white p-8 text-center">
                <div>
                  {isLoadingDestinationLocation ? (
                    <Spinner className="mx-auto mb-3" />
                  ) : (
                    <Map className="mx-auto mb-3 h-10 w-10 text-slate-300" />
                  )}
                  <p className="font-semibold text-slate-800">
                    {isLoadingDestinationLocation
                      ? `Loading the ${trip.destination} map...`
                      : destinationLocationError || `Map unavailable for ${trip.destination}.`}
                  </p>
                  <p className="mt-1 text-sm text-slate-500">
                    Mapped itinerary stops will appear here when available.
                  </p>
                </div>
              </div>
            ) : <MapContainer
              key={`${trip.id}-${mapCenter.lat}-${mapCenter.lng}`}
              center={[mapCenter.lat, mapCenter.lng]}
              zoom={13}
              style={{ height: '500px', width: '100%' }}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {allLocations.map((loc, i) => (
                <Marker key={i} position={[loc.lat, loc.lng]}>
                  <Popup>
                    <div className="p-2">
                      <p className="font-semibold">{loc.activity}</p>
                      <p className="text-sm text-slate-600">
                        Day {loc.day}
                      </p>
                    </div>
                  </Popup>
                </Marker>
              ))}
              {allLocations.length === 0 && destinationLocation && (
                <Marker position={[destinationLocation.lat, destinationLocation.lng]}>
                  <Popup>
                    <div className="p-2">
                      <p className="font-semibold">{destinationLocation.name}</p>
                      <p className="text-sm text-slate-600">Trip destination</p>
                    </div>
                  </Popup>
                </Marker>
              )}
              {allLocations.length > 1 && (
                <Polyline
                  positions={allLocations.map((loc) => [loc.lat, loc.lng])}
                  color="#0d9488"
                  weight={3}
                  opacity={0.6}
                />
              )}
            </MapContainer>}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Chat Panel */}
      <AnimatePresence>
        {showChat && (
          <motion.div
            initial={{ opacity: 0, y: 50, height: 0 }}
            animate={{ opacity: 1, y: 0, height: 'auto' }}
            exit={{ opacity: 0, y: 50, height: 0 }}
            className="fixed bottom-4 right-4 w-full max-w-md bg-white rounded-2xl shadow-2xl border border-slate-200 overflow-hidden z-50"
          >
            {/* Chat Header */}
            <div className="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-teal-500 to-cyan-600">
              <div className="flex items-center gap-2 text-white">
                <Sparkles className="h-5 w-5" />
                <span className="font-semibold">AI Travel Assistant</span>
              </div>
              <button
                type="button"
                aria-label="Close travel assistant"
                onClick={() => setShowChat(false)}
                className="text-white/80 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Chat Messages */}
            <div className="h-80 overflow-y-auto p-4 space-y-4">
              {chatHistory.length === 0 && (
                <div className="text-center text-slate-500 py-8">
                  <Sparkles className="h-10 w-10 mx-auto mb-3 text-teal-300" />
                  <p className="font-medium mb-1">
                    Ask me to refine your trip!
                  </p>
                  <p className="text-sm">
                    Try: &quot;Add more food stops&quot; or &quot;Make Day 2 more
                    relaxed&quot;
                  </p>
                </div>
              )}
              {chatHistory.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex ${
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  }`}
                >
                  <div
                    className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                      msg.role === 'user'
                        ? 'bg-teal-500 text-white rounded-br-md'
                        : 'bg-slate-100 text-slate-800 rounded-bl-md'
                    }`}
                  >
                    <p className="text-sm">{msg.content}</p>
                  </div>
                </div>
              ))}
              {isRefining && (
                <div className="flex justify-start">
                  <div className="bg-slate-100 rounded-2xl rounded-bl-md px-4 py-3">
                    <div className="flex items-center gap-2">
                      <Spinner className="h-4 w-4 text-teal-600" />
                      <span className="text-sm text-slate-600">
                        Updating your itinerary...
                      </span>
                    </div>
                  </div>
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            {/* Chat Input */}
            <div className="p-3 border-t border-slate-100">
              <div className="flex gap-2">
                <Input
                  placeholder="Ask to refine your trip..."
                  value={chatMessage}
                  onChange={(e) => setChatMessage(e.target.value)}
                  onKeyDown={(e) =>
                    e.key === 'Enter' && handleSendMessage()
                  }
                  className="rounded-xl border-slate-200 focus:border-teal-500"
                />
                <Button
                  aria-label="Send refinement request"
                  onClick={handleSendMessage}
                  disabled={!chatMessage.trim() || isRefining}
                  className="bg-gradient-to-r from-teal-500 to-cyan-600 rounded-xl px-4"
                >
                  <Send className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Variants Modal */}
      <AnimatePresence>
        {showVariants && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
            onClick={() => setShowVariants(false)}
          >
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              className="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[80vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="p-6 border-b border-slate-100 flex items-center justify-between">
                <div>
                  <h2 className="text-2xl font-bold text-slate-900">
                    Compare Economy / Balanced / Premium
                  </h2>
                  <p className="text-slate-600 mt-1">
                    Choose the itinerary that fits your style best
                  </p>
                </div>
                <button
                  type="button"
                  aria-label="Close variant comparison"
                  onClick={() => setShowVariants(false)}
                  className="p-2 rounded-lg hover:bg-slate-100"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <div className="p-6">
                {isLoadingVariants ? (
                  <div className="flex items-center justify-center py-12">
                    <Spinner className="h-8 w-8 text-teal-600" />
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {variants.map((variant, idx) => (
                      <motion.div
                        key={variant.id}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: idx * 0.1 }}
                        className="border-2 border-slate-200 rounded-2xl p-6 hover:border-teal-300 transition-colors"
                      >
                        <div className="text-center mb-4">
                          <h3 className="text-xl font-bold text-slate-900">
                            {variantDisplayNames[variant.name]}
                          </h3>
                          <p className="text-3xl font-bold text-teal-600 mt-2">
                            {formatCurrency(variant.total_cost, currencyCode)}
                          </p>
                          <p className="text-sm text-slate-500">total est.</p>
                        </div>

                        <ul className="space-y-2 mb-6">
                          {variant.highlights.map((h, i) => (
                            <li
                              key={i}
                              className="flex items-center gap-2 text-sm text-slate-600"
                            >
                              <Check className="h-4 w-4 text-teal-500 flex-shrink-0" />
                              {h}
                            </li>
                          ))}
                        </ul>

                        <Button
                          onClick={() => selectVariant(variant)}
                          className="w-full bg-gradient-to-r from-teal-500 to-cyan-600 rounded-xl"
                        >
                          Choose This
                        </Button>
                      </motion.div>
                    ))}
                  </div>
                )}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
      </div>
    </div>
  );
}

/* ==================== DayCard Component ==================== */
function DayCard({
  day,
  tripId,
  index,
  travelers,
  currencyCode,
  isExpanded,
  onToggle,
  budgetAllocation,
}: {
  day: DayItinerary;
  tripId: string | number;
  index: number;
  travelers: number;
  currencyCode: string;
  isExpanded: boolean;
  onToggle: () => void;
  budgetAllocation: DayBudgetAllocation;
}) {
  const dayActivityEstimate = day.activities.reduce(
    (total, activity) => total + getActivityCostEstimate(activity, travelers, currencyCode).amount,
    0,
  );

  return (
    <motion.div
      className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-sm hover:shadow-md transition-shadow"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
    >
      {/* Day Header */}
      <button
        type="button"
        aria-expanded={isExpanded}
        aria-label={`${isExpanded ? 'Collapse' : 'Expand'} day ${day.day_number}: ${day.title}`}
        onClick={onToggle}
        className="w-full flex items-center justify-between p-5 hover:bg-slate-50 transition-colors"
      >
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-gradient-to-br from-teal-500 to-cyan-600 text-white font-bold text-sm shadow-md">
            {day.day_number}
          </div>
          <div className="text-left">
            <h3 className="font-semibold text-slate-900">{day.title}</h3>
            <div className="flex items-center gap-3 text-sm text-slate-500 mt-0.5">
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                {day.activities.length} activities
              </span>
              <span className="flex items-center gap-1">
                <DollarSign className="h-3.5 w-3.5" />
                {`Activity fee estimate ${formatCurrency(dayActivityEstimate, currencyCode)}`}
              </span>
            </div>
          </div>
        </div>
        {isExpanded ? (
          <ChevronUp className="h-5 w-5 text-slate-400" />
        ) : (
          <ChevronDown className="h-5 w-5 text-slate-400" />
        )}
      </button>

      {/* Expanded Content */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-5 pb-5">
              <div className="mb-4 rounded-xl border border-teal-100 bg-teal-50/70 p-3 text-xs text-slate-700">
                <p className="font-semibold text-teal-900">
                  Day budget plan: {formatCurrency(budgetAllocation.total, currencyCode)}
                </p>
                <p className="mt-1">
                  Transport {formatCurrency(budgetAllocation.transport, currencyCode)} · Stay {formatCurrency(budgetAllocation.accommodation, currencyCode)} · Meals {formatCurrency(budgetAllocation.meals, currencyCode)} · Activities {formatCurrency(budgetAllocation.activities, currencyCode)} · Buffer {formatCurrency(budgetAllocation.buffer, currencyCode)}
                </p>
                <p className="mt-1 text-slate-500">
                  Suggested split of your trip budget; activity prices are planning estimates, not live quotes.
                </p>
              </div>
              <div className="mb-4 flex items-center justify-end">
                <DayFeedback tripId={Number(tripId)} dayId={Number(day.id ?? day.day_number)} />
              </div>
              {/* Activities */}
              <div className="space-y-3">
                {day.activities.map((activity, i) => {
                  const Icon = activityIcons[activity.type] || CircleDot;
                  const activityEstimate = getActivityCostEstimate(activity, travelers, currencyCode);
                  return (
                    <motion.div
                      key={activity.id}
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.05 }}
                      className={`flex gap-4 p-4 rounded-xl border ${activityColors[activity.type] || 'bg-slate-50 border-slate-200'}`}
                    >
                      <div className="flex-shrink-0">
                        <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-white/80 shadow-sm">
                          <Icon className="h-5 w-5" />
                        </div>
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-sm">
                              {activity.time} — {activity.title}
                            </p>
                            <p className="text-sm mt-1 opacity-80 leading-relaxed">
                              {activity.description}
                            </p>
                          </div>
                          <span className="flex-shrink-0 text-sm font-semibold">
                            {`Approx. ${formatCurrency(activityEstimate.amount, currencyCode)}`}
                          </span>
                        </div>
                        <div className="flex items-center gap-3 mt-2 text-xs opacity-70">
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {activity.duration}
                          </span>
                          {activity.location && (
                            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                              <a
                                href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${activity.location.lat},${activity.location.lng}`)}`}
                                target="_blank"
                                rel="noreferrer"
                                aria-label={`Open ${activity.location.name} in Google Maps`}
                                className="flex items-center gap-1 hover:underline"
                              >
                                <MapPin className="h-3 w-3" />
                                {activity.location.name}
                              </a>
                              {activity.location.map_url && (
                                <a href={activity.location.map_url} target="_blank" rel="noreferrer" className="hover:underline">
                                  OpenStreetMap listing
                                </a>
                              )}
                            </div>
                          )}
                        </div>
                        {activity.location ? (
                          <p className="mt-1 text-xs opacity-70">
                            {[activity.location.category, activity.location.cuisine, activity.location.address].filter(Boolean).join(" · ")}
                            {activity.location.opening_hours
                              ? ` · Hours listed: ${activity.location.opening_hours}`
                              : " · Hours not listed"}
                            {activity.location.charge
                              ? ` · Listed charge: ${activity.location.charge}`
                              : activity.location.fee === "no"
                                ? " · Listed as no fee"
                                : activity.location.fee === "yes"
                                  ? " · Fee applies; amount not listed"
                                  : activity.location.fee
                                    ? ` · Listed fee: ${activity.location.fee}`
                                    : " · Fee not listed"}
                            {activity.location.source ? ` · Source: ${activity.location.source}` : ""}
                            {activity.location.checked_at
                              ? ` · Listing checked: ${formatDateTime(activity.location.checked_at)}`
                              : ""}
                          </p>
                        ) : null}
                        <p className="mt-1 text-xs opacity-70">
                          {activityEstimate.note}
                        </p>
                      </div>
                    </motion.div>
                  );
                })}
              </div>

              {/* Meals */}
              {day.meal_suggestions && (
                <div className="mt-4 p-4 bg-amber-50 rounded-xl border border-amber-100">
                  <h4 className="font-semibold text-amber-800 mb-2 flex items-center gap-2">
                    <Utensils className="h-4 w-4" />
                    Meal Suggestions
                  </h4>
                  <div className="space-y-3 text-sm text-amber-700">
                    {(["breakfast", "lunch", "dinner"] as const).map((meal) => {
                      const location = day.meal_suggestions[`${meal}_location`];
                      const suggestion = day.meal_suggestions[meal];
                      const label = meal[0].toUpperCase() + meal.slice(1);
                      if (!suggestion) return null;

                      return (
                        <div key={meal}>
                          <p>
                            <span className="font-medium">{label}:</span> {suggestion}
                          </p>
                          {location ? (
                            <div className="ml-4 mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs">
                              <a
                                href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${location.lat},${location.lng}`)}`}
                                target="_blank"
                                rel="noreferrer"
                                className="font-medium hover:underline"
                              >
                                {location.name} · Open in Maps
                              </a>
                              {location.map_url && (
                                <a href={location.map_url} target="_blank" rel="noreferrer" className="hover:underline">
                                  OpenStreetMap listing
                                </a>
                              )}
                              {location.address && <span>{location.address}</span>}
                              {location.cuisine && <span>Cuisine: {location.cuisine}</span>}
                              {location.opening_hours && <span>Listed hours: {location.opening_hours}</span>}
                              {location.checked_at && (
                                <span>Listing checked: {formatDateTime(location.checked_at)}</span>
                              )}
                            </div>
                          ) : null}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
