interface SparklineProps {
  values: number[];
  width?: number;
  height?: number;
  stroke?: string;
}

export function Sparkline({ values, width = 120, height = 32, stroke = '#06b6d4' }: SparklineProps) {
  if (!values || values.length === 0) return null;
  const max = Math.max(...values);
  const min = Math.min(...values);
  const len = values.length;
  const points = values.map((v, i) => {
    const x = (i / (len - 1 || 1)) * width;
    const y = height - ((v - min) / ((max - min) || 1)) * height;
    return `${x},${y}`;
  });

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none">
      <polyline fill="none" stroke={stroke} strokeWidth={2} points={points.join(' ')} />
    </svg>
  );
}

export default Sparkline;
