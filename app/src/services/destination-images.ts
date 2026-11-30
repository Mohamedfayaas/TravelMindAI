export interface DestinationImage {
  url: string;
  alt: string;
  attributionUrl?: string;
}

const curatedDestinationImages: Record<string, DestinationImage> = {
  chennai: {
    url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ee/Central_Railway_Station%2C_Chennai.jpg/960px-Central_Railway_Station%2C_Chennai.jpg',
    alt: 'Chennai Central railway station clock tower and facade',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:Central_Railway_Station,_Chennai.jpg',
  },
  madurai: {
    url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/13/Temple_Tank_and_Towers_%28224888508%29.jpg/960px-Temple_Tank_and_Towers_%28224888508%29.jpg',
    alt: 'Temple tank and Meenakshi Amman Temple gopurams in Madurai',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:Temple_Tank_and_Towers_(224888508).jpg',
  },
  ooty: {
    url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1f/Ooty_heritage_train_at_Mettupalayam_railway_station%2C_Thamilnadu.jpg/960px-Ooty_heritage_train_at_Mettupalayam_railway_station%2C_Thamilnadu.jpg',
    alt: 'Nilgiri Mountain Railway heritage train at Mettupalayam station on the Ooty route',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:Ooty_heritage_train_at_Mettupalayam_railway_station,_Thamilnadu.jpg',
  },
  dhanushkodi: {
    url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/75/Dhanushkodi_03.jpg/960px-Dhanushkodi_03.jpg',
    alt: 'Shoreline and sea at Dhanushkodi',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:Dhanushkodi_03.jpg',
  },
  rameswaram: {
    url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c8/Pamban_Bridge_Rameswaram_2024.jpg/960px-Pamban_Bridge_Rameswaram_2024.jpg',
    alt: 'Pamban sea bridge connecting Rameswaram Island to the mainland',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:Pamban_Bridge_Rameswaram_2024.jpg',
  },
  sivakasi: {
    url: 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/52/Bhadrakali_Amman%2C_Sivakasi5.jpg/960px-Bhadrakali_Amman%2C_Sivakasi5.jpg',
    alt: 'Bhadrakali Amman Temple in Sivakasi at sunset',
    attributionUrl: 'https://commons.wikimedia.org/wiki/File:Bhadrakali_Amman,_Sivakasi5.jpg',
  },
};

const imageCache = new Map<string, Promise<DestinationImage | null>>();

async function searchCommons(query: string): Promise<DestinationImage | null> {
  const url = new URL('https://commons.wikimedia.org/w/api.php');
  url.search = new URLSearchParams({
    action: 'query',
    generator: 'search',
    gsrsearch: query,
    gsrnamespace: '6',
    gsrlimit: '8',
    prop: 'imageinfo',
    iiprop: 'url',
    iiurlwidth: '800',
    format: 'json',
    origin: '*',
  }).toString();

  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 6000);

  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) return null;

    const data = await response.json();
    const pages = Object.values(
      data?.query?.pages ?? {}
    ) as Array<{
      index?: number;
      title?: string;
      imageinfo?: Array<{
        thumburl?: string;
        url?: string;
        descriptionurl?: string;
      }>;
    }>;
    const page = pages
      .filter((item) => /\.(jpe?g|png|webp)$/i.test(item.title ?? ''))
      .sort((left, right) => (left.index ?? 0) - (right.index ?? 0))[0];
    const imageInfo = page?.imageinfo?.[0];
    const imageUrl = imageInfo?.thumburl ?? imageInfo?.url;

    if (!imageUrl) return null;

    return {
      url: imageUrl,
      alt: page?.title?.replace(/^File:/, '') ?? query,
      attributionUrl: imageInfo?.descriptionurl,
    };
  } finally {
    window.clearTimeout(timeout);
  }
}

export function getDestinationImage(destination: string): Promise<DestinationImage | null> {
  const city = destination.split(',')[0].trim();
  const normalizedCity = city.toLocaleLowerCase();
  const curatedImage = Object.entries(curatedDestinationImages).find(([name]) =>
    normalizedCity.includes(name)
  )?.[1];

  if (curatedImage) return Promise.resolve(curatedImage);

  const cachedImage = imageCache.get(normalizedCity);
  if (cachedImage) return cachedImage;

  const imagePromise = (async () =>
    (await searchCommons(`${city} landmark`)) ??
    (await searchCommons(`${city} tourism`)))();
  imageCache.set(normalizedCity, imagePromise);
  return imagePromise;
}
