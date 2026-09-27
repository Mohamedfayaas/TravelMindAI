/**
 * ShareTripDialog Component
 *
 * Modal dialog that allows users to create and share a trip link.
 * Shows the shareable URL and provides copy-to-clipboard functionality.
 */

import { useState, useEffect } from "react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useShare } from "@/hooks/use-share";
import { Check, Copy, Loader2 } from "lucide-react";

interface ShareTripDialogProps {
  tripId: string | number;
  isOpen: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ShareTripDialog({
  tripId,
  isOpen,
  onOpenChange,
}: ShareTripDialogProps) {
  const { isLoading, error, shareLink, createShareLink, getShareUrl } =
    useShare();
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (isOpen && !shareLink) {
      createShareLink(typeof tripId === 'string' ? Number(tripId) : tripId);
    }
  }, [isOpen, tripId, shareLink, createShareLink]);

  const handleCopyLink = async () => {
    const url = getShareUrl();
    await navigator.clipboard.writeText(url);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Dialog open={isOpen} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Share This Trip</DialogTitle>
          <DialogDescription>
            Anyone with this link can view your itinerary
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {isLoading && (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin" />
            </div>
          )}

          {error && (
            <div className="rounded-md bg-red-50 p-3 text-sm text-red-800">
              {error}
            </div>
          )}

          {shareLink && !isLoading && (
            <>
              <div className="space-y-2">
                <label className="text-sm font-medium">Share Link</label>
                <div className="flex gap-2">
                  <Input
                    readOnly
                    value={getShareUrl()}
                    className="flex-1"
                  />
                  <Button
                    onClick={handleCopyLink}
                    variant="outline"
                    size="sm"
                  >
                    {copied ? (
                      <>
                        <Check className="mr-1 h-4 w-4" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="mr-1 h-4 w-4" />
                        Copy
                      </>
                    )}
                  </Button>
                </div>
              </div>

              <div className="rounded-md bg-blue-50 p-3 text-sm text-blue-800">
                <p className="font-medium">📊 Views: {shareLink.view_count}</p>
                <p className="text-xs">
                  Created on {new Date(shareLink.created_at).toLocaleDateString()}
                </p>
              </div>

              <div className="text-xs text-gray-600">
                Share this link with anyone to let them view your itinerary.
                They can also copy your trip into their own account!
              </div>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
