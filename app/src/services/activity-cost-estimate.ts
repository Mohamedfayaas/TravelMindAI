import type { Activity } from "@/types";

export interface ActivityCostEstimate {
  amount: number;
  note: string;
}

export function getActivityCostEstimate(
  activity: Activity,
  travelers: number,
  currencyCode = 'INR',
): ActivityCostEstimate {
  if (activity.cost > 0 || activity.cost_is_estimate || activity.cost_note) {
    return {
      amount: Math.max(0, activity.cost),
      note: activity.cost_note || "Planning estimate; confirm current prices with the venue.",
    };
  }

  const fee = activity.location?.fee?.trim().toLowerCase();
  if (fee === "no") {
    return {
      amount: 0,
      note: "Estimated as no entry fee based on the venue listing; confirm before visiting.",
    };
  }

  const charge = activity.location?.charge?.trim() || "";
  const chargeMatch = charge.match(/\d[\d,]*(?:\.\d+)?/);
  const travelerCount = Number.isFinite(travelers) ? Math.max(1, Math.floor(travelers)) : 1;
  if (chargeMatch) {
    return {
      amount: Math.round(
        Math.min(Number(chargeMatch[0].replace(/,/g, "")), 20_000) * travelerCount,
      ),
      note: `Planning estimate based on the listed venue charge (${charge}); confirm current prices.`,
    };
  }

  const category = (activity.location?.category || activity.type).toLowerCase();
  let perPersonEstimate = 100;
  if (category.includes("theme park") || category.includes("water park") || activity.type === "adventure") {
    perPersonEstimate = 800;
  } else if (category.includes("zoo")) {
    perPersonEstimate = 300;
  } else if (
    category.includes("museum") ||
    category.includes("gallery") ||
    category.includes("arts centre")
  ) {
    perPersonEstimate = 150;
  } else if (category.includes("park") || category.includes("place of worship")) {
    perPersonEstimate = 0;
  } else if (category.includes("nature reserve")) {
    perPersonEstimate = 100;
  } else if (category.includes("theatre") || category.includes("cinema")) {
    perPersonEstimate = 250;
  }

  const currencyMultiplier: Record<string, number> = {
    USD: 0.012, EUR: 0.011, GBP: 0.0095, JPY: 1.8, KRW: 18,
    IDR: 190, VND: 600, THB: 0.42, SGD: 0.016, MYR: 0.056,
    AED: 0.044, CNY: 0.087, LKR: 3.6, NPR: 1.6, BDT: 1.3,
    PKR: 3.3, AUD: 0.018, CAD: 0.016, NZD: 0.02, CHF: 0.011,
    SEK: 0.12, NOK: 0.12, DKK: 0.082, TRY: 0.4, ZAR: 0.22,
    BRL: 0.062, MXN: 0.21, SAR: 0.045, QAR: 0.044, OMR: 0.0046,
    KWD: 0.0037,
    PHP: 0.68, RUB: 1.1, EGP: 0.58, ARS: 10, CZK: 0.28,
    PLN: 0.047, ILS: 0.044, TWD: 0.39, HKD: 0.094, KHR: 49,
    LAK: 260, MMK: 25, MAD: 0.12, KES: 1.6, HUF: 4.3,
    RON: 0.055, ISK: 1.7, PEN: 0.045, COP: 48, CLP: 11,
  };
  const estimatedAmount = perPersonEstimate * travelerCount * (currencyMultiplier[currencyCode] ?? 1);

  return {
    amount: Math.round(estimatedAmount),
    note: `Planning estimate for ${travelerCount} traveler(s) based on the activity category; confirm with the venue.`,
  };
}
