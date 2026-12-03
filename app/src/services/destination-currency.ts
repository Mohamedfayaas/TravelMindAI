export type CurrencyCode =
  | 'INR' | 'USD' | 'EUR' | 'GBP' | 'JPY' | 'KRW' | 'IDR' | 'VND'
  | 'THB' | 'SGD' | 'MYR' | 'AED' | 'CNY' | 'LKR' | 'NPR' | 'BDT'
  | 'PKR' | 'AUD' | 'CAD' | 'NZD' | 'CHF' | 'SEK' | 'NOK' | 'DKK'
  | 'TRY' | 'ZAR' | 'BRL' | 'MXN' | 'SAR' | 'QAR' | 'OMR' | 'KWD'
  | 'PHP' | 'RUB' | 'EGP' | 'ARS' | 'CZK' | 'PLN' | 'ILS' | 'TWD'
  | 'HKD' | 'KHR' | 'LAK' | 'MMK' | 'MAD' | 'KES' | 'HUF' | 'RON'
  | 'ISK' | 'PEN' | 'COP' | 'CLP';

const destinationCurrencyMarkers: Array<[CurrencyCode, string[]]> = [
  ['INR', ['india', 'tamil nadu', 'kerala', 'karnataka', 'chennai', 'coimbatore', 'madurai', 'nagercoil', 'tirunelveli', 'sivakasi', 'rajapalayam', 'bengaluru', 'bangalore', 'mumbai', 'delhi', 'hyderabad', 'kolkata', 'jaipur', 'goa', 'kochi', 'ooty', 'mysore', 'pune']],
  ['USD', ['united states', 'united states of america', 'usa', 'u s a', 'new york', 'los angeles', 'san francisco', 'chicago', 'miami', 'washington dc', 'california', 'texas']],
  ['GBP', ['united kingdom', 'great britain', 'england', 'scotland', 'wales', 'london', 'edinburgh', 'manchester']],
  ['EUR', ['france', 'paris', 'germany', 'berlin', 'munich', 'italy', 'rome', 'spain', 'madrid', 'barcelona', 'portugal', 'lisbon', 'netherlands', 'amsterdam', 'belgium', 'brussels', 'austria', 'vienna', 'greece', 'athens', 'ireland', 'dublin', 'finland', 'helsinki', 'croatia', 'estonia', 'latvia', 'lithuania', 'luxembourg', 'cyprus', 'slovakia', 'slovenia', 'malta']],
  ['JPY', ['japan', 'tokyo', 'kyoto', 'osaka']],
  ['KRW', ['south korea', 'republic of korea', 'seoul', 'busan']],
  ['IDR', ['indonesia', 'bali', 'jakarta']],
  ['VND', ['vietnam', 'viet nam', 'hanoi', 'ho chi minh']],
  ['THB', ['thailand', 'bangkok', 'phuket', 'chiang mai']],
  ['SGD', ['singapore']],
  ['MYR', ['malaysia', 'kuala lumpur', 'penang']],
  ['AED', ['united arab emirates', 'uae', 'dubai', 'abu dhabi']],
  ['CNY', ['china', 'beijing', 'shanghai']],
  ['LKR', ['sri lanka', 'colombo', 'kandy']],
  ['NPR', ['nepal', 'kathmandu']],
  ['BDT', ['bangladesh', 'dhaka']],
  ['PKR', ['pakistan', 'islamabad', 'lahore']],
  ['AUD', ['australia', 'sydney', 'melbourne', 'brisbane']],
  ['CAD', ['canada', 'toronto', 'vancouver', 'montreal']],
  ['NZD', ['new zealand', 'auckland', 'wellington']],
  ['CHF', ['switzerland', 'zurich', 'geneva']],
  ['SEK', ['sweden', 'stockholm']],
  ['NOK', ['norway', 'oslo']],
  ['DKK', ['denmark', 'copenhagen']],
  ['TRY', ['turkey', 'turkiye', 'istanbul']],
  ['ZAR', ['south africa', 'cape town', 'johannesburg']],
  ['BRL', ['brazil', 'rio de janeiro', 'sao paulo']],
  ['MXN', ['mexico', 'mexico city']],
  ['SAR', ['saudi arabia', 'riyadh', 'jeddah']],
  ['QAR', ['qatar', 'doha']],
  ['OMR', ['oman', 'muscat']],
  ['KWD', ['kuwait']],
  ['PHP', ['philippines', 'manila', 'cebu']],
  ['RUB', ['russia', 'moscow', 'saint petersburg']],
  ['EGP', ['egypt', 'cairo', 'alexandria']],
  ['ARS', ['argentina', 'buenos aires']],
  ['CZK', ['czechia', 'czech republic', 'prague']],
  ['PLN', ['poland', 'warsaw', 'krakow']],
  ['ILS', ['israel', 'jerusalem', 'tel aviv']],
  ['TWD', ['taiwan', 'taipei']],
  ['HKD', ['hong kong']],
  ['KHR', ['cambodia', 'phnom penh', 'siem reap']],
  ['LAK', ['laos', 'vientiane', 'luang prabang']],
  ['MMK', ['myanmar', 'burma', 'yangon']],
  ['MAD', ['morocco', 'marrakech', 'casablanca']],
  ['KES', ['kenya', 'nairobi']],
  ['HUF', ['hungary', 'budapest']],
  ['RON', ['romania', 'bucharest']],
  ['ISK', ['iceland', 'reykjavik']],
  ['PEN', ['peru', 'lima']],
  ['COP', ['colombia', 'bogota']],
  ['CLP', ['chile', 'santiago']],
];

const budgetProfiles: Record<CurrencyCode, { min: number; max: number; step: number; defaultBudget: number; presets: number[] }> = {
  INR: { min: 100, max: 500_000, step: 1_000, defaultBudget: 10_000, presets: [50_000, 100_000, 250_000, 500_000] },
  USD: { min: 100, max: 100_000, step: 10, defaultBudget: 2_000, presets: [1_000, 2_500, 5_000, 10_000] },
  EUR: { min: 100, max: 100_000, step: 10, defaultBudget: 2_000, presets: [1_000, 2_500, 5_000, 10_000] },
  GBP: { min: 100, max: 100_000, step: 10, defaultBudget: 2_000, presets: [1_000, 2_500, 5_000, 10_000] },
  JPY: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 250_000, presets: [100_000, 250_000, 500_000, 1_000_000] },
  KRW: { min: 10_000, max: 100_000_000, step: 10_000, defaultBudget: 2_500_000, presets: [1_000_000, 2_500_000, 5_000_000, 10_000_000] },
  IDR: { min: 100_000, max: 100_000_000, step: 100_000, defaultBudget: 10_000_000, presets: [5_000_000, 10_000_000, 25_000_000, 50_000_000] },
  VND: { min: 100_000, max: 100_000_000, step: 100_000, defaultBudget: 10_000_000, presets: [5_000_000, 10_000_000, 25_000_000, 50_000_000] },
  THB: { min: 1_000, max: 10_000_000, step: 100, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  SGD: { min: 100, max: 100_000, step: 10, defaultBudget: 2_000, presets: [1_000, 2_500, 5_000, 10_000] },
  MYR: { min: 100, max: 1_000_000, step: 10, defaultBudget: 10_000, presets: [5_000, 10_000, 25_000, 50_000] },
  AED: { min: 100, max: 100_000, step: 10, defaultBudget: 5_000, presets: [2_500, 5_000, 10_000, 25_000] },
  CNY: { min: 500, max: 10_000_000, step: 100, defaultBudget: 10_000, presets: [5_000, 10_000, 25_000, 50_000] },
  LKR: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 500_000, presets: [250_000, 500_000, 1_000_000, 2_500_000] },
  NPR: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 250_000, presets: [100_000, 250_000, 500_000, 1_000_000] },
  BDT: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 250_000, presets: [100_000, 250_000, 500_000, 1_000_000] },
  PKR: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 250_000, presets: [100_000, 250_000, 500_000, 1_000_000] },
  AUD: { min: 100, max: 100_000, step: 10, defaultBudget: 3_000, presets: [1_500, 3_000, 6_000, 12_000] },
  CAD: { min: 100, max: 100_000, step: 10, defaultBudget: 3_000, presets: [1_500, 3_000, 6_000, 12_000] },
  NZD: { min: 100, max: 100_000, step: 10, defaultBudget: 3_000, presets: [1_500, 3_000, 6_000, 12_000] },
  CHF: { min: 100, max: 100_000, step: 10, defaultBudget: 3_000, presets: [1_500, 3_000, 6_000, 12_000] },
  SEK: { min: 100, max: 1_000_000, step: 10, defaultBudget: 20_000, presets: [10_000, 20_000, 50_000, 100_000] },
  NOK: { min: 100, max: 1_000_000, step: 10, defaultBudget: 20_000, presets: [10_000, 20_000, 50_000, 100_000] },
  DKK: { min: 100, max: 1_000_000, step: 10, defaultBudget: 15_000, presets: [7_500, 15_000, 30_000, 75_000] },
  TRY: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  ZAR: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  BRL: { min: 100, max: 10_000_000, step: 100, defaultBudget: 10_000, presets: [5_000, 10_000, 25_000, 50_000] },
  MXN: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  SAR: { min: 100, max: 1_000_000, step: 10, defaultBudget: 7_500, presets: [5_000, 7_500, 15_000, 30_000] },
  QAR: { min: 100, max: 1_000_000, step: 10, defaultBudget: 7_500, presets: [5_000, 7_500, 15_000, 30_000] },
  OMR: { min: 100, max: 1_000_000, step: 10, defaultBudget: 750, presets: [500, 750, 1_500, 3_000] },
  KWD: { min: 100, max: 1_000_000, step: 10, defaultBudget: 750, presets: [500, 750, 1_500, 3_000] },
  PHP: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 100_000, presets: [50_000, 100_000, 250_000, 500_000] },
  RUB: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 100_000, presets: [50_000, 100_000, 250_000, 500_000] },
  EGP: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  ARS: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 500_000, presets: [250_000, 500_000, 1_000_000, 2_500_000] },
  CZK: { min: 100, max: 10_000_000, step: 100, defaultBudget: 25_000, presets: [10_000, 25_000, 50_000, 100_000] },
  PLN: { min: 100, max: 10_000_000, step: 100, defaultBudget: 10_000, presets: [5_000, 10_000, 25_000, 50_000] },
  ILS: { min: 100, max: 10_000_000, step: 100, defaultBudget: 5_000, presets: [2_500, 5_000, 10_000, 25_000] },
  TWD: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  HKD: { min: 100, max: 10_000_000, step: 100, defaultBudget: 15_000, presets: [7_500, 15_000, 30_000, 75_000] },
  KHR: { min: 10_000, max: 100_000_000, step: 10_000, defaultBudget: 10_000_000, presets: [5_000_000, 10_000_000, 25_000_000, 50_000_000] },
  LAK: { min: 10_000, max: 100_000_000, step: 10_000, defaultBudget: 10_000_000, presets: [5_000_000, 10_000_000, 25_000_000, 50_000_000] },
  MMK: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 500_000, presets: [250_000, 500_000, 1_000_000, 2_500_000] },
  MAD: { min: 1_000, max: 10_000_000, step: 100, defaultBudget: 25_000, presets: [10_000, 25_000, 50_000, 100_000] },
  KES: { min: 1_000, max: 10_000_000, step: 100, defaultBudget: 50_000, presets: [25_000, 50_000, 100_000, 250_000] },
  HUF: { min: 1_000, max: 100_000_000, step: 1_000, defaultBudget: 500_000, presets: [250_000, 500_000, 1_000_000, 2_500_000] },
  RON: { min: 100, max: 10_000_000, step: 100, defaultBudget: 10_000, presets: [5_000, 10_000, 25_000, 50_000] },
  ISK: { min: 1_000, max: 10_000_000, step: 1_000, defaultBudget: 250_000, presets: [100_000, 250_000, 500_000, 1_000_000] },
  PEN: { min: 100, max: 10_000_000, step: 100, defaultBudget: 10_000, presets: [5_000, 10_000, 25_000, 50_000] },
  COP: { min: 100_000, max: 100_000_000, step: 100_000, defaultBudget: 10_000_000, presets: [5_000_000, 10_000_000, 25_000_000, 50_000_000] },
  CLP: { min: 100_000, max: 100_000_000, step: 100_000, defaultBudget: 2_500_000, presets: [1_000_000, 2_500_000, 5_000_000, 10_000_000] },
};

const currencyNames: Record<CurrencyCode, string> = {
  INR: 'Indian Rupee', USD: 'US Dollar', EUR: 'Euro', GBP: 'Pound Sterling',
  JPY: 'Japanese Yen', KRW: 'South Korean Won', IDR: 'Indonesian Rupiah',
  VND: 'Vietnamese Dong', THB: 'Thai Baht', SGD: 'Singapore Dollar',
  MYR: 'Malaysian Ringgit', AED: 'UAE Dirham', CNY: 'Chinese Yuan',
  LKR: 'Sri Lankan Rupee', NPR: 'Nepalese Rupee', BDT: 'Bangladeshi Taka',
  PKR: 'Pakistani Rupee', AUD: 'Australian Dollar', CAD: 'Canadian Dollar',
  NZD: 'New Zealand Dollar', CHF: 'Swiss Franc', SEK: 'Swedish Krona',
  NOK: 'Norwegian Krone', DKK: 'Danish Krone', TRY: 'Turkish Lira',
  ZAR: 'South African Rand', BRL: 'Brazilian Real', MXN: 'Mexican Peso',
  SAR: 'Saudi Riyal', QAR: 'Qatari Riyal', OMR: 'Omani Rial', KWD: 'Kuwaiti Dinar',
  PHP: 'Philippine Peso', RUB: 'Russian Ruble', EGP: 'Egyptian Pound',
  ARS: 'Argentine Peso', CZK: 'Czech Koruna', PLN: 'Polish Zloty',
  ILS: 'Israeli New Shekel', TWD: 'New Taiwan Dollar', HKD: 'Hong Kong Dollar',
  KHR: 'Cambodian Riel', LAK: 'Lao Kip', MMK: 'Myanmar Kyat',
  MAD: 'Moroccan Dirham', KES: 'Kenyan Shilling', HUF: 'Hungarian Forint',
  RON: 'Romanian Leu', ISK: 'Icelandic Krona', PEN: 'Peruvian Sol',
  COP: 'Colombian Peso', CLP: 'Chilean Peso',
};

export function normalizeCurrencyCode(value: string | undefined): CurrencyCode {
  return value && Object.prototype.hasOwnProperty.call(budgetProfiles, value)
    ? value as CurrencyCode
    : 'INR';
}

export function getCurrencyCode(destination: string): CurrencyCode {
  const normalized = destination.toLocaleLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const padded = ` ${normalized} `;
  return destinationCurrencyMarkers.find(([, markers]) =>
    markers.some((marker) => padded.includes(` ${marker.toLocaleLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()} `)),
  )?.[0] ?? 'INR';
}

export function getCurrencyName(code: CurrencyCode): string {
  return currencyNames[code];
}

export function formatCurrency(amount: number, currencyCode: string): string {
  const code = normalizeCurrencyCode(currencyCode);
  return new Intl.NumberFormat(code === 'INR' ? 'en-IN' : 'en-US', {
    style: 'currency',
    currency: code,
    maximumFractionDigits: 0,
  }).format(amount);
}

export function getCurrencySymbol(currencyCode: string): string {
  const code = normalizeCurrencyCode(currencyCode);
  return new Intl.NumberFormat(code === 'INR' ? 'en-IN' : 'en-US', {
    style: 'currency',
    currency: code,
    maximumFractionDigits: 0,
  }).formatToParts(0).find((part) => part.type === 'currency')?.value ?? code;
}

export function getBudgetProfile(code: CurrencyCode) {
  return budgetProfiles[code];
}
