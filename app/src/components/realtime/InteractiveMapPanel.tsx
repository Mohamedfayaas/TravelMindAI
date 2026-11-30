import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, useMap, useMapEvents } from 'react-leaflet';
import { MapPin, LocateFixed, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { realtimeAPI } from '@/services/api';
import 'leaflet/dist/leaflet.css';

type Location = {
  lat: number;
  lon: number;
  name?: string;
};

type Props = {
  location: Location;
  onLocationChange: (location: Location) => void;
};

type MapInteractionProps = {
  location: Location;
  onMapSettled: (location: Pick<Location, 'lat' | 'lon'>) => void;
};

function MapInteractions({ location, onMapSettled }: MapInteractionProps) {
  const map = useMap();

  useMapEvents({
    click: (event) => map.panTo(event.latlng),
    moveend: () => {
      const center = map.getCenter();
      if (
        Math.abs(center.lat - location.lat) < 0.00015 &&
        Math.abs(center.lng - location.lon) < 0.00015
      ) {
        return;
      }
      onMapSettled({ lat: center.lat, lon: center.lng });
    },
  });

  useEffect(() => {
    const center = map.getCenter();
    if (
      Math.abs(center.lat - location.lat) > 0.00015 ||
      Math.abs(center.lng - location.lon) > 0.00015
    ) {
      map.flyTo([location.lat, location.lon], map.getZoom(), {
        duration: 0.6,
      });
    }
  }, [location.lat, location.lon, map]);

  return null;
}

export default function InteractiveMapPanel({ location, onLocationChange }: Props) {
  const [isResolvingLocation, setIsResolvingLocation] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleMapSettled = async (coordinates: Pick<Location, 'lat' | 'lon'>) => {
    setIsResolvingLocation(true);
    setError(null);
    try {
      const result = await realtimeAPI.reverseGeocode(coordinates.lat, coordinates.lon);
      onLocationChange({
        ...coordinates,
        name: result?.normalized?.display_name,
      });
    } catch {
      onLocationChange(coordinates);
    } finally {
      setIsResolvingLocation(false);
    }
  };

  const useCurrentLocation = () => {
    setError(null);
    if (!navigator.geolocation) {
      setError('Location access is not supported by this browser.');
      return;
    }

    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        void handleMapSettled({
          lat: coords.latitude,
          lon: coords.longitude,
        });
      },
      () => setError('Location permission was not granted.'),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
        <div>
          <h2 className="flex items-center gap-2 font-semibold text-slate-900">
            <MapPin className="h-5 w-5 text-teal-600" /> Live map
          </h2>
          <p className="text-sm text-slate-500" aria-live="polite">
            {isResolvingLocation
              ? 'Finding this place...'
              : location.name || `${location.lat.toFixed(4)}, ${location.lon.toFixed(4)}`}
          </p>
        </div>
        <Button type="button" variant="outline" onClick={useCurrentLocation}>
          <LocateFixed className="mr-2 h-4 w-4" /> Use my location
        </Button>
      </div>
      <div className="relative">
        <MapContainer
          center={[location.lat, location.lon]}
          zoom={13}
          scrollWheelZoom
          style={{ height: '20rem', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            maxZoom={19}
          />
          <MapInteractions location={location} onMapSettled={handleMapSettled} />
        </MapContainer>
        <div
          className="pointer-events-none absolute left-1/2 top-1/2 z-[400] -translate-x-1/2 -translate-y-full"
          aria-hidden="true"
        >
          {isResolvingLocation ? (
            <Loader2 className="h-9 w-9 animate-spin text-teal-700 drop-shadow-md" />
          ) : (
            <MapPin className="h-9 w-9 fill-teal-600 text-white drop-shadow-md" />
          )}
        </div>
        <div className="pointer-events-none absolute bottom-3 left-1/2 z-[400] -translate-x-1/2 rounded-full bg-white/95 px-3 py-1.5 text-xs font-medium text-slate-700 shadow">
          Drag the map or tap a place to explore
        </div>
      </div>
      {error && (
        <p className="border-t border-amber-100 bg-amber-50 px-4 py-2 text-sm text-amber-800" role="status">
          {error}
        </p>
      )}
    </section>
  );
}
