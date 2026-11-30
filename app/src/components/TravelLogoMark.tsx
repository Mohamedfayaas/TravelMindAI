interface TravelLogoMarkProps {
  className: string;
}

export function TravelLogoMark({ className }: TravelLogoMarkProps) {
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center overflow-hidden bg-white p-0.5 shadow-lg shadow-slate-950/15 ring-1 ring-slate-200/80 ${className}`}
    >
      <img
        src="/travelmind-mark.png"
        alt=""
        className="h-full w-full object-contain"
      />
    </span>
  );
}
