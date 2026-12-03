export interface DayBudgetAllocation {
  total: number;
  transport: number;
  accommodation: number;
  meals: number;
  activities: number;
  buffer: number;
}

export interface TripBudgetSummary {
  dailyTarget: number;
  transport: number;
  accommodation: number;
  meals: number;
  activities: number;
  emergencyBuffer: number;
}

export function getTripDayCount(startDate: string, endDate: string): number | null {
  const start = Date.parse(`${startDate}T00:00:00Z`);
  const end = Date.parse(`${endDate}T00:00:00Z`);
  if (!startDate || !endDate || !Number.isFinite(start) || !Number.isFinite(end) || end < start) {
    return null;
  }
  return Math.floor((end - start) / 86_400_000) + 1;
}

export function getTripBudgetSummary(tripBudget: number, dayCount: number): TripBudgetSummary {
  const total = Number.isFinite(tripBudget) ? Math.max(0, Math.floor(tripBudget)) : 0;
  const days = Number.isFinite(dayCount) ? Math.max(1, Math.floor(dayCount)) : 1;
  const transport = Math.floor(total * 0.25);
  const accommodation = Math.floor(total * 0.3);
  const meals = Math.floor(total * 0.25);
  const activities = Math.floor(total * 0.15);

  return {
    dailyTarget: total / days,
    transport,
    accommodation,
    meals,
    activities,
    emergencyBuffer: total - transport - accommodation - meals - activities,
  };
}

export function allocateTripBudget(
  tripBudget: number,
  dayCount: number,
  dayNumber: number
): DayBudgetAllocation {
  const total = Number.isFinite(tripBudget) ? Math.max(0, Math.floor(tripBudget)) : 0;
  const days = Number.isFinite(dayCount) ? Math.max(1, Math.floor(dayCount)) : 1;
  const day = Number.isFinite(dayNumber)
    ? Math.min(days, Math.max(1, Math.floor(dayNumber)))
    : 1;
  const baseDayBudget = Math.floor(total / days);
  const dailyTotal = baseDayBudget + (day <= total % days ? 1 : 0);
  const transport = Math.floor(dailyTotal * 0.25);
  const accommodation = Math.floor(dailyTotal * 0.30);
  const meals = Math.floor(dailyTotal * 0.25);
  const activities = Math.floor(dailyTotal * 0.15);
  const buffer = dailyTotal - transport - accommodation - meals - activities;

  return {
    total: dailyTotal,
    transport,
    accommodation,
    meals,
    activities,
    buffer,
  };
}
