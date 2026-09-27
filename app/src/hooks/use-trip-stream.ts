// React hook for streaming trip generation via WebSocket.
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "@/context/AuthContext";

export interface StreamedDay {
  day_number: number;
  day: {
    day: number;
    title: string;
    activities: any[];
    estimated_cost: number;
    meals: any;
    location: any;
  };
}

export interface StreamingStatus {
  isConnecting: boolean;
  isStreaming: boolean;
  isComplete: boolean;
  isError: boolean;
  errorMessage: string | null;
  daysGenerated: number;
  totalTokensUsed: number | null;
}

export interface UseTripStreamReturn {
  days: StreamedDay[];
  status: StreamingStatus;
  startGeneration: (params: TripGenerationParams) => Promise<void>;
  reset: () => void;
}

export interface TripGenerationParams {
  destination: string;
  start_date: string; // "YYYY-MM-DD"
  end_date: string;
  budget: number;
  interests: string[];
  travelers: number;
}

/**
 * Hook for streaming trip generation via WebSocket.
 *
 * Usage:
 * const { days, status, startGeneration, reset } = useTripStream();
 *
 * // Start generation
 * await startGeneration({
 *   destination: "Paris",
 *   start_date: "2024-08-01",
 *   end_date: "2024-08-05",
 *   budget: 3000,
 *   interests: ["culture", "food"],
 *   travelers: 2,
 * });
 *
 * // Render progress
 * {status.isStreaming && <p>Generated {status.daysGenerated} days...</p>}
 * {days.map(d => <DayCard key={d.day_number} day={d.day} />)}
 */
export function useTripStream(): UseTripStreamReturn {
  const { token } = useAuth();
  const [days, setDays] = useState<StreamedDay[]>([]);
  const [status, setStatus] = useState<StreamingStatus>({
    isConnecting: false,
    isStreaming: false,
    isComplete: false,
    isError: false,
    errorMessage: null,
    daysGenerated: 0,
    totalTokensUsed: null,
  });

  const wsRef = useRef<WebSocket | null>(null);

  const reset = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setDays([]);
    setStatus({
      isConnecting: false,
      isStreaming: false,
      isComplete: false,
      isError: false,
      errorMessage: null,
      daysGenerated: 0,
      totalTokensUsed: null,
    });
  }, []);

  const startGeneration = useCallback(
    async (params: TripGenerationParams) => {
      reset();

      if (!token) {
        setStatus((prev) => ({
          ...prev,
          isError: true,
          errorMessage: "Not authenticated",
        }));
        return;
      }

      // Construct WebSocket URL
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      const wsUrl = `${protocol}//${window.location.host}/api/ws/trips/generate-stream?token=${encodeURIComponent(
        token
      )}`;

      setStatus((prev) => ({
        ...prev,
        isConnecting: true,
      }));

      try {
        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
          console.log("WebSocket connected");
          setStatus((prev) => ({
            ...prev,
            isConnecting: false,
            isStreaming: true,
            isError: false,
            errorMessage: null,
          }));

          // Send generation request
          ws.send(JSON.stringify(params));
        };

        ws.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data);

            if (message.type === "day") {
              // Add day to list
              setDays((prev) => [...prev, message]);
              setStatus((prev) => ({
                ...prev,
                daysGenerated: prev.daysGenerated + 1,
              }));
            } else if (message.type === "complete") {
              // Generation complete
              console.log("Generation complete", message);
              setStatus((prev) => ({
                ...prev,
                isStreaming: false,
                isComplete: true,
                totalTokensUsed: message.tokens_used,
              }));
              ws.close();
              wsRef.current = null;
            } else if (message.type === "error") {
              // Error occurred
              console.error("Generation error", message.error);
              setStatus((prev) => ({
                ...prev,
                isStreaming: false,
                isError: true,
                errorMessage: message.error,
              }));
              ws.close();
              wsRef.current = null;
            }
          } catch (err) {
            console.error("Failed to parse message", err);
            setStatus((prev) => ({
              ...prev,
              isStreaming: false,
              isError: true,
              errorMessage: "Failed to parse server message",
            }));
            ws.close();
            wsRef.current = null;
          }
        };

        ws.onerror = (error) => {
          console.error("WebSocket error", error);
          setStatus((prev) => ({
            ...prev,
            isStreaming: false,
            isError: true,
            errorMessage: "WebSocket connection error",
          }));
        };

        ws.onclose = () => {
          console.log("WebSocket closed");
          if (!status.isComplete && !status.isError) {
            setStatus((prev) => ({
              ...prev,
              isStreaming: false,
              isError: true,
              errorMessage: "Connection closed unexpectedly",
            }));
          }
          wsRef.current = null;
        };

        wsRef.current = ws;
      } catch (err) {
        console.error("Failed to create WebSocket", err);
        setStatus((prev) => ({
          ...prev,
          isConnecting: false,
          isError: true,
          errorMessage: "Failed to connect to server",
        }));
      }
    },
    [reset, token]
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  return {
    days,
    status,
    startGeneration,
    reset,
  };
}
