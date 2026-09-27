import { useEffect } from 'react';
import useMoodBoard from '@/hooks/use-mood-board';

interface Props {
  tripId: number | string;
}

export function MoodBoard({ tripId }: Props) {
  const { images, isLoading, loadMoodBoard } = useMoodBoard();

  useEffect(() => {
    if (!tripId) return;
    const id = Number(tripId);
    if (!Number.isFinite(id)) return;
    loadMoodBoard(id);
  }, [tripId, loadMoodBoard]);

  if (isLoading) return <div>Loading images...</div>;
  if (!images || images.length === 0)
    return <div className="text-sm text-gray-500">No images available</div>;

  return (
    <div className="space-y-2">
      <h4 className="font-medium">Mood Board</h4>
      <div className="flex gap-2 overflow-x-auto py-2">
        {images.map((img: any, idx: number) => (
          <div key={idx} className="flex-none w-48 h-32 rounded-lg overflow-hidden bg-slate-100">
            <img src={img.url} alt={img.alt || `mood-${idx}`} className="w-full h-full object-cover" />
          </div>
        ))}
      </div>
    </div>
  );
}

export default MoodBoard;
