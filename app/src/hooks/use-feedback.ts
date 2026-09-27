import { useState, useCallback } from "react";
import { useAuth } from "@/context/AuthContext";

interface Feedback {
  id: number;
  itinerary_day_id: number;
  user_id: number;
  rating: "thumbs_up" | "thumbs_down";
  created_at: string;
}

export function useFeedback() {
  const { token } = useAuth();
  const [feedbacks, setFeedbacks] = useState<Map<number, Feedback>>(new Map());
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submitFeedback = useCallback(
    async (
      tripId: number,
      dayId: number,
      rating: "thumbs_up" | "thumbs_down"
    ): Promise<Feedback | null> => {
      setIsLoading(true);
      setError(null);

      try {
        const response = await fetch(
          `/api/trips/${tripId}/days/${dayId}/feedback`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify({ rating }),
          }
        );

        if (!response.ok) {
          const data = await response.json();
          throw new Error(data.detail || "Failed to submit feedback");
        }

        const data = await response.json();
        const feedback = data.feedback;

        // Store feedback in map with itinerary_day_id as key
        setFeedbacks((prev) => new Map(prev).set(dayId, feedback));

        return feedback;
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to submit feedback";
        setError(message);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [token]
  );

  const deleteFeedback = useCallback(
    async (tripId: number, dayId: number): Promise<boolean> => {
      setIsLoading(true);
      setError(null);

      try {
        const response = await fetch(
          `/api/trips/${tripId}/days/${dayId}/feedback`,
          {
            method: "DELETE",
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        if (!response.ok) {
          const data = await response.json();
          throw new Error(data.detail || "Failed to delete feedback");
        }

        // Remove feedback from map
        setFeedbacks((prev) => {
          const newMap = new Map(prev);
          newMap.delete(dayId);
          return newMap;
        });

        return true;
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to delete feedback";
        setError(message);
        return false;
      } finally {
        setIsLoading(false);
      }
    },
    [token]
  );

  const getFeedbackForDay = useCallback(
    (dayId: number): Feedback | undefined => {
      return feedbacks.get(dayId);
    },
    [feedbacks]
  );

  const loadTripFeedback = useCallback(
    async (tripId: number): Promise<void> => {
      setIsLoading(true);
      setError(null);

      try {
        const response = await fetch(`/api/trips/${tripId}/feedback`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!response.ok) {
          throw new Error("Failed to load feedback");
        }

        const data = await response.json();
        const feedbackMap = new Map<number, Feedback>();

        // Map feedbacks by itinerary_day_id
        data.feedbacks.forEach((feedback: Feedback) => {
          feedbackMap.set(feedback.itinerary_day_id, feedback);
        });

        setFeedbacks(feedbackMap);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to load feedback";
        setError(message);
      } finally {
        setIsLoading(false);
      }
    },
    [token]
  );

  return {
    feedbacks,
    isLoading,
    error,
    submitFeedback,
    deleteFeedback,
    getFeedbackForDay,
    loadTripFeedback,
  };
}
