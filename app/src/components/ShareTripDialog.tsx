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
import { formatDate } from "@/services/date-format";
import { Check, Copy, Loader2, Mail, MessageCircle, Share2 } from "lucide-react";

interface ShareTripDialogProps {
  tripId: string | number;
  destination: string;
  startDate: string;
  endDate: string;
  isOpen: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ShareTripDialog({
  tripId,
  destination,
  startDate,
  endDate,
  isOpen,
  onOpenChange,
}: ShareTripDialogProps) {
  const { isLoading, error, shareLink, createShareLink, getShareUrl } =
    useShare();
  const [copied, setCopied] = useState(false);
  const [shareMessage, setShareMessage] = useState("");
  const [shareError, setShareError] = useState("");

  const shareUrl = getShareUrl();
  const shareTitle = `Trip to ${destination}`;
  const shareText = `I'm planning a trip to ${destination} from ${formatDate(startDate)} to ${formatDate(endDate)}. View the itinerary: ${shareUrl}`;
  const whatsappUrl = `https://wa.me/?text=${encodeURIComponent(shareText)}`;
  const facebookUrl = `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}&quote=${encodeURIComponent(shareText)}`;
  const gmailUrl = `https://mail.google.com/mail/?view=cm&fs=1&su=${encodeURIComponent(shareTitle)}&body=${encodeURIComponent(shareText)}`;

  useEffect(() => {
    if (isOpen && !shareLink) {
      createShareLink(typeof tripId === 'string' ? Number(tripId) : tripId);
    }
  }, [isOpen, tripId, shareLink, createShareLink]);

  const handleCopyLink = async (): Promise<boolean> => {
    setShareError("");
    setShareMessage("");
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setShareMessage("Trip link copied.");
      window.setTimeout(() => setCopied(false), 2000);
      return true;
    } catch (error) {
      setShareError(
        error instanceof Error
          ? `Could not copy the trip link: ${error.message}`
          : "Could not copy the trip link. Copy it from the field above.",
      );
      return false;
    }
  };

  const handleQuickShare = async () => {
    setShareError("");
    setShareMessage("");
    if (!navigator.share) {
      const copiedLink = await handleCopyLink();
      if (copiedLink) {
        setShareMessage("Native sharing isn't available here. The link was copied; choose Quick Share from your device's share menu.");
      }
      return;
    }

    try {
      await navigator.share({ title: shareTitle, text: shareText, url: shareUrl });
      setShareMessage("Share menu opened.");
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") return;
      setShareError(
        error instanceof Error
          ? `Could not open the device share menu: ${error.message}`
          : "Could not open the device share menu.",
      );
    }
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

              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <Button asChild variant="outline" className="w-full">
                  <a href={whatsappUrl} target="_blank" rel="noopener noreferrer">
                    <MessageCircle className="h-4 w-4" />
                    WhatsApp
                  </a>
                </Button>
                <Button asChild variant="outline" className="w-full">
                  <a href={facebookUrl} target="_blank" rel="noopener noreferrer">
                    <span aria-hidden="true" className="font-bold">f</span>
                    Facebook
                  </a>
                </Button>
                <Button asChild variant="outline" className="w-full">
                  <a href={gmailUrl} target="_blank" rel="noopener noreferrer">
                    <Mail className="h-4 w-4" />
                    Gmail
                  </a>
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={handleQuickShare}
                >
                  <Share2 className="h-4 w-4" />
                  Quick Share
                </Button>
              </div>
              <p className="text-xs text-gray-600">
                Quick Share opens your device's share menu. Available apps depend on your device and browser.
              </p>
              {shareMessage && (
                <p role="status" className="text-sm text-green-700">{shareMessage}</p>
              )}
              {shareError && (
                <p role="alert" className="text-sm text-red-700">{shareError}</p>
              )}

              <div className="rounded-md bg-blue-50 p-3 text-sm text-blue-800">
                <p className="font-medium">📊 Views: {shareLink.view_count}</p>
                <p className="text-xs">
                  Created on {formatDate(shareLink.created_at)}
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
