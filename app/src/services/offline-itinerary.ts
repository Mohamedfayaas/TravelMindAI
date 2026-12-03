import type { Activity, Trip, TripFormData } from "@/types";

const interestIdeas: Record<string, Array<{ title: string; type: Activity["type"] }>> = {
  Adventure: [{ title: "Choose an outdoor activity", type: "adventure" }],
  Culture: [{ title: "Explore a cultural site", type: "culture" }],
  Food: [{ title: "Try a local meal", type: "food" }],
  Nature: [{ title: "Spend time in a nearby green space", type: "relaxation" }],
  Nightlife: [{ title: "Plan an evening activity", type: "relaxation" }],
  Relaxation: [{ title: "Schedule time to rest", type: "relaxation" }],
  Shopping: [{ title: "Browse a local market or shopping area", type: "shopping" }],
};

function getTripDates(startDate: string, endDate: string) {
  const dates: string[] = [];
  const current = new Date(`${startDate}T00:00:00Z`);
  const end = new Date(`${endDate}T00:00:00Z`);

  while (Number.isFinite(current.getTime()) && current <= end) {
    dates.push(current.toISOString().slice(0, 10));
    current.setUTCDate(current.getUTCDate() + 1);
  }
  return dates;
}

export function createOfflineItinerary(form: TripFormData): Trip {
  const dates = getTripDates(form.start_date, form.end_date);
  if (!form.destination.trim() || dates.length === 0) {
    throw new Error("A destination and valid trip dates are required for an offline draft.");
  }

  const ideas = form.interests.flatMap((interest) => interestIdeas[interest] ?? []);
  const fallbackIdeas = [
    { title: "Explore a suitable local landmark", type: "sightseeing" as const },
    { title: "Choose a nearby place to eat", type: "food" as const },
    { title: "Leave time for a flexible activity", type: "relaxation" as const },
  ];
  const dailyIdeas = [...ideas, ...fallbackIdeas];
  const createdAt = new Date().toISOString();
  const tripId = `offline-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

  return {
    id: tripId,
    destination: form.destination.trim(),
    start_date: form.start_date,
    end_date: form.end_date,
    budget: form.budget,
    interests: [...form.interests],
    travelers: form.travelers,
    created_at: createdAt,
    status: "completed",
    itinerary_days: dates.map((_, index) => ({
      day_number: index + 1,
      title: `Flexible planning day ${index + 1}`,
      activities: dailyIdeas.slice(0, 3).map((idea, activityIndex) => ({
        id: `${tripId}-day-${index + 1}-activity-${activityIndex + 1}`,
        time: ["09:00", "13:00", "17:00"][activityIndex],
        title: idea.title,
        description:
          "Choose and verify a suitable nearby option when you have internet access. This offline draft does not contain live venue or opening-hour information.",
        type: idea.type,
        cost: 0,
        cost_is_estimate: false,
        duration: "Flexible",
      })),
      meal_suggestions: {
        breakfast: "Choose a nearby option after checking availability and dietary needs.",
        lunch: "Choose a nearby option after checking availability and dietary needs.",
        dinner: "Choose a nearby option after checking availability and dietary needs.",
      },
      estimated_cost: 0,
    })),
  };
}
