import { useState } from "react";
import { useFeedback } from "@/hooks/use-feedback";
import { Button } from "@/components/ui/button";
import { ThumbsUp, ThumbsDown, Loader2 } from "lucide-react";

interface DayFeedbackProps {
  tripId: number;
  dayId: number;
  onFeedbackSubmitted?: (rating: "thumbs_up" | "thumbs_down") => void;
}

export function DayFeedback({
  tripId,
  dayId,
  onFeedbackSubmitted,
}: DayFeedbackProps) {
  const { isLoading, submitFeedback, getFeedbackForDay, deleteFeedback } =
    useFeedback();
  const [isSubmitting, setIsSubmitting] = useState(false);

  const currentFeedback = getFeedbackForDay(dayId);

  const handleFeedback = async (rating: "thumbs_up" | "thumbs_down") => {
    setIsSubmitting(true);

    // If clicking same rating, delete feedback
    if (currentFeedback?.rating === rating) {
      const success = await deleteFeedback(tripId, dayId);
      if (success) {
        onFeedbackSubmitted?.(rating);
      }
    } else {
      // Submit new feedback (or update existing)
      const result = await submitFeedback(tripId, dayId, rating);
      if (result) {
        onFeedbackSubmitted?.(rating);
      }
    }

    setIsSubmitting(false);
  };

  return (
    <div className="flex gap-2 items-center">
      <span className="text-xs text-gray-500">Was this day helpful?</span>

      <Button
        onClick={() => handleFeedback("thumbs_up")}
        disabled={isLoading || isSubmitting}
        variant={
          currentFeedback?.rating === "thumbs_up" ? "default" : "outline"
        }
        size="sm"
        className="gap-1"
      >
        {isSubmitting && currentFeedback?.rating !== "thumbs_up" ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <ThumbsUp className="h-4 w-4" />
        )}
      </Button>

      <Button
        onClick={() => handleFeedback("thumbs_down")}
        disabled={isLoading || isSubmitting}
        variant={
          currentFeedback?.rating === "thumbs_down" ? "default" : "outline"
        }
        size="sm"
        className="gap-1"
      >
        {isSubmitting && currentFeedback?.rating !== "thumbs_down" ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <ThumbsDown className="h-4 w-4" />
        )}
      </Button>
    </div>
  );
}
