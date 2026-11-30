import { describe, expect, it } from "vitest";

import { webAppManifest } from "./web-app-manifest.ts";

describe("webAppManifest", () => {
  const manifest = webAppManifest({
    name: "RailSpot",
    description: "Dove attendere il treno.",
    color: "#0b2545",
  });

  it("names the application in Italian and opens it on its own", () => {
    expect(manifest).toMatchObject({
      name: "RailSpot",
      short_name: "RailSpot",
      description: "Dove attendere il treno.",
      lang: "it",
      start_url: "/",
      scope: "/",
      display: "standalone",
      background_color: "#0b2545",
      theme_color: "#0b2545",
    });
  });

  it("offers plain icons and an adaptive one", () => {
    expect(manifest.icons).toEqual([
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      {
        src: "/icons/icon-maskable-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ]);
  });
});
