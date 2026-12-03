import { AxiosHeaders } from "axios";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "@/services/api";
import { TransportStatusTrackerPanel } from "@/components/TransportStatusTracker";

let originalAdapter: typeof api.defaults.adapter;

beforeEach(() => {
  vi.stubGlobal("localStorage", {
    getItem: () => null,
    removeItem: () => undefined,
    setItem: () => undefined,
  });
  originalAdapter = api.defaults.adapter;
  api.defaults.adapter = async (config) => ({
    data: config.method === "post"
      ? {
          id: 8,
          trip_id: 23,
          mode: "train",
          identifier: "12631",
          travel_date: "2027-01-10",
          alert_enabled: true,
          status: null,
          delay_minutes: null,
          current_location: null,
          origin: null,
          destination: null,
          scheduled_departure: null,
          estimated_departure: null,
          scheduled_arrival: null,
          estimated_arrival: null,
          provider_name: null,
          provider_configured: false,
          last_checked_at: null,
          alert_triggered: false,
        }
      : [],
    status: config.method === "post" ? 201 : 200,
    statusText: "OK",
    headers: new AxiosHeaders(),
    config,
  });
});

afterEach(() => {
  cleanup();
  api.defaults.adapter = originalAdapter;
  vi.unstubAllGlobals();
});

describe("TransportStatusTrackerPanel", () => {
  it("explains that live status requires a backend provider key", async () => {
    render(<TransportStatusTrackerPanel tripId={23} defaultTravelDate="2027-01-10" />);

    await screen.findByText("No flight or train journeys are being tracked yet.");
    fireEvent.change(screen.getByLabelText("Transport type"), {
      target: { value: "train" },
    });
    fireEvent.change(screen.getByLabelText("Train number"), {
      target: { value: "12631" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Track" }));

    expect(
      await screen.findByText(
        "Train status is unavailable until an Indian Rail API key is configured on the backend.",
      ),
    ).toBeTruthy();
    expect(screen.getByText("Provider not configured")).toBeTruthy();
  });
});
