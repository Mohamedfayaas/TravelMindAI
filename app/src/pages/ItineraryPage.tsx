import { useState, useEffect, useRef } from 'react';
import { Link, useParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { tripsAPI } from '@/services/api';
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
import { CollaborationPanel } from '@/components/CollaborationPanel';
import { DayFeedback } from '@/components/DayFeedback';
import { TripTools } from '@/components/TripTools';
import { MoodBoard } from '@/components/MoodBoard';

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
  const [trip, setTrip] = useState<Trip | null>(null);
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
  const [isShareOpen, setIsShareOpen] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!id) return;
    let isActive = true;
    void tripsAPI
      .getTrip(id)
      .then((data) => {
        if (!isActive) return;
        setTrip(data);
        if (data.itinerary_days) {
          setExpandedDays(new Set(data.itinerary_days.map((_, i) => i)));
        }
      })
      .catch(() => {
        if (isActive) toast.error('Failed to load trip');
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });

    return () => {
      isActive = false;
    };
  }, [id]);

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
    try {
      const blob = await tripsAPI.exportPDF(trip.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `trip-${trip.destination}.pdf`;
      a.click();
      toast.success('PDF downloaded!');
    } catch {
      toast.error('Failed to export PDF');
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
    toast.success(`${variant.name} variant selected!`);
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
                {new Date(trip.start_date).toLocaleDateString()} -{' '}
                {new Date(trip.end_date).toLocaleDateString()}
              </span>
              <span className="flex items-center gap-1.5">
                <DollarSign className="h-4 w-4 text-emerald-500" />
                ₹{trip.budget.toLocaleString()}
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
              Compare
            </Button>
            <Button
              variant="outline"
              onClick={handleExportPDF}
              className="rounded-xl"
            >
              <Download className="h-4 w-4 mr-2" />
              PDF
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
        isOpen={isShareOpen}
        onOpenChange={setIsShareOpen}
      />

      <div className="mb-6 space-y-6">
        <BudgetOptimizerCard tripId={trip.id} />
        <PackingAssistantPanel tripId={trip.id} />
        <RiskAnalysisCard tripId={trip.id} />
        <CollaborationPanel tripId={trip.id} />
        <TripTools tripId={trip.id} />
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
                isExpanded={expandedDays.has(index)}
                onToggle={() => toggleDay(index)}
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
            {allLocations.length === 0 ? (
              <div className="flex min-h-[360px] items-center justify-center bg-white p-8 text-center">
                <div>
                  <Map className="mx-auto mb-3 h-10 w-10 text-slate-300" />
                  <p className="font-semibold text-slate-800">No mapped stops yet</p>
                  <p className="mt-1 text-sm text-slate-500">Locations will appear here when your itinerary includes them.</p>
                </div>
              </div>
            ) : <MapContainer
              center={
                allLocations.length > 0
                  ? [allLocations[0].lat, allLocations[0].lng]
                  : [40.7128, -74.006]
              }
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
                    Compare Variants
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
                            {variant.name}
                          </h3>
                          <p className="text-3xl font-bold text-teal-600 mt-2">
                            ₹{variant.total_cost.toLocaleString()}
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
  isExpanded,
  onToggle,
}: {
  day: DayItinerary;
  tripId: string | number;
  index: number;
  isExpanded: boolean;
  onToggle: () => void;
}) {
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
                ₹{day.estimated_cost}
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
              <div className="mb-4 flex items-center justify-end">
                <DayFeedback tripId={Number(tripId)} dayId={Number(day.id ?? day.day_number)} />
              </div>
              {/* Activities */}
              <div className="space-y-3">
                {day.activities.map((activity, i) => {
                  const Icon = activityIcons[activity.type] || CircleDot;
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
                            ₹{activity.cost}
                          </span>
                        </div>
                        <div className="flex items-center gap-3 mt-2 text-xs opacity-70">
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {activity.duration}
                          </span>
                          {activity.location && (
                            <span className="flex items-center gap-1">
                              <MapPin className="h-3 w-3" />
                              {activity.location.name}
                            </span>
                          )}
                        </div>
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
                  <div className="space-y-1 text-sm text-amber-700">
                    {day.meal_suggestions.breakfast && (
                      <p>
                        <span className="font-medium">Breakfast:</span>{' '}
                        {day.meal_suggestions.breakfast}
                      </p>
                    )}
                    {day.meal_suggestions.lunch && (
                      <p>
                        <span className="font-medium">Lunch:</span>{' '}
                        {day.meal_suggestions.lunch}
                      </p>
                    )}
                    {day.meal_suggestions.dinner && (
                      <p>
                        <span className="font-medium">Dinner:</span>{' '}
                        {day.meal_suggestions.dinner}
                      </p>
                    )}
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
