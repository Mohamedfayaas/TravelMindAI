import { useCallback, useState } from 'react';
import { useAuth } from '@/context/AuthContext';

export function useMoodBoard() {
  const { token } = useAuth();
  const [images, setImages] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMoodBoard = useCallback(async (tripId: number) => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/trips/${tripId}/mood-board`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('Failed to load mood board');
      const data = await res.json();
      setImages(data.images || []);
      return data.images || [];
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      return [];
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  return { images, isLoading, error, loadMoodBoard };
}

export default useMoodBoard;
