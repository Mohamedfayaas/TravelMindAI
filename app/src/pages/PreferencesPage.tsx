import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { userAPI } from '@/services/api';
import type { UserPreferences } from '@/types';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import { Spinner } from '@/components/ui/spinner';
import { Skeleton } from '@/components/ui/skeleton';
import { Settings, Save, Utensils, Palmtree, Zap, Coffee } from 'lucide-react';
import toast from 'react-hot-toast';

const dietaryOptions = [
  { id: 'vegetarian', label: 'Vegetarian', icon: Utensils },
  { id: 'vegan', label: 'Vegan', icon: Utensils },
  { id: 'halal', label: 'Halal', icon: Utensils },
  { id: 'kosher', label: 'Kosher', icon: Utensils },
  { id: 'gluten-free', label: 'Gluten-Free', icon: Utensils },
  { id: 'dairy-free', label: 'Dairy-Free', icon: Utensils },
  { id: 'nut-free', label: 'Nut-Free', icon: Utensils },
  { id: 'seafood-free', label: 'No Seafood', icon: Utensils },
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

export default function PreferencesPage() {
  const [preferences, setPreferences] = useState<UserPreferences>({
    dietary_restrictions: [],
    travel_style: 'adventure',
    preferred_pace: 'moderate',
  });
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    loadPreferences();
  }, []);

  const loadPreferences = async () => {
    try {
      const data = await userAPI.getPreferences();
      setPreferences(data);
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
          <div className="flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-to-br from-teal-500 to-cyan-600 shadow-lg shadow-teal-500/25">
            <Settings className="h-6 w-6 text-white" />
          </div>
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

        {/* Dietary Restrictions */}
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-1">
            Dietary Restrictions
          </h2>
          <p className="text-sm text-slate-500 mb-4">
            Select any dietary requirements for restaurant recommendations
          </p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {dietaryOptions.map((option) => {
              const isSelected = preferences.dietary_restrictions.includes(
                option.id
              );
              return (
                <motion.div
                  key={option.id}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className={`flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all duration-200 ${
                    isSelected
                      ? 'border-teal-500 bg-teal-50'
                      : 'border-slate-200 bg-white hover:border-slate-300'
                  }`}
                  onClick={() => toggleDietary(option.id)}
                >
                  <Checkbox
                    checked={isSelected}
                    onCheckedChange={() => {}}
                    className="pointer-events-none"
                  />
                  <Label className="text-sm font-medium cursor-pointer pointer-events-none">
                    {option.label}
                  </Label>
                </motion.div>
              );
            })}
          </div>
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
      </motion.div>
    </div>
  );
}
