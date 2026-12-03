import type { Activity } from "@/types";

export interface ImportantPlaceCandidate {
  id?: string;
  name: string;
  category: string;
  address?: string | null;
  lat?: number | null;
  lon?: number | null;
  distance_meters?: number;
  map_url: string;
  source?: string;
}

export function getItineraryPlaceCandidates(
  activities: Activity[],
): ImportantPlaceCandidate[] {
  return activities.flatMap((activity) => {
    const location = activity.location;
    if (
      !location ||
      !location.map_url ||
      location.source !== "OpenStreetMap" ||
      activity.type === "food" ||
      activity.type === "transit"
    ) {
      return [];
    }

    return [{
      id: activity.id,
      name: location.name,
      category: location.category || "Tourist attraction",
      address: location.address,
      lat: location.lat,
      lon: location.lng,
      map_url: location.map_url,
      source: location.source,
    }];
  });
}

const chennaiCenter = { lat: 13.0827, lon: 80.2707 };
const kanyakumariCenter = { lat: 8.0883, lon: 77.5385 };
const thoothukudiCenter = { lat: 8.8050, lon: 78.1450 };

const chennaiHighlights = [
  "Kapaleeshwarar Temple",
  "Marina Beach",
  "Fort St George",
  "San Thome Basilica",
  "Government Museum",
  "Valluvar Kottam",
  "MGR Memorial",
];

const curatedChennaiLandmarks: Array<
  Omit<ImportantPlaceCandidate, "distance_meters"> & { lat: number; lon: number }
> = [
  { id: "chennai-kapaleeshwarar-temple", name: "Kapaleeshwarar Temple", category: "Place of worship", address: "CP Koil Street, Mylapore, Chennai, Tamil Nadu 600004", lat: 13.0334336, lon: 80.2686960, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-marina-beach", name: "Marina Beach", category: "Tourist attraction", address: "Marina Beach, Chennai, Tamil Nadu", lat: 13.0532752, lon: 80.2833106, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-fort-st-george", name: "Fort St George", category: "Historic site", address: "Rajaji Salai, Chennai, Tamil Nadu 600009", lat: 13.0798617, lon: 80.2846692, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-san-thome-basilica", name: "San Thome Basilica", category: "Place of worship", address: "12, Rosary Church Road, Santhome, Chennai, Tamil Nadu 600004", lat: 13.0335889, lon: 80.2777851, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-government-museum", name: "Government Museum", category: "Museum", address: "Pantheon Road, Chennai, Tamil Nadu 600008", lat: 13.0712808, lon: 80.2570433, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-valluvar-kottam", name: "Valluvar Kottam", category: "Historic site", address: "Valluvar Kottam High Road, Chennai, Tamil Nadu 600034", lat: 13.0538791, lon: 80.2421911, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-mgr-memorial", name: "MGR Memorial", category: "Historic site", address: "Kamarajar Salai, Chennai, Tamil Nadu 600005", lat: 13.0642744, lon: 80.2853155, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-guindy-national-park", name: "Guindy National Park", category: "Nature reserve", address: "Guindy, Chennai, Tamil Nadu", lat: 13.0000050, lon: 80.2280448, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-birla-planetarium", name: "Birla Planetarium", category: "Museum", address: "Lake View Road, Chennai, Tamil Nadu 600085", lat: 13.0119591, lon: 80.2440161, map_url: "", source: "TravelMind curated coordinates" },
  { id: "chennai-elliots-beach", name: "Elliot's Beach", category: "Tourist attraction", address: "Elliot's Beach Promenade, Chennai, Tamil Nadu 600090", lat: 12.9969493, lon: 80.2708706, map_url: "", source: "TravelMind curated coordinates" },
];

const kanyakumariHighlights = [
  "Vivekananda Rock Memorial",
  "Thiruvalluvar Statue",
  "Gandhi Memorial Mandapam",
  "Our Lady of Ransom Church",
  "Vattakottai Fort",
  "Suchindram Thanumalayan Temple",
  "Udayagiri Fort",
  "Padmanabhapuram Palace",
  "Mathur Aqueduct",
  "Thirparappu Waterfalls",
];

const curatedKanyakumariLandmarks: Array<
  Omit<ImportantPlaceCandidate, "distance_meters"> & { lat: number; lon: number }
> = [
  { id: "kanyakumari-vivekananda-rock", name: "Vivekananda Rock Memorial", category: "Historic site", address: "Kanyakumari, Kanniyakumari, Tamil Nadu 629702", lat: 8.0783202, lon: 77.5549562, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-thiruvalluvar-statue", name: "Thiruvalluvar Statue", category: "Historic site", address: "Sannathi Street, Vavaturai, Kanyakumari, Tamil Nadu 629702", lat: 8.0777532, lon: 77.5539955, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-gandhi-memorial", name: "Gandhi Memorial Mandapam", category: "Historic site", address: "Kanyakumari, Kanniyakumari, Tamil Nadu", lat: 8.0787439, lon: 77.5499525, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-our-lady-of-ransom", name: "Our Lady of Ransom Church", category: "Place of worship", address: "Kanyakumari, Kanniyakumari, Tamil Nadu", lat: 8.0854679, lon: 77.5524574, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-vattakottai-fort", name: "Vattakottai Fort", category: "Historic site", address: "Vattakottai, Kanniyakumari, Tamil Nadu", lat: 8.1257586, lon: 77.5649735, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-suchindram-temple", name: "Suchindram Thanumalayan Temple", category: "Place of worship", address: "Suchindram, Kanniyakumari, Tamil Nadu", lat: 8.1547819, lon: 77.4652933, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-udayagiri-fort", name: "Udayagiri Fort", category: "Historic site", address: "Puliyurkurichi, Kanniyakumari, Tamil Nadu 629175", lat: 8.2413821, lon: 77.3382352, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-padmanabhapuram-palace", name: "Padmanabhapuram Palace", category: "Historic site", address: "South Car Street, Padmanabhapuram, Kanniyakumari, Tamil Nadu 629175", lat: 8.2506611, lon: 77.3271010, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-mathur-aqueduct", name: "Mathur Aqueduct", category: "Tourist attraction", address: "CSI Church Road, Mathur, Kanniyakumari, Tamil Nadu 629177", lat: 8.3361488, lon: 77.2945065, map_url: "", source: "TravelMind curated coordinates" },
  { id: "kanyakumari-thirparappu-falls", name: "Thirparappu Waterfalls", category: "Tourist attraction", address: "Thirparappu, Kanniyakumari, Tamil Nadu", lat: 8.3913320, lon: 77.2593978, map_url: "", source: "TravelMind curated coordinates" },
];

const thoothukudiHighlights = [
  "Our Lady of Snows",
  "Roche Park",
  "Muthu Nagar New Beach",
  "Thoothukudi Harbour Beach",
  "Tiruchendur Murugan Temple",
  "Arulmigu Mutharamman Temple",
  "Holy Cross Catholic Church",
  "Manappadu Beach",
  "Kayalpattinam Beach",
];

const curatedThoothukudiLandmarks: Array<
  Omit<ImportantPlaceCandidate, "distance_meters"> & { lat: number; lon: number }
> = [
  { id: "thoothukudi-our-lady-of-snows", name: "Our Lady of Snows Shrine Basilica", category: "Place of worship", address: "Kerocope Street, Thoothukudi, Tamil Nadu 628001", lat: 8.7994684, lon: 78.1566656, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-roche-park", name: "Roche Park", category: "Park", address: "Thoothukudi, Tamil Nadu 628001", lat: 8.7866427, lon: 78.1598526, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-muthu-nagar-beach", name: "Muthu Nagar New Beach", category: "Tourist attraction", address: "Thoothukudi, Tamil Nadu 628001", lat: 8.8075229, lon: 78.1622319, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-harbour-beach", name: "Thoothukudi Harbour Beach", category: "Tourist attraction", address: "Tuticorin Port, Thoothukudi, Tamil Nadu 628001", lat: 8.7444267, lon: 78.1706155, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-tiruchendur-temple", name: "Tiruchendur Murugan Temple", category: "Place of worship", address: "Sannathi Street, Tiruchendur, Thoothukudi, Tamil Nadu 628215", lat: 8.4960278, lon: 78.1291944, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-mutharamman-temple", name: "Arulmigu Mutharamman Temple", category: "Place of worship", address: "Kulasekarapattinam, Tiruchendur, Thoothukudi, Tamil Nadu", lat: 8.400191, lon: 78.053671, map_url: "https://www.google.com/maps/search/?api=1&query=8.400191%2C78.053671", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-manapad-holy-cross", name: "Holy Cross Catholic Church, Manapad", category: "Place of worship", address: "Manapad Beach Road, Manappadu, Thoothukudi, Tamil Nadu 628206", lat: 8.3730059, lon: 78.0649625, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-manapad-beach", name: "Manappadu Beach", category: "Tourist attraction", address: "Manappadu, Tiruchendur, Thoothukudi, Tamil Nadu", lat: 8.3702857, lon: 78.0569847, map_url: "", source: "TravelMind curated coordinates" },
  { id: "thoothukudi-kayalpattinam-beach", name: "Kayalpattinam Beach", category: "Tourist attraction", address: "Kayalpattinam, Tiruchendur, Thoothukudi, Tamil Nadu 628204", lat: 8.5655707, lon: 78.1336728, map_url: "", source: "TravelMind curated coordinates" },
];

const landmarkCategories = [
  "tourist attraction",
  "historic site",
  "museum",
  "art gallery",
  "place of worship",
  "nature reserve",
  "park",
  "theme park",
];

function normalizeName(name: string): string {
  return name.toLowerCase().replace(/[^a-z0-9]/g, "");
}

function hasExactCoordinates<T extends ImportantPlaceCandidate>(
  place: T,
): place is T & { lat: number; lon: number } {
  return (
    typeof place.lat === "number" &&
    Number.isFinite(place.lat) &&
    place.lat >= -90 &&
    place.lat <= 90 &&
    typeof place.lon === "number" &&
    Number.isFinite(place.lon) &&
    place.lon >= -180 &&
    place.lon <= 180
  );
}

function distanceFromCenter(
  lat: number,
  lon: number,
  center: { lat: number; lon: number },
): number {
  const radians = (degrees: number) => (degrees * Math.PI) / 180;
  const deltaLat = radians(lat - center.lat);
  const deltaLon = radians(lon - center.lon);
  const centerLat = radians(center.lat);
  const placeLat = radians(lat);
  const haversine =
    Math.sin(deltaLat / 2) ** 2 +
    Math.cos(centerLat) * Math.cos(placeLat) * Math.sin(deltaLon / 2) ** 2;
  return Math.round(6_371_000 * 2 * Math.atan2(Math.sqrt(haversine), Math.sqrt(1 - haversine)));
}

export function getImportantPlaces(
  places: ImportantPlaceCandidate[],
  destination: string,
): (ImportantPlaceCandidate & { lat: number; lon: number })[] {
  const mappedLandmarks = places
    .filter((place) =>
      landmarkCategories.some((category) => place.category.toLowerCase().includes(category)),
    )
    .filter(hasExactCoordinates);
  const normalizedDestination = normalizeName(destination);
  const isChennai = normalizedDestination.includes("chennai");
  const isKanyakumari = ["kanyakumari", "kanniyakumari", "capecomorin"].some((name) =>
    normalizedDestination.includes(name),
  );
  const isThoothukudi = ["thoothukudi", "tuticorin", "tuticorn"].some((name) =>
    normalizedDestination.includes(name),
  );
  const destinationLandmarks = isChennai
    ? curatedChennaiLandmarks
    : isKanyakumari
      ? curatedKanyakumariLandmarks
      : isThoothukudi
        ? curatedThoothukudiLandmarks
        : [];
  const destinationCenter = isChennai
    ? chennaiCenter
    : isKanyakumari
      ? kanyakumariCenter
      : thoothukudiCenter;
  const destinationHighlights = isChennai
    ? chennaiHighlights
    : isKanyakumari
      ? kanyakumariHighlights
      : thoothukudiHighlights;
  const seenNames = new Set<string>();
  const seenCoordinates = new Set<string>();
  const distinctLandmarks = mappedLandmarks.filter((place) => {
    const name = normalizeName(place.name);
    const coordinates = `${place.lat.toFixed(6)},${place.lon.toFixed(6)}`;
    if (seenNames.has(name) || seenCoordinates.has(coordinates)) return false;
    seenNames.add(name);
    seenCoordinates.add(coordinates);
    return true;
  });
  let result = distinctLandmarks;

  if (destinationLandmarks.length > 0) {
    const curatedLandmarks = destinationLandmarks
      .filter((place) => !seenNames.has(normalizeName(place.name)))
      .filter((place) => !seenCoordinates.has(`${place.lat.toFixed(6)},${place.lon.toFixed(6)}`))
      .map((place) => ({
        ...place,
        distance_meters: distanceFromCenter(place.lat, place.lon, destinationCenter),
      }));
    result = [...distinctLandmarks, ...curatedLandmarks];
  }

  return result
    .sort((left, right) => {
      if (destinationLandmarks.length > 0) {
        const leftName = normalizeName(left.name);
        const rightName = normalizeName(right.name);
        const leftPriority = destinationHighlights.findIndex((name) =>
          leftName.includes(normalizeName(name)),
        );
        const rightPriority = destinationHighlights.findIndex((name) =>
          rightName.includes(normalizeName(name)),
        );
        const leftRank = leftPriority < 0 ? destinationHighlights.length : leftPriority;
        const rightRank = rightPriority < 0 ? destinationHighlights.length : rightPriority;
        if (leftRank !== rightRank) return leftRank - rightRank;
      }

      if (left.distance_meters == null) return right.distance_meters == null ? 0 : 1;
      if (right.distance_meters == null) return -1;
      return left.distance_meters - right.distance_meters;
    })
    .slice(0, 10);
}
