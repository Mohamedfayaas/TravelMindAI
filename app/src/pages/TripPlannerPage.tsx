import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { realtimeAPI, tripsAPI, userAPI } from '@/services/api';
import { useTripStream } from '@/hooks/use-trip-stream';
import type { TripFormData, UserPreferences } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from '@/components/ui/input-group';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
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
  MapPinned,
  Moon,
  TreePine,
  X,
  Check,
  Shuffle,
  Loader2,
} from 'lucide-react';
import { VoiceControl } from '@/components/VoiceControl';
import { useAuth } from '@/context/AuthContext';
import { createOfflineItinerary } from '@/services/offline-itinerary';
import { saveOfflineTrip } from '@/services/offline-trip-cache';
import {
  formatCurrency,
  getBudgetProfile,
  getCurrencyCode,
  getCurrencyName,
  getCurrencySymbol,
} from '@/services/destination-currency';
import {
  getDestinationInterestSet,
  getPlannerInterestSelections,
} from '@/services/destination-interests';
import { getTripBudgetSummary, getTripDayCount } from '@/services/budget-allocation';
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
const commonInterestIds = interests.map((interest) => interest.id);

export default function TripPlannerPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const today = new Date().toISOString().split('T')[0];
  const initialBudgetProfile = getBudgetProfile('INR');
  const [formData, setFormData] = useState<TripFormData>({
    destination: '',
    start_date: '',
    end_date: '',
    budget: initialBudgetProfile.defaultBudget,
    interests: [],
    travelers: 2,
  });
  const [budgetInput, setBudgetInput] = useState(String(initialBudgetProfile.defaultBudget));
  const [budgetCurrency, setBudgetCurrency] = useState('INR');
  const [budgetConversionMessage, setBudgetConversionMessage] = useState<string | null>(null);
  const [budgetConversionError, setBudgetConversionError] = useState<string | null>(null);
  const [exchangeRateMessage, setExchangeRateMessage] = useState<string | null>(null);
  const [errors, setErrors] = useState<Partial<Record<keyof TripFormData, string>>>({});
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);
  const [locationSuggestions, setLocationSuggestions] = useState<any[]>([]);
  const [locationSearchState, setLocationSearchState] = useState<
    'idle' | 'searching' | 'no-results' | 'error'
  >('idle');
  const [locationSearchAttempt, setLocationSearchAttempt] = useState(0);
  const [savedPreferences, setSavedPreferences] = useState<UserPreferences | null>(null);
  const [isLoadingPreferences, setIsLoadingPreferences] = useState(true);
  const [preferencesLoadFailed, setPreferencesLoadFailed] = useState(false);
  const [selectedLocation, setSelectedLocation] = useState<{ lat: number; lon: number; name?: string } | null>(null);
  const [isMapPickerOpen, setIsMapPickerOpen] = useState(false);
  const [mapPickerLocation, setMapPickerLocation] = useState<{ lat: number; lon: number; name?: string }>({
    lat: 20,
    lon: 0,
    name: 'World map',
  });
  const [realtimeData, setRealtimeData] = useState<{ weather: any; aqi: any; forecast: any } | null>(null);
  const [isSurprising, setIsSurprising] = useState(false);
  const [surpriseReason, setSurpriseReason] = useState('');
  const currencyCode = getCurrencyCode(formData.destination);
  const budgetProfile = getBudgetProfile(currencyCode);
  const tripDayCount = getTripDayCount(formData.start_date, formData.end_date);
  const budgetSummary = getTripBudgetSummary(formData.budget, tripDayCount ?? 1);
  const budgetTiers = [
    { name: 'Economy', amount: budgetProfile.presets[0], detail: 'Keep essentials affordable' },
    { name: 'Balanced', amount: budgetProfile.presets[2], detail: 'More comfort and choice' },
    { name: 'Premium', amount: budgetProfile.presets[3], detail: 'Maximum flexibility' },
  ];
  const destinationInterestSet = useMemo(
    () => getDestinationInterestSet(formData.destination),
    [formData.destination],
  );
  const destinationInterestId = destinationInterestSet?.id ?? 'common';
  const previousInterestSet = useRef(destinationInterestId);
  const previousCurrency = useRef(currencyCode);
  const currentBudget = useRef(formData.budget);
  const budgetConversionRequest = useRef(0);
  const isConvertingBudget = budgetCurrency !== currencyCode;
  const savedPreferenceSummary = savedPreferences
    ? [
        `${savedPreferences.travel_style} style`,
        `${savedPreferences.preferred_pace} pace`,
        ...savedPreferences.experience_preferences.map((preference) =>
          preference.replace(/_/g, ' '),
        ),
        ...savedPreferences.accessibility_needs.map((need) => need.replace(/_/g, ' ')),
        ...(savedPreferences.dietary_restrictions.length
          ? savedPreferences.dietary_restrictions.map((restriction) => `${restriction} diet`)
          : []),
        savedPreferences.preferred_transport.replace(/_/g, ' '),
        ...(savedPreferences.sustainability_priority ? ['lower-impact travel'] : []),
      ].join(' · ')
    : '';

  useEffect(() => {
    if (previousInterestSet.current === destinationInterestId) return;
    previousInterestSet.current = destinationInterestId;
    setFormData((previous) => {
      const retainedInterests = previous.interests.filter((interest) =>
        commonInterestIds.includes(interest),
      );
      const profileInterests = savedPreferences
        ? getPlannerInterestSelections(savedPreferences.experience_preferences ?? [], [
            ...commonInterestIds,
            ...(destinationInterestSet?.interests ?? []),
          ])
        : [];
      return {
        ...previous,
        interests: [...new Set([...retainedInterests, ...profileInterests])],
      };
    });
  }, [destinationInterestId, destinationInterestSet, savedPreferences]);

  useEffect(() => {
    let isCurrent = true;
    userAPI.getPreferences()
      .then((preferences) => {
        if (!isCurrent) return;
        setSavedPreferences({
          ...preferences,
          travel_style: preferences.travel_style ?? 'adventure',
          preferred_pace: preferences.preferred_pace ?? 'moderate',
          dietary_restrictions: Array.isArray(preferences.dietary_restrictions)
            ? preferences.dietary_restrictions
            : [],
          experience_preferences: Array.isArray(preferences.experience_preferences)
            ? preferences.experience_preferences
            : [],
          accessibility_needs: Array.isArray(preferences.accessibility_needs)
            ? preferences.accessibility_needs
            : [],
          preferred_transport: preferences.preferred_transport ?? 'public_transit',
          sustainability_priority: preferences.sustainability_priority ?? false,
        });
      })
      .catch(() => {
        if (isCurrent) setPreferencesLoadFailed(true);
      })
      .finally(() => {
        if (isCurrent) setIsLoadingPreferences(false);
      });

    return () => {
      isCurrent = false;
    };
  }, []);

  useEffect(() => {
    if (!savedPreferences) return;
    setFormData((previous) => {
      if (previous.interests.length > 0) return previous;
      return {
        ...previous,
        interests: getPlannerInterestSelections(
          savedPreferences.experience_preferences ?? [],
          [...commonInterestIds, ...(destinationInterestSet?.interests ?? [])],
        ),
      };
    });
  }, [savedPreferences, destinationInterestId, destinationInterestSet]);

  useEffect(() => {
    currentBudget.current = formData.budget;
  }, [formData.budget]);

  useEffect(() => {
    if (previousCurrency.current === currencyCode) return;
    const sourceCurrency = previousCurrency.current;
    const sourceBudget = currentBudget.current;
    previousCurrency.current = currencyCode;
    const requestId = ++budgetConversionRequest.current;

    void realtimeAPI.getRate(currencyCode, sourceCurrency)
      .then(({ rate }) => {
        if (budgetConversionRequest.current !== requestId) return;
        if (!Number.isFinite(rate) || rate <= 0) {
          throw new Error('The currency service returned an invalid exchange rate.');
        }

        const convertedAmount = Math.round(sourceBudget / rate);
        const boundedAmount = Math.min(
          budgetProfile.max,
          Math.max(budgetProfile.min, convertedAmount),
        );
        setFormData((previous) => ({ ...previous, budget: boundedAmount }));
        setBudgetInput(String(boundedAmount));
        setBudgetCurrency(currencyCode);
        setBudgetConversionError(null);
        setBudgetConversionMessage(
          `${formatCurrency(sourceBudget, sourceCurrency)} converted to ${formatCurrency(boundedAmount, currencyCode)} using the current rate.`,
        );
        setExchangeRateMessage(
          `1 ${currencyCode} = ${formatCurrency(rate, sourceCurrency)} · Rates may change.`,
        );
      })
      .catch((error: unknown) => {
        if (budgetConversionRequest.current !== requestId) return;
        const message = error instanceof Error ? error.message : 'Exchange rate is unavailable.';
        setFormData((previous) => ({ ...previous, budget: budgetProfile.defaultBudget }));
        setBudgetInput(String(budgetProfile.defaultBudget));
        setBudgetCurrency(currencyCode);
        setBudgetConversionMessage(null);
        setExchangeRateMessage(null);
        setBudgetConversionError(
          `Could not convert your previous budget (${message}). A ${currencyCode} default is shown; please review it.`,
        );
      })
  }, [
    budgetProfile.defaultBudget,
    budgetProfile.max,
    budgetProfile.min,
    currencyCode,
  ]);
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
      setLocationSearchState('idle');
      return;
    }

    let isCurrent = true;
    const timer = window.setTimeout(async () => {
      if (!isCurrent) return;
      setLocationSearchState('searching');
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
        if (!isCurrent) return;
        const validSuggestions = suggestions
          .filter((item: any) => item.name && Number.isFinite(item.lat) && Number.isFinite(item.lon))
          .slice(0, 5);
        setLocationSuggestions(validSuggestions);
        setLocationSearchState(validSuggestions.length ? 'idle' : 'no-results');
      } catch {
        if (!isCurrent) return;
        setLocationSuggestions([]);
        setLocationSearchState('error');
      }
    }, 350);

    return () => {
      isCurrent = false;
      window.clearTimeout(timer);
    };
  }, [formData.destination, locationSearchAttempt, selectedLocation]);

  const selectLocation = async (location: { lat: number; lon: number; name?: string }) => {
    const destination = location.name || `${location.lat.toFixed(4)}, ${location.lon.toFixed(4)}`;
    setFormData((prev) => ({ ...prev, destination }));
    setSelectedLocation(location);
    setLocationSuggestions([]);
    setLocationSearchState('idle');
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

  const openMapPicker = () => {
    setMapPickerLocation(selectedLocation ?? { lat: 20, lon: 0, name: 'World map' });
    setIsMapPickerOpen(true);
  };

  const handleMapPickerLocationChange = (location: { lat: number; lon: number; name?: string }) => {
    const destination = location.name || `${location.lat.toFixed(4)}, ${location.lon.toFixed(4)}`;
    setMapPickerLocation(location);
    setSelectedLocation(location);
    setFormData((previous) => ({ ...previous, destination }));
    setLocationSuggestions([]);
    setLocationSearchState('idle');
    setRealtimeData(null);
  };

  const validate = () => {
    const newErrors: typeof errors = {};
    if (!formData.destination) newErrors.destination = 'Destination is required';
    if (!formData.start_date) newErrors.start_date = 'Start date is required';
    if (!formData.end_date) newErrors.end_date = 'End date is required';
    if (formData.start_date && formData.end_date) {
      if (new Date(formData.end_date) < new Date(formData.start_date)) {
        newErrors.end_date = 'End date cannot be before start date';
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

  const updateBudget = (budget: number) => {
    setBudgetInput(String(budget));
    setFormData((prev) => ({ ...prev, budget }));
    setBudgetConversionMessage(null);
  };

  const applyTripDuration = (days: number) => {
    const startDate = formData.start_date || today;
    const endDate = new Date(`${startDate}T00:00:00Z`);
    endDate.setUTCDate(endDate.getUTCDate() + days - 1);
    setFormData((prev) => ({
      ...prev,
      start_date: startDate,
      end_date: endDate.toISOString().slice(0, 10),
    }));
    setErrors((prev) => ({ ...prev, start_date: undefined, end_date: undefined }));
  };

  const handleBudgetInputChange = (value: string) => {
    const digits = value.replace(/\D/g, '');
    setBudgetInput(digits);
    if (!digits) return;

    const budget = Number(digits);
    if (budget >= budgetProfile.min && budget <= budgetProfile.max) {
      setFormData((prev) => ({ ...prev, budget }));
    }
    setBudgetConversionMessage(null);
  };

  const normalizeBudgetInput = () => {
    const parsedBudget = budgetInput.trim() === '' ? formData.budget : Number(budgetInput);
    const budget = Number.isFinite(parsedBudget)
      ? Math.min(budgetProfile.max, Math.max(budgetProfile.min, Math.round(parsedBudget)))
      : formData.budget;
    setBudgetInput(budget.toLocaleString(currencyCode === 'INR' ? 'en-IN' : 'en-US'));
    setFormData((prev) => ({ ...prev, budget }));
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

  const handleOfflineDraft = () => {
    setGenerationError(null);
    if (!validate()) return;
    if (!user?.id) {
      toast.error('Sign in before saving an offline draft.');
      return;
    }

    try {
      const trip = createOfflineItinerary(formData);
      saveOfflineTrip(user.id, trip);
      toast.success('Offline draft saved on this device.');
      navigate(`/offline-trip/${trip.id}`);
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Could not save an offline draft.';
      toast.error(message);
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
        <img
          src="/trip-planner-badge.png"
          alt="TravelMind trip planner badge"
          className="mx-auto mb-4 h-20 w-20 object-contain"
        />
        <h1 className="mb-2 text-4xl font-bold tracking-tight text-slate-950">
          Plan Your Trip
        </h1>
        <p className="text-slate-600">
          A few thoughtful details are all it takes to shape a trip around you.
        </p>
      </motion.div>

      <div className="mb-6 flex flex-col gap-3 rounded-2xl border border-teal-100 bg-teal-50/70 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="font-semibold text-teal-950">Your saved travel preferences</p>
          <p className="mt-1 text-sm text-teal-800" aria-live="polite">
            {isLoadingPreferences
              ? 'Loading your travel profile...'
              : preferencesLoadFailed
                ? 'Your profile could not be previewed. You can still plan this trip.'
                : savedPreferenceSummary || 'No saved preferences yet. Choose trip interests below.'}
          </p>
        </div>
        <Link
          to="/preferences"
          className="shrink-0 text-sm font-semibold text-teal-800 underline underline-offset-4 hover:text-teal-950"
        >
          Edit preferences
        </Link>
      </div>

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
            <InputGroup
              className={`h-14 rounded-xl border-slate-200 focus-within:border-teal-500 focus-within:ring-2 focus-within:ring-teal-500/20 ${
                errors.destination ? 'border-red-300' : ''
              }`}
            >
              <InputGroupAddon className="text-teal-500">
                <button
                  type="button"
                  aria-label="Choose destination on world map"
                  title="Choose destination on world map"
                  onClick={openMapPicker}
                  className="rounded-md p-1.5 transition hover:bg-teal-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500"
                >
                  <MapPin className="h-5 w-5" aria-hidden="true" />
                </button>
              </InputGroupAddon>
              <InputGroupInput
                id="destination"
                placeholder="e.g., Tokyo, Paris, Bali..."
                value={formData.destination}
                aria-invalid={Boolean(errors.destination)}
                onChange={(e) => {
                  setFormData((prev) => ({ ...prev, destination: e.target.value }));
                  setSelectedLocation(null);
                  setRealtimeData(null);
                  setLocationSearchState('idle');
                  if (errors.destination) setErrors((prev) => ({ ...prev, destination: undefined }));
                }}
                className="h-full text-lg md:text-lg"
              />
            </InputGroup>
            {(locationSearchState !== 'idle' || locationSuggestions.length > 0) && (
              <div className="absolute z-20 mt-2 w-full overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg">
                {locationSearchState === 'searching' ? (
                  <p className="px-4 py-3 text-sm text-slate-500">Finding places...</p>
                ) : locationSearchState === 'error' ? (
                  <div className="px-4 py-3">
                    <p role="alert" className="text-sm text-red-700">
                      Destination search failed. Check your connection or choose a location on the map.
                    </p>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => setLocationSearchAttempt((attempt) => attempt + 1)}
                      className="mt-2"
                    >
                      Retry search
                    </Button>
                  </div>
                ) : locationSearchState === 'no-results' ? (
                  <p className="px-4 py-3 text-sm text-slate-600">
                    No matching places found. Try a nearby city or choose a location on the map.
                  </p>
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
          <Dialog open={isMapPickerOpen} onOpenChange={setIsMapPickerOpen}>
            <DialogContent className="w-[95vw] max-h-[90vh] max-w-none gap-3 overflow-y-auto p-4 sm:max-w-6xl sm:p-6">
              <DialogHeader className="pr-8 text-left">
                <DialogTitle>Choose your destination</DialogTitle>
                <DialogDescription>
                  Drag the world map or tap a place. The selected location will appear in the destination field.
                </DialogDescription>
              </DialogHeader>
              <InteractiveMapPanel
                location={mapPickerLocation}
                onLocationChange={handleMapPickerLocationChange}
                presentation="picker"
                initialZoom={selectedLocation ? 13 : 2}
              />
              <DialogFooter>
                <Button type="button" onClick={() => setIsMapPickerOpen(false)}>
                  Use this location
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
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
                lang="en-GB"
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
                lang="en-GB"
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

        <div className="flex flex-wrap items-center gap-2" aria-label="Quick trip durations">
          <span className="mr-1 text-sm font-medium text-slate-600">Quick duration</span>
          {[
            { days: 1, label: '1 day' },
            { days: 2, label: 'Weekend · 2 days' },
            { days: 3, label: '3 days' },
            { days: 5, label: '5 days' },
            { days: 7, label: '7 days' },
          ].map(({ days, label }) => (
            <Button
              key={days}
              type="button"
              size="sm"
              variant={tripDayCount === days ? 'default' : 'outline'}
              aria-pressed={tripDayCount === days}
              onClick={() => applyTripDuration(days)}
            >
              {label}
            </Button>
          ))}
          {tripDayCount && (
            <span className="text-sm text-teal-800" aria-live="polite">
              {tripDayCount}-day trip
            </span>
          )}
        </div>

        {/* Budget */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <Label htmlFor="trip-budget" className="text-slate-700 font-semibold flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-teal-500" />
              Budget · {currencyCode} ({getCurrencyName(currencyCode)})
            </Label>
            <div className="flex items-center rounded-xl border-2 border-teal-200 bg-white px-3 shadow-sm transition focus-within:border-teal-500 focus-within:ring-4 focus-within:ring-teal-500/10">
              <span aria-hidden="true" className="text-xl font-bold text-teal-700">
                {getCurrencySymbol(currencyCode)}
              </span>
              <Input
                id="trip-budget"
                type="text"
                inputMode="numeric"
                min={budgetProfile.min}
                max={budgetProfile.max}
                value={isConvertingBudget ? '' : budgetInput}
                disabled={isConvertingBudget}
                onChange={(event) => handleBudgetInputChange(event.target.value)}
                onFocus={() => setBudgetInput(String(formData.budget))}
                onBlur={normalizeBudgetInput}
                aria-describedby="trip-budget-hint"
                placeholder={`e.g. ${budgetProfile.presets[1].toLocaleString()}`}
                className="h-12 w-36 border-0 bg-transparent text-right text-2xl font-bold text-teal-800 shadow-none placeholder:text-sm placeholder:font-normal placeholder:text-slate-400 focus-visible:ring-0"
              />
            </div>
            {isConvertingBudget && (
              <p className="text-sm text-teal-700" role="status">Converting your budget to {currencyCode}…</p>
            )}
            {budgetConversionMessage && (
              <p className="text-sm text-teal-700" role="status">
                {budgetConversionMessage} {exchangeRateMessage}
              </p>
            )}
            {budgetConversionError && (
              <p className="text-sm text-rose-700" role="alert">{budgetConversionError}</p>
            )}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p id="trip-budget-hint" className="text-xs text-slate-500">
              Type your total trip budget or use the slider · {formatCurrency(budgetProfile.min, currencyCode)}–{formatCurrency(budgetProfile.max, currencyCode)}
            </p>
            <p className="rounded-full bg-teal-50 px-3 py-1 text-xs font-medium text-teal-800">
              {formatCurrency(Math.round(formData.budget / Math.max(1, formData.travelers)), currencyCode)} per traveler
            </p>
          </div>
          <Slider
            value={[formData.budget]}
            onValueChange={(value) => updateBudget(value[0])}
            disabled={isConvertingBudget}
            min={budgetProfile.min}
            max={budgetProfile.max}
            step={budgetProfile.step}
            className="py-2"
          />
          <div className="flex justify-between text-xs text-slate-400">
            <span>{formatCurrency(budgetProfile.min, currencyCode)}</span>
            <span>{formatCurrency(budgetProfile.presets[2], currencyCode)}</span>
            <span>{formatCurrency(budgetProfile.max, currencyCode)}</span>
          </div>
          <div className="flex flex-wrap gap-2" aria-label="Common budget amounts">
            {budgetProfile.presets.map((budget, index) => {
              const label = ['Starter', 'Balanced', 'Comfort', 'Premium'][index];
              return (
              <Button
                key={`${currencyCode}-${budget}`}
                type="button"
                size="sm"
                variant={formData.budget === budget ? 'default' : 'outline'}
                disabled={isConvertingBudget}
                onClick={() => updateBudget(budget)}
              >
                {label} · {formatCurrency(budget, currencyCode)}
              </Button>
              );
            })}
          </div>
          <section
            aria-labelledby="smart-budget-heading"
            className="space-y-3 rounded-2xl border border-teal-100 bg-teal-50/70 p-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 id="smart-budget-heading" className="font-semibold text-teal-950">
                  Smart budget plan
                </h3>
                <p className="text-xs text-slate-600">
                  Suggested group budget split; estimates are not live prices.
                </p>
              </div>
              {tripDayCount ? (
                <p className="rounded-full bg-white px-3 py-1 text-xs font-medium text-teal-900">
                  Average daily target · {formatCurrency(budgetSummary.dailyTarget, currencyCode)}
                </p>
              ) : (
                <p className="text-xs text-slate-600">Add travel dates to see a daily target.</p>
              )}
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
              {[
                ['Stay', budgetSummary.accommodation],
                ['Meals', budgetSummary.meals],
                ['Transport', budgetSummary.transport],
                ['Activities', budgetSummary.activities],
                ['Emergency buffer', budgetSummary.emergencyBuffer],
              ].map(([label, amount]) => (
                <div key={label} className="rounded-xl bg-white px-3 py-2">
                  <p className="text-xs text-slate-500">{label}</p>
                  <p className="font-semibold text-slate-900">
                    {formatCurrency(Number(amount), currencyCode)}
                  </p>
                </div>
              ))}
            </div>
            <div>
              <p className="mb-2 text-xs font-medium text-slate-700">Compare budget styles</p>
              <div className="grid gap-2 sm:grid-cols-3">
                {budgetTiers.map((tier) => (
                  <button
                    key={tier.name}
                    type="button"
                    onClick={() => updateBudget(tier.amount)}
                    aria-pressed={formData.budget === tier.amount}
                    className={`rounded-xl border bg-white p-3 text-left transition hover:border-teal-400 ${
                      formData.budget === tier.amount ? 'border-teal-500 ring-2 ring-teal-500/20' : 'border-slate-200'
                    }`}
                  >
                    <span className="block text-sm font-semibold text-slate-900">{tier.name}</span>
                    <span className="block text-sm font-bold text-teal-800">
                      {formatCurrency(tier.amount, currencyCode)}
                    </span>
                    <span className="block text-xs text-slate-500">{tier.detail}</span>
                  </button>
                ))}
              </div>
            </div>
          </section>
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
          <div>
            <Label className="text-slate-700 font-semibold">
              {destinationInterestSet
                ? `What would you like to explore in ${destinationInterestSet.label}?`
                : 'What are you interested in?'}
            </Label>
            <p className="mt-1 text-sm text-slate-500">
              {destinationInterestSet
                ? 'Choose general interests and activities popular at this destination.'
                : 'Enter a destination to see interests tailored to that country.'}
            </p>
          </div>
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
            {[...interests, ...(destinationInterestSet?.interests.map((label) => ({
              id: label,
              label,
              icon: MapPinned,
            })) ?? [])].map((interest) => {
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
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
          <p className="text-sm text-slate-600">
            No connection? Create a local draft with general ideas. It will not use AI or verified live venue data.
          </p>
          <Button
            type="button"
            variant="outline"
            onClick={handleOfflineDraft}
            className="mt-3 w-full"
          >
            Create offline draft
          </Button>
        </div>
      </motion.form>
      </div>
    </div>
  );
}
