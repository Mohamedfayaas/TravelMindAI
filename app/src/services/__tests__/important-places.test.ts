import { describe, expect, it } from "vitest";
import { getImportantPlaces, getItineraryPlaceCandidates } from "../important-places";

describe("getImportantPlaces", () => {
  it("returns exact mapped landmark locations and prioritizes Chennai highlights", () => {
    const additionalPlaces = Array.from({ length: 11 }, (_, index) => ({
      name: `Mapped Landmark ${index + 1}`,
      category: "Tourist attraction",
      lat: 13 + index / 1000,
      lon: 80 + index / 1000,
      distance_meters: 6000 + index,
      map_url: `/landmark-${index + 1}`,
    }));
    const places = [
      { name: "Orientation walk", category: "Tourist attraction", lat: null, lon: null, distance_meters: 100, map_url: "/generic" },
      { name: "Marina Beach", category: "Tourist attraction", lat: 13.0500, lon: 80.2824, distance_meters: 4000, map_url: "/marina" },
      { name: "Kapaleeshwarar Temple", category: "Place of worship", lat: 13.0331, lon: 80.2697, distance_meters: 5000, map_url: "/temple" },
      { name: "Nearby Cafe", category: "Cafe", lat: 13.04, lon: 80.27, distance_meters: 10, map_url: "/cafe" },
      ...additionalPlaces,
    ];

    const importantPlaces = getImportantPlaces(places, "Chennai");
    expect(importantPlaces).toHaveLength(10);
    expect(importantPlaces.slice(0, 2).map((place) => place.name)).toEqual([
      "Kapaleeshwarar Temple",
      "Marina Beach",
    ]);
    expect(importantPlaces.every((place) =>
      Number.isFinite(place.lat) && Number.isFinite(place.lon)
    )).toBe(true);
  });

  it("shows ten Chennai landmarks with exact coordinates when live places are unavailable", () => {
    const importantPlaces = getImportantPlaces([], "Chennai, Tamil Nadu");

    expect(importantPlaces).toHaveLength(10);
    expect(importantPlaces[0].name).toBe("Kapaleeshwarar Temple");
    expect(importantPlaces.every((place) =>
      Number.isFinite(place.lat) &&
      Number.isFinite(place.lon) &&
      place.source === "TravelMind curated coordinates"
    )).toBe(true);
    expect(new Set(importantPlaces.map((place) => `${place.lat},${place.lon}`)).size).toBe(10);
    expect(importantPlaces.every((place) => Boolean(place.address))).toBe(true);
  });

  it("does not list different landmark names at the same exact coordinates twice", () => {
    const importantPlaces = getImportantPlaces(
      [
        { name: "First landmark", category: "Tourist attraction", lat: 13, lon: 80, distance_meters: 100, map_url: "" },
        { name: "Second landmark", category: "Historic site", lat: 13, lon: 80, distance_meters: 200, map_url: "" },
      ],
      "London",
    );

    expect(importantPlaces).toHaveLength(1);
  });

  it("supports exact mapped landmarks for destinations worldwide", () => {
    const mappedPlaces = Array.from({ length: 12 }, (_, index) => ({
      id: `paris-${index}`,
      name: `Paris landmark ${index}`,
      category: "Historic site",
      lat: 48.85 + index / 1000,
      lon: 2.35 + index / 1000,
      distance_meters: index * 100,
      map_url: "",
    }));

    const importantPlaces = getImportantPlaces(mappedPlaces, "Paris, France");

    expect(importantPlaces).toHaveLength(10);
    expect(importantPlaces.every((place) =>
      Number.isFinite(place.lat) && Number.isFinite(place.lon)
    )).toBe(true);
  });

  it("uses only verified non-food itinerary stops as fallback places", () => {
    const candidates = getItineraryPlaceCandidates([
      {
        id: "mapped-stop",
        time: "09:00",
        title: "Nellaiappar Temple visit",
        description: "Visit the temple.",
        type: "culture",
        cost: 0,
        duration: "1 hour",
        location: {
          lat: 8.7285,
          lng: 77.689,
          name: "Nellaiappar Temple",
          category: "Place of worship",
          map_url: "https://www.openstreetmap.org/way/123",
          source: "OpenStreetMap",
        },
      },
      {
        id: "unmapped-stop",
        time: "11:00",
        title: "Explore the town",
        description: "Walk around.",
        type: "sightseeing",
        cost: 0,
        duration: "1 hour",
      },
      {
        id: "meal-stop",
        time: "13:00",
        title: "Lunch",
        description: "Eat lunch.",
        type: "food",
        cost: 0,
        duration: "1 hour",
        location: {
          lat: 8.73,
          lng: 77.69,
          name: "Local restaurant",
          map_url: "https://www.openstreetmap.org/node/456",
          source: "OpenStreetMap",
        },
      },
    ]);

    expect(candidates).toHaveLength(1);
    expect(candidates[0]).toMatchObject({
      name: "Nellaiappar Temple",
      category: "Place of worship",
      lat: 8.7285,
      lon: 77.689,
      source: "OpenStreetMap",
    });
  });

  it("shows ten distinct Kanniyakumari landmarks for both common spellings", () => {
    const places = getImportantPlaces([], "Kanniyakumari, Tamil Nadu");
    const aliases = getImportantPlaces([], "Kanyakumari, Tamil Nadu");

    expect(places).toHaveLength(10);
    expect(places.map((place) => place.name)).toEqual(aliases.map((place) => place.name));
    expect(new Set(places.map((place) => `${place.lat},${place.lon}`)).size).toBe(10);
    expect(places.some((place) => place.name === "Mathur Aqueduct")).toBe(true);
    expect(places.every((place) =>
      Number.isFinite(place.lat) &&
      Number.isFinite(place.lon) &&
      place.source === "TravelMind curated coordinates" &&
      Boolean(place.address)
    )).toBe(true);
  });

  it("shows verified Thoothukudi landmarks for the Tuticorn spelling", () => {
    const places = getImportantPlaces([], "Tuticorn Tamilnadu");
    const aliases = getImportantPlaces([], "Thoothukudi, Tamil Nadu");

    expect(places).toHaveLength(9);
    expect(places.map((place) => place.name)).toEqual(aliases.map((place) => place.name));
    expect(new Set(places.map((place) => `${place.lat},${place.lon}`)).size).toBe(9);
    expect(places.some((place) => place.name === "Tiruchendur Murugan Temple")).toBe(true);
    const mutharamman = places.find((place) => place.name === "Arulmigu Mutharamman Temple");
    expect(mutharamman?.lat).toBe(8.400191);
    expect(mutharamman?.lon).toBe(78.053671);
    expect(places.every((place) =>
      Number.isFinite(place.lat) &&
      Number.isFinite(place.lon) &&
      place.source === "TravelMind curated coordinates" &&
      Boolean(place.address)
    )).toBe(true);
  });
});
