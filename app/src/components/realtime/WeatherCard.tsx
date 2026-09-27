type Props = { data: any };

export default function WeatherCard({ data }: Props) {
  if (!data) return <div className="text-sm text-slate-500">No weather data.</div>;

  // Prefer normalized payload from backend
  const norm = data?.normalized;
  const raw = data?.raw;

  const temp = norm?.temp_c ?? raw?.main?.temp ?? raw?.current_weather?.temperature;
  const feels = norm?.feels_like_c ?? raw?.main?.feels_like;
  const desc = norm?.description ?? (raw?.weather ? raw.weather[0]?.description : undefined) ?? (raw?.current_weather ? `weathercode:${raw.current_weather.weathercode}` : undefined);

  return (
    <div className="rounded-lg border p-4 bg-white">
      <div className="text-lg font-medium">Current Weather</div>
      <div className="mt-2 text-sm text-slate-700">Temperature: {temp ?? 'N/A'} °C</div>
      {feels ? <div className="text-sm text-slate-500">Feels like: {feels} °C</div> : null}
      {desc ? <div className="text-sm text-slate-700">{desc}</div> : null}
      {norm?.provider ? <div className="text-xs text-slate-400 mt-2">Provider: {norm.provider}</div> : null}
    </div>
  );
}
