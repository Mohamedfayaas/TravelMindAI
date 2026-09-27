// React hook for managing packing checklist.
import { useState, useCallback } from "react";
import { useAuth } from "@/context/AuthContext";

export interface PackingItem {
  id: number;
  trip_id: number;
  item_name: string;
  category: string;
  is_checked: boolean;
  is_ai_suggested: boolean;
  created_at: string;
}

export interface PackingList {
  items: PackingItem[];
  total_items: number;
  checked_items: number;
}

export interface UsePackingReturn {
  items: PackingItem[];
  isLoading: boolean;
  error: string | null;
  totalItems: number;
  checkedItems: number;
  loadPackingItems: (tripId: number) => Promise<void>;
  addItem: (tripId: number, itemName: string, category: string) => Promise<PackingItem | null>;
  updateItem: (tripId: number, itemId: number, data: Partial<PackingItem>) => Promise<PackingItem | null>;
  deleteItem: (tripId: number, itemId: number) => Promise<boolean>;
}

const BASE_API = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export function usePacking(): UsePackingReturn {
  const { token } = useAuth();
  const [items, setItems] = useState<PackingItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const getHeaders = () => ({
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  });

  const loadPackingItems = useCallback(
    async (tripId: number) => {
      setIsLoading(true);
      setError(null);

      try {
        const response = await fetch(
          `${BASE_API}/trips/${tripId}/packing-items`,
          {
            headers: getHeaders(),
          }
        );

        if (!response.ok) {
          const data = await response.json();
          setError(data.detail || "Failed to load packing items");
          return;
        }

        const data: PackingList = await response.json();
        setItems(data.items);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
      } finally {
        setIsLoading(false);
      }
    },
    [getHeaders]
  );

  const addItem = useCallback(
    async (tripId: number, itemName: string, category: string) => {
      try {
        const response = await fetch(
          `${BASE_API}/trips/${tripId}/packing-items`,
          {
            method: "POST",
            headers: getHeaders(),
            body: JSON.stringify({
              item_name: itemName,
              category,
              is_checked: false,
            }),
          }
        );

        if (!response.ok) {
          const data = await response.json();
          setError(data.detail || "Failed to add item");
          return null;
        }

        const newItem: PackingItem = await response.json();
        setItems((prev) => [...prev, newItem]);
        return newItem;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
        return null;
      }
    },
    [getHeaders]
  );

  const updateItem = useCallback(
    async (tripId: number, itemId: number, data: Partial<PackingItem>) => {
      try {
        const response = await fetch(
          `${BASE_API}/trips/${tripId}/packing-items/${itemId}`,
          {
            method: "PATCH",
            headers: getHeaders(),
            body: JSON.stringify(data),
          }
        );

        if (!response.ok) {
          const errData = await response.json();
          setError(errData.detail || "Failed to update item");
          return null;
        }

        const updated: PackingItem = await response.json();
        setItems((prev) =>
          prev.map((item) => (item.id === itemId ? updated : item))
        );
        return updated;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
        return null;
      }
    },
    [getHeaders]
  );

  const deleteItem = useCallback(
    async (tripId: number, itemId: number) => {
      try {
        const response = await fetch(
          `${BASE_API}/trips/${tripId}/packing-items/${itemId}`,
          {
            method: "DELETE",
            headers: getHeaders(),
          }
        );

        if (!response.ok) {
          const data = await response.json();
          setError(data.detail || "Failed to delete item");
          return false;
        }

        setItems((prev) => prev.filter((item) => item.id !== itemId));
        return true;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
        return false;
      }
    },
    [getHeaders]
  );

  const totalItems = items.length;
  const checkedItems = items.filter((item) => item.is_checked).length;

  return {
    items,
    isLoading,
    error,
    totalItems,
    checkedItems,
    loadPackingItems,
    addItem,
    updateItem,
    deleteItem,
  };
}
