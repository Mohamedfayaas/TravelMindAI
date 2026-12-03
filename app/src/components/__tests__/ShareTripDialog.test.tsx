import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ShareTripDialog } from "../ShareTripDialog";

const { useShareMock } = vi.hoisted(() => ({ useShareMock: vi.fn() }));

vi.mock("@/hooks/use-share", () => ({ useShare: useShareMock }));

const shareUrl = "https://travelmind.example/shared/public-token";

beforeEach(() => {
  useShareMock.mockReturnValue({
    isLoading: false,
    error: null,
    shareLink: {
      id: 1,
      trip_id: 42,
      share_token: "public-token",
      is_public: true,
      view_count: 3,
      created_at: "2026-12-01T10:00:00Z",
    },
    createShareLink: vi.fn(),
    getShareUrl: () => shareUrl,
  });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function renderDialog() {
  return render(
    <ShareTripDialog
      tripId={42}
      destination="Ooty, India"
      startDate="2026-12-10"
      endDate="2026-12-12"
      isOpen
      onOpenChange={vi.fn()}
    />,
  );
}

describe("ShareTripDialog", () => {
  it("creates realistic WhatsApp, Facebook, and Gmail share links", () => {
    renderDialog();

    const whatsapp = new URL(screen.getByRole("link", { name: /WhatsApp/ }).getAttribute("href")!);
    expect(whatsapp.hostname).toBe("wa.me");
    expect(whatsapp.searchParams.get("text")).toContain("Ooty, India");
    expect(whatsapp.searchParams.get("text")).toContain(shareUrl);

    const facebook = new URL(screen.getByRole("link", { name: /Facebook/ }).getAttribute("href")!);
    expect(facebook.hostname).toBe("www.facebook.com");
    expect(facebook.searchParams.get("u")).toBe(shareUrl);
    expect(facebook.searchParams.get("quote")).toContain("Ooty, India");

    const gmail = new URL(screen.getByRole("link", { name: /Gmail/ }).getAttribute("href")!);
    expect(gmail.hostname).toBe("mail.google.com");
    expect(gmail.searchParams.get("su")).toBe("Trip to Ooty, India");
    expect(gmail.searchParams.get("body")).toContain(shareUrl);
  });

  it("uses the native device share sheet for Quick Share", async () => {
    const nativeShare = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "share", {
      configurable: true,
      value: nativeShare,
    });
    renderDialog();

    fireEvent.click(screen.getByRole("button", { name: /Quick Share/ }));

    await waitFor(() => {
      expect(nativeShare).toHaveBeenCalledWith(
        expect.objectContaining({
          title: "Trip to Ooty, India",
          text: expect.stringContaining(shareUrl),
          url: shareUrl,
        }),
      );
    });
  });
});
