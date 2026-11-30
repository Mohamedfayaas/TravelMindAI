import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { realtimeAPI, tripsAPI } from '@/services/api';
import { useTripStream } from '@/hooks/use-trip-stream';
import type { TripFormData } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import WeatherCard from '@/components/realtime/WeatherCard';
import AQICard from '@/components/realtime/AQICard';
import ForecastCard from '@/components/realtime/ForecastCard';
import InteractiveMapPanel from '@/components/realtime/InteractiveMapPanel';
import {
  Compass,
  MapPin,
  Calendar,
  Users,
  DollarSign,
  Sparkles,
  AlertCircle,
  RotateCcw,
  Palmtree,
  Camera,
  Utensils,
  Tent,
  ShoppingBag,
  Moon,
  TreePine,
  X,
  Check,
  Shuffle,
  Loader2,
} from 'lucide-react';
import { VoiceControl } from '@/components/VoiceControl';
import toast from 'react-hot-toast';

const interests = [
  { id: 'Adventure', label: 'Adventure', icon: Tent },
  { id: 'Food', label: 'Food', icon: Utensils },
  { id: 'Culture', label: 'Culture', icon: Camera },
  { id: 'Relaxation', label: 'Relaxation', icon: Palmtree },
  { id: 'Nightlife', label: 'Nightlife', icon: Moon },
  { id: 'Nature', label: 'Nature', icon: TreePine },
  { id: 'Shopping', label: 'Shopping', icon: ShoppingBag },
];

const travelVibes = [
  { label: 'Foodie escape', interests: ['Food', 'Culture'] },
  { label: 'Wild adventure', interests: ['Adventure', 'Nature'] },
  { label: 'Slow & serene', interests: ['Relaxation', 'Nature'] },
  { label: 'Culture seeker', interests: ['Culture', 'Food', 'Shopping'] },
];

export default function TripPlannerPage() {
  const navigate = useNavigate();
  const today = new Date().toISOString().split('T')[0];
  const [formData, setFormData] = useState<TripFormData>({
    destination: '',
    start_date: '',
    end_date: '',
    budget: 1000,
    interests: [],
    travelers: 2,
  });
  const [errors, setErrors] = useState<Partial<Record<keyof TripFormData, string>>>({});
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);
  const [locationSuggestions, setLocationSuggestions] = useState<any[]>([]);
  const [isSearchingLocations, setIsSearchingLocations] = useState(false);
  const [selectedLocation, setSelectedLocation] = useState<{ lat: number; lon: number; name?: string } | null>(null);
  const [realtimeData, setRealtimeData] = useState<{ weather: any; aqi: any; forecast: any } | null>(null);
  const [isSurprising, setIsSurprising] = useState(false);
  const [surpriseReason, setSurpriseReason] = useState('');
  const {
    days: streamedDays,
    status: streamStatus,
    startGeneration: startStreamGeneration,
  } = useTripStream();

  useEffect(() => {
    if (streamStatus.isComplete && streamStatus.tripId) {
      if (streamStatus.fallbackNotice) {
        toast(streamStatus.fallbackNotice);
      } else {
        toast.success('Your itinerary is ready!');
      }
      navigate(`/trip/${streamStatus.tripId}`);
    }

    if (streamStatus.isError) {
      setIsGenerating(false);
      setGenerationError(streamStatus.errorMessage || 'Failed to generate itinerary. Please try again.');
      toast.error('Generation failed');
    }
  }, [navigate, streamStatus.isComplete, streamStatus.isError, streamStatus.errorMessage, streamStatus.fallbackNotice, streamStatus.tripId]);

  useEffect(() => {
    const query = formData.destination.trim();
    if (query.length < 3 || selectedLocation?.name === query) {
      setLocationSuggestions([]);
      return;
    }

    const timer = window.setTimeout(async () => {
      setIsSearchingLocations(true);
      try {
        const result = await realtimeAPI.geocode(query);
        const raw = result?.raw;
        const suggestions = Array.isArray(raw)
          ? raw.map((item: any) => ({
              name: item.display_name,
              lat: Number(item.lat),
              lon: Number(item.lon),
            }))
          : (raw?.results ?? []).map((item: any) => ({
              name: item.formatted_address,
              lat: Number(item.geometry?.location?.lat),
              lon: Number(item.geometry?.location?.lng),
            }));
        setLocationSuggestions(suggestions.filter((item: any) => item.name && Number.isFinite(item.lat) && Number.isFinite(item.lon)).slice(0, 5));
      } catch {
        setLocationSuggestions([]);
      } finally {
        setIsSearchingLocations(false);
      }
    }, 350);

    return () => window.clearTimeout(timer);
  }, [formData.destination, selectedLocation]);

  const selectLocation = async (location: { lat: number; lon: number; name?: string }) => {
    const destination = location.name || `${location.lat.toFixed(4)}, ${location.lon.toFixed(4)}`;
    setFormData((prev) => ({ ...prev, destination }));
    setSelectedLocation(location);
    setLocationSuggestions([]);
    setRealtimeData(null);
    try {
      const [weather, aqi, forecast] = await Promise.all([
        realtimeAPI.getWeather(location.lat, location.lon),
        realtimeAPI.getAirQuality(location.lat, location.lon),
        realtimeAPI.getForecast(location.lat, location.lon, 5),
      ]);
      setRealtimeData({ weather, aqi, forecast });
    } catch {
      toast.error('Live conditions are unavailable for this location');
    }
  };

  const validate = () => {
    const newErrors: typeof errors = {};
    if (!formData.destination) newErrors.destination = 'Destination is required';
    if (!formData.start_date) newErrors.start_date = 'Start date is required';
    if (!formData.end_date) newErrors.end_date = 'End date is required';
    if (formData.start_date && formData.end_date) {
      if (new Date(formData.end_date) <= new Date(formData.start_date)) {
        newErrors.end_date = 'End date must be after start date';
      }
    }
    if (formData.interests.length === 0) {
      newErrors.interests = 'Select at least one interest';
    }
    if (formData.travelers < 1) newErrors.travelers = 'At least 1 traveler required';
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const toggleInterest = (interest: string) => {
    setFormData((prev) => ({
      ...prev,
      interests: prev.interests.includes(interest)
        ? prev.interests.filter((i) => i !== interest)
        : [...prev.interests, interest],
    }));
    if (errors.interests) {
      setErrors((prev) => ({ ...prev, interests: undefined }));
    }
  };

  const applyTravelVibe = (vibeInterests: string[]) => {
    setFormData((prev) => ({ ...prev, interests: vibeInterests }));
    setErrors((prev) => ({ ...prev, interests: undefined }));
  };

  const handleSurpriseDestination = async () => {
    setIsSurprising(true);
    setSurpriseReason('');
    try {
      const suggestion = await tripsAPI.surpriseDestination({
        budget: formData.budget,
        start_date: formData.start_date || undefined,
        end_date: formData.end_date || undefined,
        interests: formData.interests,
      });
      setFormData((prev) => ({ ...prev, destination: suggestion.destination }));
      setSelectedLocation(null);
      setRealtimeData(null);
      setSurpriseReason(suggestion.reason || 'Picked to match your travel style.');
      setErrors((prev) => ({ ...prev, destination: undefined }));
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Could not find a destination right now.';
      toast.error(message);
    } finally {
      setIsSurprising(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerationError(null);
    if (!validate()) return;

    setIsGenerating(true);
    try {
      await startStreamGeneration(formData);
    } catch (error: unknown) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : 'Failed to generate itinerary. Please try again.';
      setGenerationError(errorMessage || 'Failed to generate itinerary. Please try again.');
      toast.error('Generation failed');
    }
  };

  // Loading state while generating
  if (isGenerating) {
    return (
      <div className="min-h-[calc(100vh-4rem)] flex items-center justify-center bg-gradient-to-br from-teal-50 to-cyan-50">
        <motion.div
          className="text-center max-w-md px-4"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
        >
          <div className="relative mb-8">
            <motion.div
              className="w-24 h-24 mx-auto rounded-3xl bg-gradient-to-br from-teal-500 to-cyan-600 flex items-center justify-center shadow-2xl shadow-teal-500/30"
              animate={{
                rotate: [0, 10, -10, 0],
                scale: [1, 1.05, 1],
              }}
              transition={{
                duration: 3,
                repeat: Infinity,
                ease: 'easeInOut',
              }}
            >
              <Compass className="h-12 w-12 text-white" />
            </motion.div>
            <motion.div
              className="absolute -top-2 -right-2 w-8 h-8 rounded-full bg-amber-400 flex items-center justify-center"
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 2, repeat: Infinity }}
            >
              <Sparkles className="h-4 w-4 text-white" />
            </motion.div>
          </div>

          <motion.h2
            className="text-2xl font-bold text-slate-900 mb-3"
            animate={{ opacity: [0.7, 1, 0.7] }}
            transition={{ duration: 2, repeat: Infinity }}
          >
            Crafting Your Perfect Trip...
          </motion.h2>
          <p className="text-slate-600 mb-6">
            Our AI is researching the best activities, restaurants, and hidden
            gems for your{' '}
            <span className="font-semibold text-teal-700">
              {formData.destination}
            </span>{' '}
            adventure.
            {streamStatus.daysGenerated > 0 && (
              <span className="mt-2 block text-teal-700">
                {streamStatus.daysGenerated} day{streamStatus.daysGenerated === 1 ? '' : 's'} generated
              </span>
            )}
          </p>

          {/* Progress Steps */}
          <div className="space-y-3">
            {[
              'Analyzing your preferences...',
              'Discovering top attractions...',
              'Planning your daily schedule...',
              'Adding dining recommendations...',
            ].map((step, i) => (
              <motion.div
                key={step}
                className="flex items-center gap-3 px-4 py-3 rounded-xl bg-white/70 backdrop-blur-sm"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.8 }}
              >
                <motion.div
                  className="w-6 h-6 rounded-full bg-teal-500 flex items-center justify-center"
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: i * 0.8 + 0.3, type: 'spring' }}
                >
                  <Check className="h-3.5 w-3.5 text-white" />
                </motion.div>
                <span className="text-sm text-slate-700">{step}</span>
              </motion.div>
            ))}
          </div>

          {streamedDays.length > 0 && (
            <div className="mt-6 grid gap-3 text-left sm:grid-cols-2">
              {streamedDays.slice(-4).map((streamedDay) => (
                <motion.div
                  key={streamedDay.day_number}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="rounded-xl border border-teal-100 bg-white p-4 shadow-sm"
                >
                  <p className="text-sm font-semibold text-slate-900">
                    Day {streamedDay.day_number}: {streamedDay.day.title}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {streamedDay.day.activities.length} activities
                    {streamedDay.day.location?.name ? ` - ${streamedDay.day.location.name}` : ''}
                  </p>
                </motion.div>
              ))}
            </div>
          )}

          <p className="text-xs text-slate-400 mt-6">
            This usually takes 5-15 seconds
          </p>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-[calc(100vh-4rem)] bg-[#f5f8f7] px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl">
      {/* Header */}
      <motion.div
        className="text-center mb-10"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="mb-4 inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-950 shadow-lg shadow-slate-900/20">
          <Sparkles className="h-7 w-7 text-white" />
        </div>
        <h1 className="mb-2 text-4xl font-bold tracking-tight text-slate-950">
          Plan Your Trip
        </h1>
        <p className="text-slate-600">
          A few thoughtful details are all it takes to shape a trip around you.
        </p>
      </motion.div>

      {/* Error State */}
      <AnimatePresence>
        {generationError && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mb-6 p-4 rounded-xl bg-red-50 border border-red-200 flex items-start gap-3"
          >
            <AlertCircle className="h-5 w-5 text-red-500 mt-0.5 flex-shrink-0" />
            <div className="flex-1">
              <p className="text-red-800 font-medium">{generationError}</p>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setGenerationError(null)}
                className="mt-2 rounded-lg"
              >
                <RotateCcw className="h-4 w-4 mr-2" />
                Try Again
              </Button>
            </div>
            <button
              onClick={() => setGenerationError(null)}
              className="text-red-400 hover:text-red-600"
            >
              <X className="h-5 w-5" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Form */}
      <motion.form
        onSubmit={handleSubmit}
        className="space-y-8 rounded-3xl border border-slate-200/80 bg-white p-6 shadow-xl shadow-slate-200/50 sm:p-10"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        {/* Destination */}
        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Label htmlFor="destination" className="text-slate-700 font-semibold text-base">
              Where do you want to go?
            </Label>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleSurpriseDestination}
              disabled={isSurprising}
              className="rounded-full border-teal-200 text-teal-700 hover:bg-teal-50"
            >
              {isSurprising ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <Shuffle className="mr-2 h-4 w-4" />
              )}
              Surprise me
            </Button>
          </div>
          <div className="relative">
            <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-teal-500" />
            <Input
              id="destination"
              placeholder="e.g., Tokyo, Paris, Bali..."
              value={formData.destination}
              onChange={(e) => {
                setFormData((prev) => ({ ...prev, destination: e.target.value }));
                setSelectedLocation(null);
                setRealtimeData(null);
                if (errors.destination) setErrors((prev) => ({ ...prev, destination: undefined }));
              }}
              className={`pl-11 h-14 rounded-xl text-lg border-slate-200 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20 ${
                errors.destination ? 'border-red-300' : ''
              }`}
            />
            {(isSearchingLocations || locationSuggestions.length > 0) && (
              <div className="absolute z-20 mt-2 w-full overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg">
                {isSearchingLocations ? (
                  <p className="px-4 py-3 text-sm text-slate-500">Finding places...</p>
                ) : (
                  locationSuggestions.map((location) => (
                    <button
                      key={`${location.lat}-${location.lon}`}
                      type="button"
                      onClick={() => selectLocation(location)}
                      className="flex w-full items-start gap-3 px-4 py-3 text-left text-sm text-slate-700 hover:bg-teal-50"
                    >
                      <MapPin className="mt-0.5 h-4 w-4 flex-shrink-0 text-teal-600" />
                      <span>{location.name}</span>
                    </button>
                  ))
                )}
              </div>
            )}
            <div className="mt-2">
              <VoiceControl
                onResult={(text) => {
                  setFormData((prev) => ({ ...prev, destination: text }));
                  setSelectedLocation(null);
                  setRealtimeData(null);
                  if (errors.destination) setErrors((prev) => ({ ...prev, destination: undefined }));
                }}
                speakText={formData.destination}
              />
            </div>
          </div>
          {errors.destination && (
            <p className="text-red-500 text-sm">{errors.destination}</p>
          )}
          {surpriseReason && (
            <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
              A little travel inspiration: {surpriseReason}
            </p>
          )}
          {realtimeData && selectedLocation && (
            <div className="space-y-3 rounded-2xl border border-teal-100 bg-teal-50/50 p-4">
              <div>
                <p className="text-sm font-semibold text-slate-800">Live conditions for {selectedLocation.name}</p>
                <p className="text-xs text-slate-500">Updated from the selected map location</p>
              </div>
              <div className="grid gap-3 md:grid-cols-3">
                <WeatherCard data={realtimeData.weather} />
                <AQICard data={realtimeData.aqi} />
                <ForecastCard data={realtimeData.forecast} />
              </div>
            </div>
          )}
          {selectedLocation && (
            <InteractiveMapPanel
              location={selectedLocation}
              onLocationChange={selectLocation}
            />
          )}
        </div>

        {/* Dates */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="start_date" className="text-slate-700 font-semibold">
              Start Date
            </Label>
            <div className="relative">
              <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-teal-500" />
              <Input
                id="start_date"
                type="date"
                min={today}
                value={formData.start_date}
                onChange={(e) => {
                  setFormData((prev) => ({ ...prev, start_date: e.target.value }));
                  if (errors.start_date) setErrors((prev) => ({ ...prev, start_date: undefined }));
                }}
                className={`pl-11 h-12 rounded-xl border-slate-200 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20 ${
                  errors.start_date ? 'border-red-300' : ''
                }`}
              />
            </div>
            {errors.start_date && (
              <p className="text-red-500 text-sm">{errors.start_date}</p>
            )}
          </div>
          <div className="space-y-2">
            <Label htmlFor="end_date" className="text-slate-700 font-semibold">
              End Date
            </Label>
            <div className="relative">
              <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-teal-500" />
              <Input
                id="end_date"
                type="date"
                min={formData.start_date || today}
                value={formData.end_date}
                onChange={(e) => {
                  setFormData((prev) => ({ ...prev, end_date: e.target.value }));
                  if (errors.end_date) setErrors((prev) => ({ ...prev, end_date: undefined }));
                }}
                className={`pl-11 h-12 rounded-xl border-slate-200 focus:border-teal-500 focus:ring-2 focus:ring-teal-500/20 ${
                  errors.end_date ? 'border-red-300' : ''
                }`}
              />
            </div>
            {errors.end_date && (
              <p className="text-red-500 text-sm">{errors.end_date}</p>
            )}
          </div>
        </div>

        {/* Budget */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <Label className="text-slate-700 font-semibold flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-teal-500" />
              Budget
            </Label>
            <span className="text-2xl font-bold text-teal-700">
              ₹{formData.budget.toLocaleString()}
            </span>
          </div>
          <Slider
            value={[formData.budget]}
            onValueChange={(value) =>
              setFormData((prev) => ({ ...prev, budget: value[0] }))
            }
            min={100}
            max={10000}
            step={100}
            className="py-2"
          />
          <div className="flex justify-between text-xs text-slate-400">
            <span>₹100</span>
            <span>₹5,000</span>
            <span>₹10,000</span>
          </div>
        </div>

        {/* Travelers */}
        <div className="space-y-2">
          <Label htmlFor="travelers" className="text-slate-700 font-semibold flex items-center gap-2">
            <Users className="h-5 w-5 text-teal-500" />
            Number of Travelers
          </Label>
          <div className="flex items-center gap-3">
            <Button
              type="button"
              variant="outline"
              aria-label="Remove a traveler"
              onClick={() =>
                setFormData((prev) => ({
                  ...prev,
                  travelers: Math.max(1, prev.travelers - 1),
                }))
              }
              className="h-12 w-12 rounded-xl text-lg"
            >
              -
            </Button>
            <div className="flex-1">
              <Input
                id="travelers"
                type="number"
                min={1}
                max={20}
                value={formData.travelers}
                onChange={(e) =>
                  setFormData((prev) => ({
                    ...prev,
                    travelers: parseInt(e.target.value) || 1,
                  }))
                }
                className="h-12 rounded-xl text-center text-lg font-semibold border-slate-200"
              />
            </div>
            <Button
              type="button"
              variant="outline"
              aria-label="Add a traveler"
              onClick={() =>
                setFormData((prev) => ({
                  ...prev,
                  travelers: Math.min(20, prev.travelers + 1),
                }))
              }
              className="h-12 w-12 rounded-xl text-lg"
            >
              +
            </Button>
          </div>
        </div>

        {/* Interests */}
        <div className="space-y-3">
          <Label className="text-slate-700 font-semibold">What are you interested in?</Label>
          <div className="flex flex-wrap gap-2">
            {travelVibes.map((vibe) => (
              <Button
                key={vibe.label}
                type="button"
                variant="outline"
                size="sm"
                onClick={() => applyTravelVibe(vibe.interests)}
                className="rounded-full border-slate-200 bg-white text-slate-600 hover:border-teal-300 hover:bg-teal-50 hover:text-teal-700"
              >
                <Sparkles className="mr-1.5 h-3.5 w-3.5 text-teal-500" />
                {vibe.label}
              </Button>
            ))}
          </div>
          {errors.interests && (
            <p className="text-red-500 text-sm">{errors.interests}</p>
          )}
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
            {interests.map((interest) => {
              const isSelected = formData.interests.includes(interest.id);
              return (
                <motion.button
                  key={interest.id}
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() => toggleInterest(interest.id)}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className={`flex items-center gap-2.5 px-4 py-3 rounded-xl border-2 transition-all duration-200 ${
                    isSelected
                      ? 'border-teal-500 bg-teal-50 text-teal-700 shadow-sm'
                      : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  <interest.icon
                    className={`h-5 w-5 ${isSelected ? 'text-teal-600' : 'text-slate-400'}`}
                  />
                  <span className="text-sm font-medium">{interest.label}</span>
                  {isSelected && (
                    <motion.div
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                      className="ml-auto"
                    >
                      <Check className="h-4 w-4 text-teal-600" />
                    </motion.div>
                  )}
                </motion.button>
              );
            })}
          </div>
        </div>

        {/* Submit Button */}
        <Button
          type="submit"
          disabled={isGenerating}
          className="h-14 w-full rounded-xl bg-slate-950 text-lg text-white shadow-xl shadow-slate-900/15 transition-all duration-300 hover:-translate-y-0.5 hover:bg-teal-700"
        >
          <Sparkles className="h-5 w-5 mr-2" />
          Generate Itinerary
        </Button>
      </motion.form>
      </div>
    </div>
  );
}
