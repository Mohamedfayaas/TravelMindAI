export interface DestinationInterestSet {
  id: string;
  label: string;
  interests: string[];
}

const destinationInterestSets: Array<{
  country: string;
  markers: string[];
  interests: string[];
}> = [
  {
    country: 'India',
    markers: ['india', 'tamil nadu', 'kerala', 'karnataka', 'chennai', 'coimbatore', 'madurai', 'nagercoil', 'tirunelveli', 'mumbai', 'delhi', 'bengaluru', 'bangalore', 'jaipur', 'goa', 'kochi', 'ooty', 'mysore', 'pune'],
    interests: ['Temples & heritage', 'Hill stations', 'Beaches & islands', 'Wildlife safaris', 'Backwaters', 'Indian food trails'],
  },
  {
    country: 'Japan',
    markers: ['japan', 'tokyo', 'kyoto', 'osaka'],
    interests: ['Temples & shrines', 'Anime & pop culture', 'Onsen & hot springs', 'Cherry blossoms', 'Japanese food markets', 'Scenic rail journeys'],
  },
  {
    country: 'France',
    markers: ['france', 'paris', 'nice', 'lyon', 'marseille'],
    interests: ['Art & museums', 'Historic chateaux', 'French food & cafes', 'Wine regions', 'Riviera beaches', 'Fashion & shopping'],
  },
  {
    country: 'United States',
    markers: ['united states', 'united states of america', 'usa', 'new york', 'los angeles', 'san francisco', 'chicago', 'miami', 'washington dc', 'california', 'texas'],
    interests: ['National parks', 'City landmarks', 'Theme parks', 'Road trips', 'Live sports', 'Live music'],
  },
  {
    country: 'United Kingdom',
    markers: ['united kingdom', 'great britain', 'uk', 'england', 'scotland', 'wales', 'london', 'edinburgh', 'manchester'],
    interests: ['Castles & palaces', 'Museums & galleries', 'Theatre & live shows', 'Countryside walks', 'Historic pubs', 'Football experiences'],
  },
  {
    country: 'Italy',
    markers: ['italy', 'rome', 'venice', 'florence', 'milan', 'naples'],
    interests: ['Roman ruins', 'Renaissance art', 'Italian food experiences', 'Coastal villages', 'Historic churches', 'Vineyards'],
  },
  {
    country: 'Spain',
    markers: ['spain', 'madrid', 'barcelona', 'seville', 'valencia', 'granada'],
    interests: ['Architecture & Gaudi', 'Tapas & food markets', 'Flamenco shows', 'Mediterranean beaches', 'Historic old towns', 'Football experiences'],
  },
  {
    country: 'Indonesia',
    markers: ['indonesia', 'bali', 'jakarta', 'yogyakarta'],
    interests: ['Island beaches', 'Temples & heritage', 'Volcano trekking', 'Rice terraces', 'Snorkelling & diving', 'Indonesian food'],
  },
  {
    country: 'Thailand',
    markers: ['thailand', 'bangkok', 'phuket', 'chiang mai', 'krabi'],
    interests: ['Buddhist temples', 'Island hopping', 'Thai street food', 'Night markets', 'Elephant sanctuaries', 'Snorkelling & diving'],
  },
  {
    country: 'Australia',
    markers: ['australia', 'sydney', 'melbourne', 'brisbane', 'perth'],
    interests: ['Great Barrier Reef', 'Wildlife encounters', 'Coastal walks', 'Outback adventures', 'Surf beaches', 'Food & coffee culture'],
  },
  {
    country: 'New Zealand',
    markers: ['new zealand', 'auckland', 'wellington', 'queenstown', 'christchurch'],
    interests: ['Mountain hikes', 'Adventure sports', 'Fjord cruises', 'Maori culture', 'Lake activities', 'Wildlife watching'],
  },
  {
    country: 'Canada',
    markers: ['canada', 'toronto', 'vancouver', 'montreal', 'banff'],
    interests: ['National parks', 'Mountain scenery', 'Wildlife watching', 'Lakes & canoeing', 'City food tours', 'Winter sports'],
  },
  {
    country: 'Germany',
    markers: ['germany', 'berlin', 'munich', 'hamburg', 'frankfurt'],
    interests: ['Castles & palaces', 'History museums', 'Beer gardens', 'Scenic rail journeys', 'Forest hikes', 'Christmas markets'],
  },
  {
    country: 'United Arab Emirates',
    markers: ['united arab emirates', 'uae', 'dubai', 'abu dhabi'],
    interests: ['Desert safaris', 'Modern architecture', 'Beach clubs', 'Traditional souks', 'Theme parks', 'Luxury shopping'],
  },
  {
    country: 'Vietnam',
    markers: ['vietnam', 'viet nam', 'hanoi', 'ho chi minh', 'da nang'],
    interests: ['Street food tours', 'Historic old towns', 'Rice terraces', 'Coastal beaches', 'Cave adventures', 'River cruises'],
  },
  {
    country: 'Singapore',
    markers: ['singapore'],
    interests: ['Hawker food centres', 'Gardens & nature', 'City viewpoints', 'Museums', 'Family attractions', 'Shopping districts'],
  },
  {
    country: 'Malaysia',
    markers: ['malaysia', 'kuala lumpur', 'penang', 'langkawi'],
    interests: ['Street food trails', 'Island beaches', 'Rainforest walks', 'Cultural heritage', 'Cave temples', 'Night markets'],
  },
  {
    country: 'Switzerland',
    markers: ['switzerland', 'zurich', 'geneva', 'interlaken', 'lucerne'],
    interests: ['Alpine hikes', 'Scenic train routes', 'Mountain lakes', 'Ski resorts', 'Old town walks', 'Chocolate experiences'],
  },
  {
    country: 'Greece',
    markers: ['greece', 'athens', 'santorini', 'crete', 'mykonos'],
    interests: ['Ancient ruins', 'Island beaches', 'Greek food experiences', 'Boat trips', 'Sunset viewpoints', 'Historic villages'],
  },
  {
    country: 'Portugal',
    markers: ['portugal', 'lisbon', 'porto', 'algarve'],
    interests: ['Coastal viewpoints', 'Historic trams', 'Local food & pastries', 'Wine cellars', 'Beach towns', 'Historic architecture'],
  },
  {
    country: 'China',
    markers: ['china', 'beijing', 'shanghai', 'chengdu', 'xian'],
    interests: ['Ancient landmarks', 'Historic gardens', 'Local food markets', 'Mountain scenery', 'Museums', 'City skylines'],
  },
  {
    country: 'Sri Lanka',
    markers: ['sri lanka', 'colombo', 'kandy', 'galle', 'ella'],
    interests: ['Tea country journeys', 'Wildlife safaris', 'Ancient temples', 'Train journeys', 'Surf beaches', 'Spice & food tours'],
  },
  {
    country: 'Nepal',
    markers: ['nepal', 'kathmandu', 'pokhara', 'everest'],
    interests: ['Mountain trekking', 'Himalayan viewpoints', 'Buddhist heritage', 'Wildlife safaris', 'Lakes & boating', 'Local food'],
  },
  {
    country: 'Mexico',
    markers: ['mexico', 'mexico city', 'cancun', 'oaxaca'],
    interests: ['Mayan ruins', 'Cenotes & swimming', 'Street food tours', 'Colonial towns', 'Beach resorts', 'Local markets'],
  },
  {
    country: 'Brazil',
    markers: ['brazil', 'rio de janeiro', 'sao paulo', 'iguazu'],
    interests: ['Rainforest experiences', 'Beach culture', 'Waterfalls', 'Samba & live music', 'City landmarks', 'Food markets'],
  },
  {
    country: 'South Africa',
    markers: ['south africa', 'cape town', 'johannesburg', 'kruger'],
    interests: ['Safari wildlife', 'Coastal drives', 'Mountain hikes', 'Winelands', 'Local history', 'Beaches'],
  },
  {
    country: 'Turkey',
    markers: ['turkey', 'turkiye', 'istanbul', 'cappadocia', 'antalya'],
    interests: ['Historic mosques', 'Ancient ruins', 'Bazaar shopping', 'Hot-air balloon rides', 'Turkish food', 'Coastal towns'],
  },
  {
    country: 'Morocco',
    markers: ['morocco', 'marrakech', 'casablanca', 'fes'],
    interests: ['Medina markets', 'Desert excursions', 'Historic palaces', 'Atlas mountain hikes', 'Moroccan food', 'Coastal towns'],
  },
  {
    country: 'Philippines',
    markers: ['philippines', 'manila', 'cebu', 'palawan', 'boracay'],
    interests: ['Island hopping', 'Snorkelling & diving', 'White-sand beaches', 'Waterfalls', 'Local food', 'Historic districts'],
  },
  {
    country: 'Saudi Arabia',
    markers: ['saudi arabia', 'riyadh', 'jeddah', 'alula'],
    interests: ['Desert landscapes', 'Historic heritage sites', 'Red Sea activities', 'Modern city landmarks', 'Local food', 'Traditional markets'],
  },
  {
    country: 'Taiwan',
    markers: ['taiwan', 'taipei', 'kaohsiung', 'tainan'],
    interests: ['Night markets', 'Mountain trails', 'Hot springs', 'Temples & heritage', 'Tea experiences', 'Coastal scenery'],
  },
  {
    country: 'Kenya',
    markers: ['kenya', 'nairobi', 'masai mara', 'mombasa'],
    interests: ['Safari wildlife', 'National parks', 'Coastal beaches', 'Cultural experiences', 'Mountain hikes', 'Local food'],
  },
  {
    country: 'Egypt',
    markers: ['egypt', 'cairo', 'luxor', 'alexandria'],
    interests: ['Ancient temples', 'Pyramids & archaeology', 'Nile cruises', 'Desert experiences', 'Museums', 'Local bazaars'],
  },
  {
    country: 'South Korea',
    markers: ['south korea', 'republic of korea', 'seoul', 'busan'],
    interests: ['K-pop & entertainment', 'Palaces & heritage', 'Korean food markets', 'Beauty & shopping', 'Hiking trails', 'Coastal experiences'],
  },
];

function normalize(value: string): string {
  return value.toLocaleLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
}

export function getPlannerInterestSelections(
  experiencePreferences: readonly string[],
  availableInterests: readonly string[],
): string[] {
  const keywordsByPreference: Record<string, string[]> = {
    local_food: ['food', 'cuisine', 'culinary', 'market'],
    nature: ['nature', 'wildlife', 'outdoor', 'scenic', 'landscape', 'garden', 'park'],
    history: ['history', 'heritage', 'historic', 'ruins', 'temple', 'castle', 'museum'],
    architecture: ['architecture', 'heritage', 'historic', 'temple', 'castle'],
    photography: ['photography', 'scenic', 'viewpoint', 'landscape'],
    hidden_gems: ['hidden gem', 'local experience', 'neighbourhood', 'neighborhood'],
    wellness: ['wellness', 'spa', 'hot spring', 'onsen', 'serene', 'relaxation'],
    nightlife: ['nightlife', 'live music', 'theatre', 'theater', 'night market'],
    shopping: ['shopping', 'market', 'craft', 'fashion', 'souk'],
  };

  const normalizedOptions = availableInterests.map((interest) => ({
    interest,
    normalized: normalize(interest),
  }));
  const selected = new Set<string>();

  for (const preference of experiencePreferences) {
    for (const keyword of keywordsByPreference[preference] ?? []) {
      const option = normalizedOptions.find(({ normalized }) => normalized.includes(normalize(keyword)));
      if (option) {
        selected.add(option.interest);
        break;
      }
    }
  }

  return [...selected];
}

export function getDestinationInterestSet(destination: string): DestinationInterestSet | null {
  const paddedDestination = ` ${normalize(destination)} `;
  const match = destinationInterestSets.find(({ markers }) =>
    markers.some((marker) => paddedDestination.includes(` ${normalize(marker)} `)),
  );
  if (match) {
    return { id: match.country, label: match.country, interests: match.interests };
  }

  const destinationLabel = destination.trim();
  if (!destinationLabel) return null;

  return {
    id: `destination:${normalize(destinationLabel)}`,
    label: destinationLabel,
    interests: [
      'Local food & markets',
      'Cultural heritage & architecture',
      'Nature & scenic places',
      'Local crafts & shopping',
      'Outdoor adventures',
      'Hidden gems & local experiences',
    ],
  };
}
