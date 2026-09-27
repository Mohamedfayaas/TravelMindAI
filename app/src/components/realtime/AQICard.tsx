type Props = { data: any };

export default function AQICard({ data }: Props) {
  if (!data) return <div className="text-sm text-slate-500">No air quality data.</div>;

  // Prefer normalized shape
  const aqi = data?.normalized?.aqi ?? (data?.list ? data.list[0]?.main?.aqi : data?.results ? data.results[0] : null);

  return (
    <div className="rounded-lg border p-4 bg-white">
      <div className="text-lg font-medium">Air Quality</div>
      <div className="mt-2 text-sm text-slate-700">AQI: {aqi ?? 'N/A'}</div>
      {data?.normalized?.provider ? <div className="text-xs text-slate-400 mt-2">Provider: {data.normalized.provider}</div> : null}
    </div>
  );
}
