import { useEffect, useRef, useState } from 'react';
import { importLibrary, setOptions } from '@googlemaps/js-api-loader';
import { MapPin, LocateFixed } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { realtimeAPI } from '@/services/api';

type Location = {
  lat: number;
  lon: number;
  name?: string;
};

type Props = {
  location: Location;
  onLocationChange: (location: Location) => void;
};

type MapPoint = { lat: number; lng: number };
type MapClickEvent = { latLng?: { lat: () => number; lng: () => number } };
type GoogleMapInstance = {
  panTo: (point: MapPoint) => void;
  addListener: (event: string, handler: (event: MapClickEvent) => void) => void;
};
type GoogleMarkerInstance = {
  setPosition: (point: MapPoint) => void;
  setTitle: (title: string) => void;
};

const defaultZoom = 11;

export default function GoogleMapPanel({ location, onLocationChange }: Props) {
  const mapElement = useRef<HTMLDivElement>(null);
  const map = useRef<GoogleMapInstance | null>(null);
  const marker = useRef<GoogleMarkerInstance | null>(null);
  const [isReady, setIsReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const key = import.meta.env.VITE_GOOGLE_MAPS_API_KEY;
    if (!key) {
      setError('Add VITE_GOOGLE_MAPS_API_KEY to the app environment to enable Google Maps.');
      return;
    }

    let cancelled = false;
    setOptions({ key, v: 'weekly' });

    Promise.all([importLibrary('maps'), importLibrary('marker')]).then(([mapsLibrary, markerLibrary]) => {
      if (cancelled || !mapElement.current) return;
      const { Map } = mapsLibrary as unknown as { Map: new (element: HTMLElement, options: Record<string, unknown>) => GoogleMapInstance };
      const { Marker } = markerLibrary as unknown as { Marker: new (options: Record<string, unknown>) => GoogleMarkerInstance };
      map.current = new Map(mapElement.current, {
        center: { lat: location.lat, lng: location.lon },
        zoom: defaultZoom,
        mapTypeControl: true,
        streetViewControl: true,
        fullscreenControl: true,
      });
      marker.current = new Marker({
        map: map.current,
        position: { lat: location.lat, lng: location.lon },
        title: location.name || 'Selected location',
      });
      map.current.addListener('click', async (event: MapClickEvent) => {
        if (!event.latLng) return;
        const next = { lat: event.latLng.lat(), lon: event.latLng.lng() };
        const result = await realtimeAPI.reverseGeocode(next.lat, next.lon).catch(() => null);
        onLocationChange({ ...next, name: result?.normalized?.display_name });
      });
      setIsReady(true);
    }).catch(() => {
      if (!cancelled) setError('Google Maps could not be loaded. Check the API key and enabled APIs.');
    });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!map.current || !marker.current) return;
    const center = { lat: location.lat, lng: location.lon };
    map.current.panTo(center);
    marker.current.setPosition(center);
    marker.current.setTitle(location.name || 'Selected location');
  }, [location]);

  const useCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError('Location access is not supported by this browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        const result = await realtimeAPI.reverseGeocode(coords.latitude, coords.longitude).catch(() => null);
        onLocationChange({
          lat: coords.latitude,
          lon: coords.longitude,
          name: result?.normalized?.display_name,
        });
      },
      () => setError('Location permission was not granted.'),
    );
  };

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
        <div>
          <h2 className="flex items-center gap-2 font-semibold text-slate-900">
            <MapPin className="h-5 w-5 text-teal-600" /> Live map
          </h2>
          <p className="text-sm text-slate-500">
            {location.name || `${location.lat.toFixed(4)}, ${location.lon.toFixed(4)}`}
          </p>
        </div>
        <Button type="button" variant="outline" onClick={useCurrentLocation} disabled={!isReady}>
          <LocateFixed className="mr-2 h-4 w-4" /> Use my location
        </Button>
      </div>
      {error ? (
        <div className="flex min-h-72 items-center justify-center bg-slate-50 p-6 text-center text-sm text-slate-600">
          {error}
        </div>
      ) : (
        <div ref={mapElement} className="h-80 w-full bg-slate-100" aria-label="Interactive Google map" />
      )}
    </section>
  );
}