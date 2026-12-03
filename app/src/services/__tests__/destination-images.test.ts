import { afterEach, describe, expect, it, vi } from "vitest";
import { getDestinationImage } from "../destination-images";

describe("getDestinationImage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("uses the attributed Red Fort photo for Delhi and New Delhi", async () => {
    const delhi = await getDestinationImage("Delhi, India");
    const newDelhi = await getDestinationImage("New Delhi, India");

    expect(delhi?.alt).toBe("Red Fort, Delhi");
    expect(delhi?.attributionText).toBe("Jakub Hałun");
    expect(delhi?.licenseText).toBe("CC BY-SA 4.0");
    expect(newDelhi?.url).toBe(delhi?.url);
  });

  it("uses the attributed Howrah Bridge photo for Howrah and West Bengal", async () => {
    const howrah = await getDestinationImage("Howrah, West Bengal");
    const westBengal = await getDestinationImage("West Bengal, India");
    const westBengalWithoutSpace = await getDestinationImage("westbengal");
    const commonMisspelling = await getDestinationImage("howarah");

    expect(howrah?.alt).toContain("Howrah Bridge");
    expect(howrah?.attributionText).toBe("Bernard Gagnon");
    expect(howrah?.licenseText).toBe("CC BY-SA 3.0");
    expect(westBengal?.url).toBe(howrah?.url);
    expect(westBengalWithoutSpace?.url).toBe(howrah?.url);
    expect(commonMisspelling?.url).toBe(howrah?.url);
  });

  it("uses an attributed Gateway of India photo for Mumbai and Bombay", async () => {
    const mumbai = await getDestinationImage("Mumbai, Maharashtra");
    const bombay = await getDestinationImage("Bombay, India");

    expect(mumbai?.alt).toContain("Gateway of India");
    expect(mumbai?.attributionText).toBe("SriSriChinmaya");
    expect(mumbai?.licenseText).toBe("CC BY-SA 4.0");
    expect(bombay?.url).toBe(mumbai?.url);
  });

  it("uses the attributed Ayyanar Falls photo for Rajapalayam", async () => {
    const rajapalayam = await getDestinationImage("Rajapalayam, Tamil Nadu");
    const falls = await getDestinationImage("Ayyanar Falls, Tamil Nadu");

    expect(rajapalayam?.alt).toContain("Ayyanar Falls");
    expect(rajapalayam?.attributionText).toBe("Ramesh39ch");
    expect(rajapalayam?.licenseText).toBe("CC BY-SA 4.0");
    expect(falls?.url).toBe(rajapalayam?.url);
  });

  it("uses an attributed Nellaiappar Temple tower photo for Tirunelveli", async () => {
    const tirunelveli = await getDestinationImage("Tirunelveli, Tamil Nadu");
    const nellai = await getDestinationImage("Nellai, India");

    expect(tirunelveli?.alt).toContain("Nellaiappar Temple tower");
    expect(tirunelveli?.attributionText).toBe("Theni.M.Subramani");
    expect(tirunelveli?.licenseText).toBe("CC BY-SA 3.0");
    expect(nellai?.url).toBe(tirunelveli?.url);
  });

  it("uses an attributed Palani hill temple photo for Palani", async () => {
    const palani = await getDestinationImage("Palani, Tamil Nadu");
    const temple = await getDestinationImage("Dhandayuthapani Swamy Temple");

    expect(palani?.alt).toContain("Palani hill");
    expect(palani?.attributionText).toBe("Challiyan");
    expect(palani?.licenseText).toBe("CC BY-SA 4.0");
    expect(temple?.url).toBe(palani?.url);
  });

  it("uses an attributed Yelagiri Hills sightseeing photo for Jolarpettai", async () => {
    const jolarpettai = await getDestinationImage("Jolarpettai, Tamil Nadu");
    const jolarpet = await getDestinationImage("Jolarpet");

    expect(jolarpettai?.alt).toContain("Yelagiri Hills");
    expect(jolarpettai?.attributionText).toBe("mckaysavage");
    expect(jolarpettai?.licenseText).toBe("CC BY 2.0");
    expect(jolarpet?.url).toBe(jolarpettai?.url);
  });

  it("uses an attributed Dindigul Rock Fort photo for common destination spellings", async () => {
    const dindigul = await getDestinationImage("Dindigul, Tamil Nadu");
    const commonSpelling = await getDestinationImage("Dindugal");

    expect(dindigul?.alt).toContain("Dindigul Rock Fort");
    expect(dindigul?.attributionText).toBe("Balamurugan");
    expect(dindigul?.licenseText).toBe("CC BY-SA 4.0");
    expect(commonSpelling?.url).toBe(dindigul?.url);
  });

  it("uses an attributed Nagercoil city photo", async () => {
    const image = await getDestinationImage("Nagercoil, Tamil Nadu");

    expect(image?.alt).toContain("Nagercoil");
    expect(image?.attributionUrl).toContain("A_view_of_Nagercoil");
    expect(image?.attributionText).toBe("Arunpnair 787");
    expect(image?.licenseText).toBe("CC BY-SA 4.0");
  });

  it("uses an attributed Cologne Cathedral photo for Germany", async () => {
    const germany = await getDestinationImage("Germany");
    const cologne = await getDestinationImage("Cologne, Germany");

    expect(germany?.alt).toContain("Cologne Cathedral");
    expect(germany?.attributionText).toBe("Skirti.codes");
    expect(germany?.licenseText).toBe("CC BY 4.0");
    expect(cologne?.url).toBe(germany?.url);
  });

  it("prefers Commons image titles that match the complete destination", async () => {
    const response = {
      query: {
        pages: {
          partial: {
            index: 1,
            title: "File:Example View.jpg",
            imageinfo: [{ thumburl: "https://commons.example/partial.jpg" }],
          },
          exact: {
            index: 2,
            title: "File:Example Bay Lighthouse.jpg",
            imageinfo: [{
              thumburl: "https://commons.example/example-bay.jpg",
              descriptionurl: "https://commons.wikimedia.org/wiki/File:Example_Bay_Lighthouse.jpg",
              extmetadata: {
                Artist: { value: "Commons photographer" },
                LicenseShortName: { value: "CC BY 4.0" },
                LicenseUrl: { value: "https://creativecommons.org/licenses/by/4.0/" },
              },
            }],
          },
        },
      },
    };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(response), { status: 200 }),
    );

    const image = await getDestinationImage("Example Bay");

    expect(image?.url).toBe("https://commons.example/example-bay.jpg");
    expect(image?.attributionText).toBe("Commons photographer");
    expect(image?.licenseText).toBe("CC BY 4.0");
  });

  it("uses the attributed Mettupalayam town panorama", async () => {
    const image = await getDestinationImage("Mettupalayam, Tamil Nadu");

    expect(image?.alt).toContain("Mettupalayam town");
    expect(image?.url).toContain("Mettupalayam_from_Kothagir_Ghats");
    expect(image?.attributionUrl).toContain("commons.wikimedia.org/wiki/File:");
    expect(image?.attributionText).toBe("Premnath.T.Murkoth");
    expect(image?.licenseUrl).toBe("https://creativecommons.org/licenses/by-sa/3.0/");
  });

  it("uses the credited Tuticorin port terminal photo for both city names", async () => {
    const tuticorin = await getDestinationImage("Tuticorin, Tamil Nadu");
    const thoothukudi = await getDestinationImage("Thoothukudi, Tamil Nadu");
    const commonMisspelling = await getDestinationImage("Tuticorn");

    expect(tuticorin?.alt).toContain("Container ship");
    expect(tuticorin?.attributionText).toBe("V.O. Chidambaranar Port Authority");
    expect(tuticorin?.licenseText).toBe("GODL-India");
    expect(thoothukudi?.url).toBe(tuticorin?.url);
    expect(commonMisspelling?.url).toBe(tuticorin?.url);
  });

  it("uses licensed local photos for Tiruchendur and Tiruppur spellings", async () => {
    const tiruchendur = await getDestinationImage("Tiruchendur, Tamil Nadu");
    const thiruchendur = await getDestinationImage("Thiruchendur");
    const tiruppur = await getDestinationImage("Tiruppur, Tamil Nadu");
    const tirupur = await getDestinationImage("Tirupur");

    expect(tiruchendur?.alt).toContain("Tiruchendur Murugan Temple");
    expect(tiruchendur?.attributionText).toBe("Aravind Sivaraj");
    expect(tiruchendur?.licenseText).toBe("CC BY-SA 3.0");
    expect(thiruchendur?.url).toBe(tiruchendur?.url);
    expect(tiruppur?.alt).toContain("garment factory");
    expect(tiruppur?.attributionText).toBe("Fabrics for Freedom");
    expect(tiruppur?.licenseText).toBe("CC BY 2.0");
    expect(tirupur?.url).toBe(tiruppur?.url);
  });
});
