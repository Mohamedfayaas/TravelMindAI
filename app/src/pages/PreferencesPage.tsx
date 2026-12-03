import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { authAPI, userAPI } from '@/services/api';
import { useAuth } from '@/context/AuthContext';
import type { UserPreferences } from '@/types';
import { Button } from '@/components/ui/button';
import { Spinner } from '@/components/ui/spinner';
import { Skeleton } from '@/components/ui/skeleton';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Bike,
  Bus,
  Camera,
  Car,
  Check,
  ChevronDown,
  Coffee,
  Download,
  Footprints,
  Landmark,
  Leaf,
  Moon,
  Palmtree,
  Save,
  ShoppingBag,
  Sparkles,
  Train,
  Trash2,
  TreePine,
  Utensils,
  Zap,
} from 'lucide-react';
import toast from 'react-hot-toast';

const dietaryOptions = [
  { id: 'vegetarian', label: 'Vegetarian', image: '/dietary/vegetarian.jpg' },
  { id: 'vegan', label: 'Vegan', image: '/dietary/vegan.jpg' },
  { id: 'halal', label: 'Halal', image: '/dietary/halal.jpg' },
  { id: 'kosher', label: 'Kosher', image: '/dietary/kosher.jpg' },
  { id: 'gluten-free', label: 'Gluten-Free', image: '/dietary/gluten-free.jpg' },
  { id: 'dairy-free', label: 'Dairy-Free', image: '/dietary/dairy-free.jpg' },
  { id: 'nut-free', label: 'Nut-Free', image: '/dietary/nut-free.jpg' },
  { id: 'seafood-free', label: 'No Seafood', image: '/dietary/seafood-free.jpg' },
];

const travelStyles = [
  {
    id: 'budget',
    label: 'Budget',
    description: 'Hostels, street food, public transport, free activities',
    icon: Coffee,
    color: 'from-emerald-400 to-green-500',
  },
  {
    id: 'luxury',
    label: 'Luxury',
    description: '5-star hotels, fine dining, private transfers, VIP access',
    icon: Palmtree,
    color: 'from-amber-400 to-orange-500',
  },
  {
    id: 'adventure',
    label: 'Adventure',
    description: 'Outdoor activities, hiking, unique experiences off the beaten path',
    icon: Zap,
    color: 'from-violet-400 to-purple-500',
  },
  {
    id: 'relaxed',
    label: 'Relaxed',
    description: 'Slow pace, spas, beaches, leisurely exploration',
    icon: Coffee,
    color: 'from-teal-400 to-cyan-500',
  },
];

const paceOptions = [
  {
    id: 'relaxed',
    label: 'Relaxed',
    description: '2-3 activities per day, lots of downtime',
  },
  {
    id: 'moderate',
    label: 'Moderate',
    description: '3-5 activities per day, balanced schedule',
  },
  {
    id: 'packed',
    label: 'Packed',
    description: '5+ activities per day, make the most of every moment',
  },
];

const travelMoodPresets: Array<{
  id: string;
  label: string;
  description: string;
  travel_style: UserPreferences['travel_style'];
  preferred_pace: UserPreferences['preferred_pace'];
  experience_preferences: UserPreferences['experience_preferences'];
  preferred_transport: UserPreferences['preferred_transport'];
  sustainability_priority: boolean;
}> = [
  {
    id: 'slow-escape',
    label: 'Slow escape',
    description: 'Unhurried days with room to recharge',
    travel_style: 'relaxed',
    preferred_pace: 'relaxed',
    experience_preferences: ['nature', 'wellness', 'photography'],
    preferred_transport: 'walking',
    sustainability_priority: true,
  },
  {
    id: 'local-adventurer',
    label: 'Local adventurer',
    description: 'Discover more, with a balanced schedule',
    travel_style: 'adventure',
    preferred_pace: 'moderate',
    experience_preferences: ['hidden_gems', 'local_food', 'nature'],
    preferred_transport: 'mixed',
    sustainability_priority: true,
  },
  {
    id: 'smart-spender',
    label: 'Smart spender',
    description: 'Keep costs low without missing highlights',
    travel_style: 'budget',
    preferred_pace: 'moderate',
    experience_preferences: ['local_food', 'history', 'hidden_gems'],
    preferred_transport: 'public_transit',
    sustainability_priority: false,
  },
  {
    id: 'luxury-unwind',
    label: 'Luxury unwind',
    description: 'Premium stays and plenty of downtime',
    travel_style: 'luxury',
    preferred_pace: 'relaxed',
    experience_preferences: ['architecture', 'wellness', 'shopping'],
    preferred_transport: 'rideshare',
    sustainability_priority: false,
  },
];

const experienceOptions = [
  { id: 'local_food', label: 'Local food', icon: Utensils },
  { id: 'nature', label: 'Nature & wildlife', icon: TreePine },
  { id: 'history', label: 'History & heritage', icon: Landmark },
  { id: 'architecture', label: 'Architecture', icon: Landmark },
  { id: 'photography', label: 'Photo-worthy spots', icon: Camera },
  { id: 'hidden_gems', label: 'Hidden gems', icon: Sparkles },
  { id: 'wellness', label: 'Wellness & recharge', icon: Palmtree },
  { id: 'nightlife', label: 'Nightlife', icon: Moon },
  { id: 'shopping', label: 'Local shopping', icon: ShoppingBag },
] as const;

const accessibilityOptions = [
  { id: 'low_walking', label: 'Less walking', description: 'Shorter routes and planned rests' },
  { id: 'step_free', label: 'Step-free routes', description: 'Avoid stairs where possible' },
  { id: 'wheelchair_accessible', label: 'Wheelchair access', description: 'Prioritize accessible venues' },
  { id: 'sensory_friendly', label: 'Quieter experiences', description: 'Avoid overly crowded places' },
  { id: 'senior_friendly', label: 'Senior-friendly', description: 'Comfortable pace and easy transfers' },
  { id: 'family_friendly', label: 'Family-friendly', description: 'Activities suitable for children' },
] as const;

const transportOptions = [
  { id: 'public_transit', label: 'Public transit', description: 'Metro, bus & train', icon: Train },
  { id: 'walking', label: 'Walk-first', description: 'Explore nearby on foot', icon: Footprints },
  { id: 'rideshare', label: 'Taxi & rideshare', description: 'Door-to-door comfort', icon: Car },
  { id: 'rental_car', label: 'Rental car', description: 'Flexible road trips', icon: Car },
  { id: 'cycling', label: 'Cycling', description: 'Bike-friendly routes', icon: Bike },
  { id: 'mixed', label: 'Best available mix', description: 'Choose by each route', icon: Bus },
] as const;

export default function PreferencesPage() {
  const { logout } = useAuth();
  const [preferences, setPreferences] = useState<UserPreferences>({
    dietary_restrictions: [],
    travel_style: 'adventure',
    preferred_pace: 'moderate',
    experience_preferences: [],
    accessibility_needs: [],
    preferred_transport: 'public_transit',
    sustainability_priority: false,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [isDietaryMenuOpen, setIsDietaryMenuOpen] = useState(false);
  const [isExportingData, setIsExportingData] = useState(false);
  const [isDeletionDialogOpen, setIsDeletionDialogOpen] = useState(false);
  const [isRequestingDeletion, setIsRequestingDeletion] = useState(false);

  useEffect(() => {
    loadPreferences();
  }, []);

  const loadPreferences = async () => {
    try {
      const data = await userAPI.getPreferences();
      setPreferences({
        dietary_restrictions: Array.isArray(data.dietary_restrictions) ? data.dietary_restrictions : [],
        travel_style: data.travel_style ?? 'adventure',
        preferred_pace: data.preferred_pace ?? 'moderate',
        experience_preferences: Array.isArray(data.experience_preferences) ? data.experience_preferences : [],
        accessibility_needs: Array.isArray(data.accessibility_needs) ? data.accessibility_needs : [],
        preferred_transport: data.preferred_transport ?? 'public_transit',
        sustainability_priority: data.sustainability_priority ?? false,
      });
    } catch {
      toast.error('Failed to load preferences');
    } finally {
      setIsLoading(false);
    }
  };

  const toggleDietary = (id: string) => {
    setPreferences((prev) => ({
      ...prev,
      dietary_restrictions: prev.dietary_restrictions.includes(id)
        ? prev.dietary_restrictions.filter((d) => d !== id)
        : [...prev.dietary_restrictions, id],
    }));
  };

  const toggleExperience = (id: UserPreferences['experience_preferences'][number]) => {
    setPreferences((prev) => ({
      ...prev,
      experience_preferences: prev.experience_preferences.includes(id)
        ? prev.experience_preferences.filter((item) => item !== id)
        : [...prev.experience_preferences, id],
    }));
  };

  const toggleAccessibilityNeed = (id: UserPreferences['accessibility_needs'][number]) => {
    setPreferences((prev) => ({
      ...prev,
      accessibility_needs: prev.accessibility_needs.includes(id)
        ? prev.accessibility_needs.filter((item) => item !== id)
        : [...prev.accessibility_needs, id],
    }));
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await userAPI.updatePreferences(preferences);
      toast.success('Preferences saved successfully!');
    } catch {
      toast.error('Failed to save preferences');
    } finally {
      setIsSaving(false);
    }
  };

  const handleExportData = async () => {
    setIsExportingData(true);
    try {
      const data = await authAPI.exportData();
      const url = URL.createObjectURL(data);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'travelmind-data-export.json';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      toast.success('Your data export has been downloaded.');
    } catch {
      toast.error('Could not export your data. Please try again.');
    } finally {
      setIsExportingData(false);
    }
  };

  const handleRequestAccountDeletion = async () => {
    setIsRequestingDeletion(true);
    try {
      const response = await authAPI.requestAccountDeletion();
      setIsDeletionDialogOpen(false);
      logout();
      toast.custom(
        (toastItem) => (
          <div className="max-w-sm rounded-xl border border-slate-200 bg-white p-4 shadow-xl">
            <p className="text-sm text-slate-700">{response.message}</p>
            {response.debug_action_url && (
              <a
                href={response.debug_action_url}
                className="mt-3 inline-block text-sm font-semibold text-teal-700 underline"
              >
                Development recovery link
              </a>
            )}
            <button
              type="button"
              className="ml-4 text-sm text-slate-500 underline"
              onClick={() => toast.dismiss(toastItem.id)}
            >
              Dismiss
            </button>
          </div>
        ),
        { duration: 10000 },
      );
    } catch {
      toast.error('Could not schedule account deletion. Please try again.');
    } finally {
      setIsRequestingDeletion(false);
    }
  };

  const selectedStyle = travelStyles.find((style) => style.id === preferences.travel_style)?.label ?? 'Flexible';
  const selectedPace = paceOptions.find((pace) => pace.id === preferences.preferred_pace)?.label.toLowerCase() ?? 'balanced';
  const selectedDietaryLabels = dietaryOptions
    .filter((option) => preferences.dietary_restrictions.includes(option.id))
    .map((option) => option.label);
  const selectedDietaryOptions = dietaryOptions.filter((option) =>
    preferences.dietary_restrictions.includes(option.id)
  );

  if (isLoading) {
    return (
      <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8 py-8">
        <Skeleton className="h-10 w-64 mb-2" />
        <Skeleton className="h-5 w-96 mb-8" />
        <div className="space-y-6">
          <Skeleton className="h-48 w-full rounded-2xl" />
          <Skeleton className="h-48 w-full rounded-2xl" />
          <Skeleton className="h-48 w-full rounded-2xl" />
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <motion.div
        className="mb-8"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="flex items-center gap-3 mb-2">
          <img
            src="/travel-preferences-logo.png"
            alt="Tour and travel"
            className="h-14 w-24 object-contain"
          />
          <div>
            <h1 className="text-3xl font-bold text-slate-900">
              Travel Preferences
            </h1>
          </div>
        </div>
        <p className="text-slate-600 mt-2">
          Customize your travel style so our AI can plan the perfect trips for
          you.
        </p>
      </motion.div>

      <motion.div
        className="space-y-8"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        {/* Quick travel moods */}
        <div className="rounded-2xl border border-teal-100 bg-gradient-to-br from-teal-50 via-white to-cyan-50 p-6 shadow-sm">
          <div className="mb-4 flex items-start gap-3">
            <img
              src="/escape-travel-logo.png"
              alt="Escape travel logo"
              className="h-12 w-16 shrink-0 rounded-lg bg-white object-contain"
            />
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Pick a travel mood</h2>
              <p className="text-sm text-slate-600">Start with a ready-made vibe, then fine-tune each preference below.</p>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {travelMoodPresets.map((mood) => {
              const isSelected =
                preferences.travel_style === mood.travel_style &&
                preferences.preferred_pace === mood.preferred_pace;
              return (
                <button
                  key={mood.id}
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() =>
                    setPreferences((prev) => ({
                      ...prev,
                      travel_style: mood.travel_style,
                      preferred_pace: mood.preferred_pace,
                      experience_preferences: [...mood.experience_preferences],
                      preferred_transport: mood.preferred_transport,
                      sustainability_priority: mood.sustainability_priority,
                    }))
                  }
                  className={`rounded-xl border-2 p-4 text-left transition-all hover:-translate-y-0.5 ${
                    isSelected
                      ? 'border-teal-500 bg-white shadow-md'
                      : 'border-white bg-white/70 hover:border-teal-200 hover:bg-white'
                  }`}
                >
                  <span className="flex items-center justify-between gap-3">
                    <span className="font-semibold text-slate-900">{mood.label}</span>
                    {isSelected && <span className="text-xs font-semibold text-teal-700">Selected</span>}
                  </span>
                  <span className="mt-1 block text-sm text-slate-500">{mood.description}</span>
                </button>
              );
            })}
          </div>
          <div className="mt-4 rounded-xl border border-teal-100 bg-white/80 px-4 py-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-teal-700">Your travel profile</p>
            <p className="mt-1 text-sm text-slate-700">
              {selectedStyle} traveler · {selectedPace} pace
              {selectedDietaryLabels.length > 0
                ? ` · Food preferences: ${selectedDietaryLabels.join(', ')}`
                : ' · No dietary restrictions selected'}
              {` · ${preferences.experience_preferences.length} experience priorities`}
              {` · ${preferences.accessibility_needs.length} comfort needs`}
              {` · ${transportOptions.find((option) => option.id === preferences.preferred_transport)?.label ?? 'Flexible transport'}`}
              {preferences.sustainability_priority ? ' · Lower-impact travel' : ''}
            </p>
          </div>
        </div>

        {/* Travel Style */}
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            Travel Style
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {travelStyles.map((style) => {
              const isSelected = preferences.travel_style === style.id;
              return (
                <motion.button
                  key={style.id}
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.99 }}
                  onClick={() =>
                    setPreferences((prev) => ({
                      ...prev,
                      travel_style: style.id as UserPreferences['travel_style'],
                    }))
                  }
                  className={`relative p-5 rounded-xl border-2 text-left transition-all duration-200 ${
                    isSelected
                      ? 'border-teal-500 bg-teal-50 shadow-md'
                      : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  {isSelected && (
                    <div className="absolute top-3 right-3 w-6 h-6 rounded-full bg-teal-500 flex items-center justify-center">
                      <svg
                        className="w-3.5 h-3.5 text-white"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={3}
                          d="M5 13l4 4L19 7"
                        />
                      </svg>
                    </div>
                  )}
                  <div
                    className={`inline-flex items-center justify-center w-10 h-10 rounded-xl bg-gradient-to-br ${style.color} shadow-md mb-3`}
                  >
                    <style.icon className="h-5 w-5 text-white" />
                  </div>
                  <h3 className="font-semibold text-slate-900 mb-1">
                    {style.label}
                  </h3>
                  <p className="text-sm text-slate-500 leading-relaxed">
                    {style.description}
                  </p>
                </motion.button>
              );
            })}
          </div>
        </div>

        {/* Preferred Pace */}
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            Preferred Pace
          </h2>
          <div className="space-y-3">
            {paceOptions.map((pace) => {
              const isSelected = preferences.preferred_pace === pace.id;
              return (
                <motion.button
                  key={pace.id}
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.99 }}
                  onClick={() =>
                    setPreferences((prev) => ({
                      ...prev,
                      preferred_pace: pace.id as UserPreferences['preferred_pace'],
                    }))
                  }
                  className={`w-full flex items-center gap-4 p-4 rounded-xl border-2 text-left transition-all duration-200 ${
                    isSelected
                      ? 'border-teal-500 bg-teal-50'
                      : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  <div
                    className={`w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0 ${
                      isSelected
                        ? 'border-teal-500 bg-teal-500'
                        : 'border-slate-300'
                    }`}
                  >
                    {isSelected && (
                      <div className="w-2 h-2 rounded-full bg-white" />
                    )}
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-900">
                      {pace.label}
                    </h3>
                    <p className="text-sm text-slate-500">{pace.description}</p>
                  </div>
                </motion.button>
              );
            })}
          </div>
        </div>

        {/* Experience fingerprint */}
        <section className="rounded-2xl border border-violet-100 bg-gradient-to-br from-violet-50 via-white to-fuchsia-50 p-6 shadow-sm">
          <div className="mb-4 flex items-start gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Your experience fingerprint</h2>
              <p className="text-sm text-slate-600">
                Pick the things you love. Your itinerary will give them priority without removing variety.
              </p>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {experienceOptions.map((option) => {
              const isSelected = preferences.experience_preferences.includes(option.id);
              return (
                <button
                  key={option.id}
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() => toggleExperience(option.id)}
                  className={`flex min-h-14 items-center gap-2 rounded-xl border-2 px-3 py-2 text-left text-sm font-medium transition ${
                    isSelected
                      ? 'border-violet-500 bg-white text-violet-800 shadow-sm'
                      : 'border-white bg-white/70 text-slate-600 hover:border-violet-200'
                  }`}
                >
                  <option.icon className={`h-4 w-4 shrink-0 ${isSelected ? 'text-violet-600' : 'text-slate-400'}`} />
                  <span>{option.label}</span>
                  {isSelected && <Check className="ml-auto h-4 w-4 shrink-0 text-violet-600" />}
                </button>
              );
            })}
          </div>
        </section>

        {/* Accessibility and comfort */}
        <section className="rounded-2xl border border-sky-100 bg-white p-6 shadow-sm">
          <div className="mb-4 flex items-start gap-3">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
              <Check className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Comfort & accessibility</h2>
              <p className="text-sm text-slate-500">
                Optional needs help the planner choose more comfortable routes and venues.
              </p>
            </div>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {accessibilityOptions.map((option) => {
              const isSelected = preferences.accessibility_needs.includes(option.id);
              return (
                <button
                  key={option.id}
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() => toggleAccessibilityNeed(option.id)}
                  className={`flex items-start gap-3 rounded-xl border-2 p-3 text-left transition ${
                    isSelected
                      ? 'border-sky-500 bg-sky-50'
                      : 'border-slate-100 bg-white hover:border-sky-200'
                  }`}
                >
                  <span className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border ${
                    isSelected ? 'border-sky-600 bg-sky-600 text-white' : 'border-slate-300'
                  }`}>
                    {isSelected && <Check className="h-3.5 w-3.5" />}
                  </span>
                  <span>
                    <span className="block text-sm font-medium text-slate-800">{option.label}</span>
                    <span className="mt-0.5 block text-xs text-slate-500">{option.description}</span>
                  </span>
                </button>
              );
            })}
          </div>
        </section>

        {/* Transport and sustainability */}
        <section className="rounded-2xl border border-emerald-100 bg-white p-6 shadow-sm">
          <div className="mb-4">
            <h2 className="text-lg font-semibold text-slate-900">How you like to move</h2>
            <p className="text-sm text-slate-500">The AI will prioritize your preferred way to get around.</p>
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
            {transportOptions.map((option) => {
              const isSelected = preferences.preferred_transport === option.id;
              return (
                <button
                  key={option.id}
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() =>
                    setPreferences((prev) => ({ ...prev, preferred_transport: option.id }))
                  }
                  className={`rounded-xl border-2 p-3 text-left transition ${
                    isSelected
                      ? 'border-emerald-500 bg-emerald-50'
                      : 'border-slate-100 hover:border-emerald-200'
                  }`}
                >
                  <option.icon className={`mb-2 h-5 w-5 ${isSelected ? 'text-emerald-700' : 'text-slate-400'}`} />
                  <span className="block text-sm font-semibold text-slate-800">{option.label}</span>
                  <span className="mt-0.5 block text-xs text-slate-500">{option.description}</span>
                </button>
              );
            })}
          </div>
          <button
            type="button"
            aria-pressed={preferences.sustainability_priority}
            onClick={() =>
              setPreferences((prev) => ({
                ...prev,
                sustainability_priority: !prev.sustainability_priority,
              }))
            }
            className={`mt-4 flex w-full items-center gap-3 rounded-xl border-2 p-4 text-left transition ${
              preferences.sustainability_priority
                ? 'border-emerald-500 bg-emerald-50'
                : 'border-slate-100 hover:border-emerald-200'
            }`}
          >
            <Leaf className={`h-5 w-5 shrink-0 ${preferences.sustainability_priority ? 'text-emerald-700' : 'text-slate-400'}`} />
            <span className="flex-1">
              <span className="block text-sm font-semibold text-slate-800">Prioritize lower-impact travel</span>
              <span className="mt-0.5 block text-xs text-slate-500">
                Prefer public transport, locally owned businesses, and responsible wildlife experiences.
              </span>
            </span>
            <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
              preferences.sustainability_priority ? 'bg-emerald-600 text-white' : 'bg-slate-100 text-slate-500'
            }`}>
              {preferences.sustainability_priority ? 'On' : 'Off'}
            </span>
          </button>
        </section>

        {/* Dietary Restrictions */}
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-1">
            Dietary Restrictions
          </h2>
          <p className="text-sm text-slate-500 mb-4">
            Select any dietary requirements for restaurant recommendations
          </p>
          <Popover open={isDietaryMenuOpen} onOpenChange={setIsDietaryMenuOpen}>
            <PopoverTrigger asChild>
              <Button
                type="button"
                variant="outline"
                aria-expanded={isDietaryMenuOpen}
                className="h-12 w-full justify-between rounded-xl border-slate-200 bg-white px-4 text-left hover:bg-slate-50"
              >
                <span className="flex items-center gap-2 text-slate-700">
                  <Utensils className="h-4 w-4 text-teal-600" />
                  {selectedDietaryOptions.length > 0
                    ? `${selectedDietaryOptions.length} selected`
                    : 'Choose dietary restrictions'}
                </span>
                <ChevronDown className={`h-4 w-4 text-slate-500 transition-transform ${isDietaryMenuOpen ? 'rotate-180' : ''}`} />
              </Button>
            </PopoverTrigger>
            <PopoverContent align="start" className="w-[min(90vw,560px)] p-3">
              <p className="mb-3 text-sm font-medium text-slate-700">Choose all that apply</p>
              <div className="grid max-h-80 grid-cols-1 gap-2 overflow-y-auto sm:grid-cols-2">
                {dietaryOptions.map((option) => {
                  const isSelected = preferences.dietary_restrictions.includes(option.id);
                  return (
                    <button
                      key={option.id}
                      type="button"
                      aria-pressed={isSelected}
                      onClick={() => toggleDietary(option.id)}
                      className={`flex items-center gap-3 rounded-xl border-2 p-2 text-left transition-colors ${
                        isSelected
                          ? 'border-teal-500 bg-teal-50'
                          : 'border-slate-100 bg-white hover:border-teal-200'
                      }`}
                    >
                      <img
                        src={option.image}
                        alt=""
                        className="h-14 w-16 shrink-0 rounded-lg object-cover"
                      />
                      <span className="min-w-0 flex-1 text-sm font-medium text-slate-800">{option.label}</span>
                      <span
                        aria-hidden="true"
                        className={`flex h-5 w-5 shrink-0 items-center justify-center rounded border ${
                          isSelected ? 'border-teal-600 bg-teal-600 text-white' : 'border-slate-300 bg-white'
                        }`}
                      >
                        {isSelected && <Check className="h-3.5 w-3.5" />}
                      </span>
                    </button>
                  );
                })}
              </div>
              <p className="mt-3 text-xs leading-relaxed text-slate-500">
                Photos are illustrative. Confirm ingredients, cross-contact, and halal or kosher certification with the restaurant.
              </p>
            </PopoverContent>
          </Popover>
          {selectedDietaryOptions.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2" aria-label="Selected dietary restrictions">
              {selectedDietaryOptions.map((option) => (
                <span key={option.id} className="rounded-full bg-teal-50 px-3 py-1 text-xs font-medium text-teal-800">
                  {option.label}
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Save Button */}
        <div className="flex justify-end pt-4">
          <Button
            onClick={handleSave}
            disabled={isSaving}
            className="bg-gradient-to-r from-teal-500 to-cyan-600 hover:from-teal-600 hover:to-cyan-700 text-white px-8 py-5 rounded-xl shadow-lg shadow-teal-500/25 transition-all duration-300 hover:-translate-y-0.5"
          >
            {isSaving ? (
              <span className="flex items-center gap-2">
                <Spinner className="h-4 w-4" />
                Saving...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <Save className="h-5 w-5" />
                Save Preferences
              </span>
            )}
          </Button>
        </div>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold text-slate-900">Your account data</h2>
          <p className="mt-1 text-sm text-slate-600">
            Download a JSON copy of your profile, preferences, trips, and itineraries.
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Button variant="outline" onClick={() => void handleExportData()} disabled={isExportingData}>
              {isExportingData ? <Spinner className="h-4 w-4" /> : <Download className="h-4 w-4" />}
              {isExportingData ? 'Preparing export…' : 'Download my data'}
            </Button>
            <Button
              variant="destructive"
              onClick={() => setIsDeletionDialogOpen(true)}
              className="rounded-xl"
            >
              <Trash2 className="h-4 w-4" />
              Delete my account
            </Button>
          </div>
        </section>
      </motion.div>

      <Dialog open={isDeletionDialogOpen} onOpenChange={setIsDeletionDialogOpen}>
        <DialogContent className="rounded-2xl">
          <DialogHeader>
            <DialogTitle>Schedule account deletion?</DialogTitle>
            <DialogDescription>
              You will be signed out now. Your account and private trip data will be permanently deleted after 30 days. Use the recovery link sent to your email to restore your account before then.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2">
            <Button
              variant="outline"
              onClick={() => setIsDeletionDialogOpen(false)}
              disabled={isRequestingDeletion}
            >
              Keep my account
            </Button>
            <Button
              variant="destructive"
              onClick={() => void handleRequestAccountDeletion()}
              disabled={isRequestingDeletion}
            >
              {isRequestingDeletion ? 'Scheduling…' : 'Schedule deletion'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
