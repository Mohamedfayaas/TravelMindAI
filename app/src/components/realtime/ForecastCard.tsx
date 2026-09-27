type Props = { data: any };

export default function ForecastCard({ data }: Props) {
  if (!data) return <div className="text-sm text-slate-500">No forecast data.</div>;

  const list = data?.normalized ?? data?.raw ?? [];

  return (
    <div className="rounded-lg border p-4 bg-white">
      <div className="text-lg font-medium">Forecast</div>
      <div className="mt-3 grid grid-cols-2 sm:grid-cols-3 gap-2">
        {list.length === 0 && <div className="text-sm text-slate-500">No daily forecast available.</div>}
        {list.slice(0, 7).map((d: any, i: number) => (
          <div key={i} className="p-2 bg-slate-50 rounded">
            <div className="text-sm font-medium">{d.date ?? d.time ?? `Day ${i + 1}`}</div>
            <div className="text-xs text-slate-700">{d.description ?? ''}</div>
            <div className="text-sm mt-1">{d.temp_max_c ?? d.temp_max ?? 'N/A'} / {d.temp_min_c ?? d.temp_min ?? 'N/A'} °C</div>
            {d.precipitation_mm != null ? <div className="text-xs text-slate-500">Precip: {d.precipitation_mm} mm</div> : null}
          </div>
        ))}
      </div>
    </div>
  );
}
