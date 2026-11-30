import { useState } from 'react';
import WeatherCard from '@/components/realtime/WeatherCard';
import AQICard from '@/components/realtime/AQICard';
import ForecastCard from '@/components/realtime/ForecastCard';
import CurrencyConverter from '@/components/realtime/CurrencyConverter';
import InteractiveMapPanel from '@/components/realtime/InteractiveMapPanel';
import { realtimeAPI } from '@/services/api';
import { Button } from '@/components/ui/button';
import toast from 'react-hot-toast';

export default function RealtimePage() {
  const [lat, setLat] = useState(28.6047);
  const [lon, setLon] = useState(77.1986);
  const [weather, setWeather] = useState<any | null>(null);
  const [aqi, setAqi] = useState<any | null>(null);
  const [forecast, setForecast] = useState<any | null>(null);
  const [locationName, setLocationName] = useState('New Delhi');

  const loadRealtimeData = async (nextLat: number, nextLon: number) => {
    try {
      const [nextWeather, nextAqi, nextForecast] = await Promise.all([
        realtimeAPI.getWeather(nextLat, nextLon),
        realtimeAPI.getAirQuality(nextLat, nextLon),
        realtimeAPI.getForecast(nextLat, nextLon, 5),
      ]);
      setWeather(nextWeather);
      setAqi(nextAqi);
      setForecast(nextForecast);
    } catch {
      toast.error('Unable to load realtime data for this location');
    }
  };

  const handleLocationChange = async (next: { lat: number; lon: number; name?: string }) => {
    setLat(next.lat);
    setLon(next.lon);
    setLocationName(next.name || `${next.lat.toFixed(4)}, ${next.lon.toFixed(4)}`);
    await loadRealtimeData(next.lat, next.lon);
  };

  return (
    <div className="mx-auto max-w-4xl px-6 py-10 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Real-time APIs</h1>
        <p className="text-sm text-slate-500">Weather, Air Quality, Currency and Maps</p>
      </div>

      <div className="space-y-3">
        <div className="flex gap-2">
          <input value={lat} onChange={(e) => setLat(Number(e.target.value))} className="border rounded px-2 py-1" />
          <input value={lon} onChange={(e) => setLon(Number(e.target.value))} className="border rounded px-2 py-1" />
          <Button onClick={async () => { setWeather(await realtimeAPI.getWeather(lat, lon)); }}>Get Weather</Button>
          <Button onClick={async () => { setAqi(await realtimeAPI.getAirQuality(lat, lon)); }}>Get AQI</Button>
          <Button onClick={async () => { setForecast(await realtimeAPI.getForecast(lat, lon, 5)); }}>Get Forecast</Button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <WeatherCard data={weather} />
          <AQICard data={aqi} />
          <ForecastCard data={forecast} />
        </div>

        <InteractiveMapPanel
          location={{ lat, lon, name: locationName }}
          onLocationChange={handleLocationChange}
        />

        <div>
          <CurrencyConverter />
        </div>
      </div>
    </div>
  );
}
