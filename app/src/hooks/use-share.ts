// React hook for sharing trips.
import { useState, useCallback } from "react";
import { useAuth } from "@/context/AuthContext";

export interface ShareLinkData {
  id: number;
  trip_id: number;
  share_token: string;
  is_public: boolean;
  view_count: number;
  created_at: string;
}

export interface UseShareReturn {
  isLoading: boolean;
  error: string | null;
  shareLink: ShareLinkData | null;
  createShareLink: (tripId: number) => Promise<ShareLinkData | null>;
  getShareUrl: () => string;
}

const BASE_API = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

/**
 * Hook for creating and managing trip share links.
 */
export function useShare(): UseShareReturn {
  const { token } = useAuth();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [shareLink, setShareLink] = useState<ShareLinkData | null>(null);

  const createShareLink = useCallback(
    async (tripId: number): Promise<ShareLinkData | null> => {
      setIsLoading(true);
      setError(null);

      try {
        const authToken = token;
        if (!authToken) {
          setError("Not authenticated");
          return null;
        }

        const response = await fetch(`${BASE_API}/trips/${tripId}/share`, {
          method: "POST",
          headers: {
            Authorization: `Bearer ${authToken}`,
          },
        });

        if (!response.ok) {
          const data = await response.json();
          setError(data.detail || "Failed to create share link");
          return null;
        }

        const data: ShareLinkData = await response.json();
        setShareLink(data);
        return data;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [token]
  );

  const getShareUrl = useCallback(() => {
    if (!shareLink) return "";
    const baseUrl = window.location.origin;
    return `${baseUrl}/shared/${shareLink.share_token}`;
  }, [shareLink]);

  return {
    isLoading,
    error,
    shareLink,
    createShareLink,
    getShareUrl,
  };
}
