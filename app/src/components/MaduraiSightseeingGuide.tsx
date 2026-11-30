import { useMemo, useState } from 'react';
import { MapPin, Navigation, Clock, IndianRupee, Bus } from 'lucide-react';

type PlaceCategory = 'Temple' | 'History' | 'Nature' | 'Family' | 'Food';
type Plan = 'day1' | 'day2' | 'all';
type CategoryFilter = 'All' | PlaceCategory;

interface SightseeingPlace {
  id: string;
  name: string;
  category: PlaceCategory;
  distance: string;
  bestTime: string;
  hours: string;
  entry: string;
  highlight: string;
  mapQuery: string;
}

const places: SightseeingPlace[] = [
  {
    id: 'meenakshi',
    name: 'Meenakshi Amman Temple',
    category: 'Temple',
    distance: '0 km',
    bestTime: 'Early morning',
    hours: 'Pooja schedule changes; check the temple site',
    entry: 'General darshan is free; special darshan may cost extra',
    highlight: 'Temple tank, historic shrines and four famous outer gopurams.',
    mapQuery: 'Meenakshi Amman Temple, Madurai',
  },
  {
    id: 'thousand-pillars',
    name: 'Aayiram Kaal Mandapam',
    category: 'History',
    distance: 'Inside temple',
    bestTime: 'Morning',
    hours: 'Follows temple hours',
    entry: 'Check whether a separate hall/museum ticket applies',
    highlight: 'Sculpted pillars, musical pillars and temple exhibits.',
    mapQuery: 'Aayiram Kaal Mandapam, Madurai',
  },
  {
    id: 'koodal',
    name: 'Koodal Azhagar Temple',
    category: 'Temple',
    distance: '~1 km',
    bestTime: 'Morning pooja',
    hours: 'Morning/evening pooja slots; verify locally',
    entry: 'General darshan usually free',
    highlight: 'A historic Vishnu temple with a tall rajagopuram.',
    mapQuery: 'Koodal Azhagar Temple, Madurai',
  },
  {
    id: 'kazimar',
    name: 'Kazimar Periya Pallivasal',
    category: 'History',
    distance: '~1 km',
    bestTime: 'Outside prayer times',
    hours: 'Access depends on prayer schedule',
    entry: 'No entry ticket; follow mosque visitor guidance',
    highlight: 'One of Madurai’s oldest mosques, in the old city.',
    mapQuery: 'Kazimar Periya Pallivasal, Madurai',
  },
  {
    id: 'palace',
    name: 'Thirumalai Nayakkar Mahal',
    category: 'History',
    distance: '~1.5 km',
    bestTime: 'Late morning or evening show',
    hours: 'Check current gate hours; shows may run at 6:45 pm (English) and 8:15 pm (Tamil)',
    entry: 'Ticketed; current rates at the counter; show ticket may be separate',
    highlight: 'Grand arches, pillars and Nayak-era palace architecture.',
    mapQuery: 'Thirumalai Nayakkar Mahal, Madurai',
  },
  {
    id: 'gandhi',
    name: 'Gandhi Memorial Museum',
    category: 'History',
    distance: '~3.5 km',
    bestTime: 'Daytime',
    hours: 'Check current opening days and hours before visiting',
    entry: 'Confirm current museum fee at the venue',
    highlight: 'Freedom movement galleries, Gandhi memorabilia and historic palace.',
    mapQuery: 'Gandhi Memorial Museum, Madurai',
  },
  {
    id: 'st-marys',
    name: 'St. Mary’s Cathedral',
    category: 'History',
    distance: '~2.5 km',
    bestTime: 'Daylight, outside mass',
    hours: 'Service schedule may limit visitor access',
    entry: 'No ticket',
    highlight: 'Historic church with distinctive twin bell towers.',
    mapQuery: 'St Mary’s Cathedral, Madurai',
  },
  {
    id: 'teppakulam',
    name: 'Vandiyur Mariamman Teppakulam',
    category: 'Nature',
    distance: '~4 km',
    bestTime: 'Sunset',
    hours: 'Open public area; visit in daylight/evening',
    entry: 'No regular entry ticket listed',
    highlight: 'Large square temple tank; float festival is usually in Jan/Feb.',
    mapQuery: 'Vandiyur Mariamman Teppakulam, Madurai',
  },
  {
    id: 'thiruparankundram',
    name: 'Thiruparankundram Murugan Temple',
    category: 'Temple',
    distance: '~8 km south',
    bestTime: 'Morning or late afternoon',
    hours: 'Pooja timings vary',
    entry: 'General darshan usually free',
    highlight: 'Murugan’s rock-cut temple and one of his six abodes.',
    mapQuery: 'Thiruparankundram Murugan Temple, Madurai',
  },
  {
    id: 'samanar',
    name: 'Samanar Malai',
    category: 'Nature',
    distance: '~12 km',
    bestTime: 'Early morning; avoid hot midday',
    hours: 'Daylight visit recommended',
    entry: 'No regular ticket listed',
    highlight: 'Jain beds, inscriptions, rock carvings and hill views.',
    mapQuery: 'Samanar Hills, Keelakuyilkudi, Madurai',
  },
  {
    id: 'keeladi',
    name: 'Keezhadi Archaeological Museum',
    category: 'History',
    distance: '~14 km southeast',
    bestTime: 'Morning',
    hours: 'Confirm museum hours and weekly closure before travelling',
    entry: 'Confirm current ticket at the museum',
    highlight: 'Archaeological finds and exhibits on ancient Tamil life.',
    mapQuery: 'Keezhadi Archaeological Museum, Sivaganga',
  },
  {
    id: 'thirumohoor',
    name: 'Thirumohoor Kalamegaperumal Temple',
    category: 'Temple',
    distance: '~14 km northeast',
    bestTime: 'Morning',
    hours: 'Temple pooja schedule; verify locally',
    entry: 'General darshan usually free',
    highlight: 'Divya Desam temple known for its sculptures and architecture.',
    mapQuery: 'Thirumohoor Kalamegaperumal Temple, Madurai',
  },
  {
    id: 'azhagar',
    name: 'Azhagar Kovil',
    category: 'Temple',
    distance: '~21 km northeast',
    bestTime: 'Morning',
    hours: 'Temple pooja schedule; check return bus timings too',
    entry: 'General darshan usually free',
    highlight: 'Vishnu temple set among the Alagar Hills.',
    mapQuery: 'Azhagar Kovil, Madurai',
  },
  {
    id: 'pazhamudhir',
    name: 'Pazhamudhircholai',
    category: 'Temple',
    distance: '~25 km northeast',
    bestTime: 'Morning',
    hours: 'Check temple hours and hill-road access',
    entry: 'General darshan usually free',
    highlight: 'Murugan’s hill shrine surrounded by greenery.',
    mapQuery: 'Pazhamudhircholai Temple, Madurai',
  },
  {
    id: 'noopura',
    name: 'Noopura Ganga',
    category: 'Nature',
    distance: '~26 km northeast',
    bestTime: 'Morning',
    hours: 'Access and water flow can vary',
    entry: 'Check for current local charges',
    highlight: 'Hillside spring near Pazhamudhircholai; conditions are seasonal.',
    mapQuery: 'Noopura Ganga, Madurai',
  },
  {
    id: 'arittapatti',
    name: 'Arittapatti Jain Circuit',
    category: 'Nature',
    distance: '~25 km',
    bestTime: 'Early morning or winter afternoon',
    hours: 'Daylight visit recommended',
    entry: 'No regular ticket listed',
    highlight: 'Jain caves, inscriptions and rocky hill scenery.',
    mapQuery: 'Arittapatti Jain Circuit, Madurai',
  },
  {
    id: 'kutladampatti',
    name: 'Kutladampatti Falls',
    category: 'Nature',
    distance: '~30 km northwest',
    bestTime: 'Sep–Feb, depending on rainfall',
    hours: 'Check forest access and water conditions',
    entry: 'Gate/parking charges may apply',
    highlight: 'Forest setting and a roughly 2 km walk to the falls.',
    mapQuery: 'Kutladampatti Falls, Madurai',
  },
  {
    id: 'sirumalai',
    name: 'Sirumalai Hills',
    category: 'Nature',
    distance: '~90 km north',
    bestTime: 'Clear daylight; plan a full day',
    hours: 'Hill road is best travelled in daylight',
    entry: 'No standard sightseeing ticket; activities may cost extra',
    highlight: 'Forest viewpoints and an 18-hairpin hill drive.',
    mapQuery: 'Sirumalai Hills, Dindigul',
  },
  {
    id: 'kumbakkarai',
    name: 'Kumbakkarai Falls',
    category: 'Nature',
    distance: '~90 km northeast',
    bestTime: 'After rainfall, only when open and safe',
    hours: 'Check forest access before setting out',
    entry: 'Gate/parking charges may apply',
    highlight: 'Foothill waterfall near Periyakulam; allow most of the day.',
    mapQuery: 'Kumbakkarai Falls, Tamil Nadu',
  },
  {
    id: 'athisayam',
    name: 'Athisayam Theme Park',
    category: 'Family',
    distance: '~12–15 km northwest',
    bestTime: 'Full day',
    hours: 'Check operating days and hours',
    entry: 'Paid packages; current rates vary',
    highlight: 'Amusement and water rides for families.',
    mapQuery: 'Athisayam Theme Park, Paravai, Madurai',
  },
  {
    id: 'murugan-idli',
    name: 'Murugan Idli Shop',
    category: 'Food',
    distance: 'Central branch ~1 km',
    bestTime: 'Breakfast or tiffin',
    hours: 'Check branch hours',
    entry: 'No entry fee; roughly ₹120–250 per person',
    highlight: 'Idli, pongal, chutneys and filter coffee.',
    mapQuery: 'Murugan Idli Shop, West Masi Street, Madurai',
  },
  {
    id: 'konar-mess',
    name: 'Konar Mess',
    category: 'Food',
    distance: 'Central branch ~2 km',
    bestTime: 'Lunch or dinner',
    hours: 'Check the selected branch hours',
    entry: 'No entry fee; roughly ₹250–450 per person',
    highlight: 'Known for kari dosa and Madurai-style non-veg dishes.',
    mapQuery: 'Konar Mess, Madurai',
  },
  {
    id: 'amma-mess',
    name: 'Amma Mess',
    category: 'Food',
    distance: 'Tallakulam area ~3–4 km',
    bestTime: 'Lunch or dinner',
    hours: 'Check the selected branch hours',
    entry: 'No entry fee; roughly ₹300–500 per person',
    highlight: 'Popular Madurai non-veg meals.',
    mapQuery: 'Amma Mess, Tallakulam, Madurai',
  },
  {
    id: 'jigarthanda',
    name: 'Famous Jigarthanda',
    category: 'Food',
    distance: 'East Marret Street area ~1 km',
    bestTime: 'Afternoon snack',
    hours: 'Check the selected branch hours',
    entry: 'No entry fee; roughly ₹50–100 per cup',
    highlight: 'Madurai’s signature chilled jigarthanda dessert.',
    mapQuery: 'Famous Jigarthanda, East Marret Street, Madurai',
  },
];

const dayOneStops = ['meenakshi', 'koodal', 'palace', 'gandhi', 'teppakulam'];
const dayTwoStops = ['thirumohoor', 'azhagar', 'pazhamudhir', 'noopura'];
const categories: CategoryFilter[] = ['All', 'Temple', 'History', 'Nature', 'Family', 'Food'];

function createRouteUrl(stopIds: string[]): string {
  const stops = stopIds
    .map((id) => places.find((place) => place.id === id))
    .filter((place): place is SightseeingPlace => Boolean(place));
  const startsAtFirstStop = stops[0]?.id === 'meenakshi';
  const params = new URLSearchParams({
    api: '1',
    origin: startsAtFirstStop
      ? stops[0].mapQuery
      : 'Meenakshi Amman Temple, Madurai',
    destination: stops[stops.length - 1]?.mapQuery ?? 'Madurai',
    waypoints: stops
      .slice(startsAtFirstStop ? 1 : 0, -1)
      .map((place) => place.mapQuery)
      .join('|'),
    travelmode: 'driving',
  });
  return `https://www.google.com/maps/dir/?${params.toString()}`;
}

export function MaduraiSightseeingGuide() {
  const [plan, setPlan] = useState<Plan>('day1');
  const [category, setCategory] = useState<CategoryFilter>('All');
  const visiblePlaces = useMemo(() => {
    const stopIds = plan === 'day1' ? dayOneStops : plan === 'day2' ? dayTwoStops : null;
    return places.filter(
      (place) =>
        (!stopIds || stopIds.includes(place.id)) &&
        (category === 'All' || place.category === category)
    );
  }, [category, plan]);
  const routeUrl = plan === 'day1' ? createRouteUrl(dayOneStops) : createRouteUrl(dayTwoStops);

  return (
    <section className="rounded-2xl border border-teal-100 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-950">Madurai Sightseeing Planner</h2>
          <p className="mt-1 text-sm text-slate-600">
            Curated local stops, grouped into practical routes. Distances are approximate from the Meenakshi Temple area.
          </p>
        </div>
        {plan !== 'all' && (
          <a
            href={routeUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 self-start rounded-xl bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
          >
            <Navigation className="h-4 w-4" />
            Open route in Maps
          </a>
        )}
      </div>

      <div className="mt-5 flex flex-wrap gap-2" aria-label="Sightseeing plan">
        {([
          ['day1', '1-day city route'],
          ['day2', 'Day 2 — Alagar Hills'],
          ['all', 'Explore all places'],
        ] as const).map(([value, label]) => (
          <button
            key={value}
            type="button"
            aria-pressed={plan === value}
            onClick={() => setPlan(value)}
            className={`rounded-full border px-3 py-1.5 text-sm font-medium ${
              plan === value
                ? 'border-teal-700 bg-teal-700 text-white'
                : 'border-slate-200 text-slate-700 hover:border-teal-300'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap gap-2" aria-label="Filter by place type">
        {categories.map((item) => (
          <button
            key={item}
            type="button"
            aria-pressed={category === item}
            onClick={() => setCategory(item)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
              category === item
                ? 'bg-slate-100 text-slate-950'
                : 'text-slate-500 hover:bg-slate-50'
            }`}
          >
            {item}
          </button>
        ))}
      </div>

      {plan !== 'all' && (
        <div className="mt-4 flex flex-wrap gap-x-5 gap-y-1 rounded-xl bg-teal-50 p-3 text-sm text-teal-900">
          <span className="inline-flex items-center gap-1.5">
            <Bus className="h-4 w-4" />
            Local travel: {plan === 'day1' ? '₹250–600' : '₹500–1,200'} per person by bus/shared auto
          </span>
          <span className="inline-flex items-center gap-1.5">
            <IndianRupee className="h-4 w-4" />
            Food: {plan === 'day1' ? '₹400–800' : '₹450–850'} per person
          </span>
        </div>
      )}

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {visiblePlaces.map((place) => (
          <article key={place.id} className="rounded-xl border border-slate-200 p-4">
            <div className="flex items-start justify-between gap-2">
              <h3 className="font-semibold text-slate-900">{place.name}</h3>
              <span className="shrink-0 rounded-full bg-slate-100 px-2 py-1 text-xs text-slate-600">
                {place.category}
              </span>
            </div>
            <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-500">
              <MapPin className="h-3.5 w-3.5" />
              {place.distance} from city centre · Best: {place.bestTime}
            </p>
            <p className="mt-2 text-sm text-slate-700">{place.highlight}</p>
            <p className="mt-2 text-xs text-slate-600">
              <Clock className="mr-1 inline h-3.5 w-3.5" />
              {place.hours}
            </p>
            <p className="mt-1 text-xs text-slate-600">{place.entry}</p>
            <a
              href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(place.mapQuery)}`}
              target="_blank"
              rel="noreferrer"
              aria-label={`Open Google Maps for ${place.name}`}
              className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-teal-700 hover:underline"
            >
              <MapPin className="h-4 w-4" />
              Open in Google Maps
            </a>
          </article>
        ))}
        {visiblePlaces.length === 0 && (
          <p className="text-sm text-slate-500">No places match this filter for the selected route.</p>
        )}
      </div>

      <p className="mt-4 text-xs text-slate-500">
        Temple schedules, museum tickets, waterfall access and restaurant hours can change. Confirm with the venue before travelling; estimates exclude accommodation and outstation taxi fares.
      </p>
    </section>
  );
}
