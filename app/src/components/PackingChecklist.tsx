/**
 * PackingChecklist Component
 *
 * Displays and manages a packing checklist for a trip.
 * Allows checking/unchecking items, adding new items, and deleting items.
 */

import { useEffect, useState } from "react";
import { usePacking } from "@/hooks/use-packing";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Trash2, Plus, Loader2 } from "lucide-react";

interface PackingChecklistProps {
  tripId: number;
}

const CATEGORIES = [
  { value: "clothing", label: "👕 Clothing" },
  { value: "toiletries", label: "🧴 Toiletries" },
  { value: "documents", label: "📄 Documents" },
  { value: "electronics", label: "💻 Electronics" },
  { value: "other", label: "📦 Other" },
];

export function PackingChecklist({ tripId }: PackingChecklistProps) {
  const {
    items,
    isLoading,
    error,
    totalItems,
    checkedItems,
    loadPackingItems,
    addItem,
    updateItem,
    deleteItem,
  } = usePacking();

  const [newItemName, setNewItemName] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("other");
  const [isAdding, setIsAdding] = useState(false);

  useEffect(() => {
    loadPackingItems(tripId);
  }, [tripId, loadPackingItems]);

  const handleAddItem = async () => {
    if (!newItemName.trim()) return;

    setIsAdding(true);
    await addItem(tripId, newItemName, selectedCategory);
    setNewItemName("");
    setSelectedCategory("other");
    setIsAdding(false);
  };

  const handleToggleItem = async (itemId: number, isChecked: boolean) => {
    await updateItem(tripId, itemId, { is_checked: !isChecked });
  };

  const handleDeleteItem = async (itemId: number) => {
    await deleteItem(tripId, itemId);
  };

  const progressPercent = totalItems > 0 ? (checkedItems / totalItems) * 100 : 0;

  // Group items by category
  const itemsByCategory = CATEGORIES.reduce(
    (acc, cat) => {
      acc[cat.value] = items.filter((item) => item.category === cat.value);
      return acc;
    },
    {} as Record<string, typeof items>
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Packing Checklist</CardTitle>
        <div className="text-sm text-gray-600">
          {checkedItems} of {totalItems} items packed
        </div>
        {totalItems > 0 && (
          <div className="mt-2 h-2 bg-gray-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-green-500 transition-all"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        )}
      </CardHeader>

      <CardContent className="space-y-6">
        {error && (
          <div className="rounded-md bg-red-50 p-3 text-sm text-red-800">
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin" />
          </div>
        ) : (
          <>
            {/* Add new item */}
            <div className="space-y-2 border-b pb-4">
              <label className="text-sm font-medium">Add Item</label>
              <div className="flex gap-2">
                <Input
                  placeholder="e.g., Passport, Hiking shoes..."
                  value={newItemName}
                  onChange={(e) => setNewItemName(e.target.value)}
                  onKeyPress={(e) =>
                    e.key === "Enter" && handleAddItem()
                  }
                />
                <select
                  value={selectedCategory}
                  onChange={(e) => setSelectedCategory(e.target.value)}
                  className="px-3 py-2 border rounded text-sm"
                >
                  {CATEGORIES.map((cat) => (
                    <option key={cat.value} value={cat.value}>
                      {cat.label}
                    </option>
                  ))}
                </select>
                <Button
                  onClick={handleAddItem}
                  disabled={isAdding || !newItemName.trim()}
                  size="sm"
                >
                  {isAdding ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <>
                      <Plus className="h-4 w-4" />
                      Add
                    </>
                  )}
                </Button>
              </div>
            </div>

            {/* Items by category */}
            {totalItems === 0 ? (
              <div className="text-center py-8 text-gray-500">
                No packing items yet. Add some to get started!
              </div>
            ) : (
              <div className="space-y-4">
                {CATEGORIES.map((cat) => {
                  const categoryItems = itemsByCategory[cat.value];
                  if (categoryItems.length === 0) return null;

                  const categoryChecked = categoryItems.filter(
                    (i) => i.is_checked
                  ).length;

                  return (
                    <div key={cat.value}>
                      <div className="text-sm font-semibold text-gray-700 mb-2">
                        {cat.label} ({categoryChecked}/{categoryItems.length})
                      </div>
                      <div className="space-y-2 ml-2">
                        {categoryItems.map((item) => (
                          <div
                            key={item.id}
                            className="flex items-center gap-3 p-2 rounded hover:bg-gray-50"
                          >
                            <Checkbox
                              checked={item.is_checked}
                              onCheckedChange={() =>
                                handleToggleItem(item.id, item.is_checked)
                              }
                            />
                            <span
                              className={`flex-1 ${
                                item.is_checked
                                  ? "line-through text-gray-400"
                                  : ""
                              }`}
                            >
                              {item.item_name}
                            </span>
                            {item.is_ai_suggested && (
                              <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                                AI
                              </span>
                            )}
                            <Button
                              onClick={() => handleDeleteItem(item.id)}
                              variant="ghost"
                              size="sm"
                            >
                              <Trash2 className="h-4 w-4 text-red-500" />
                            </Button>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
