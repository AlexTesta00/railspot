/**
 * Vite plugin that serves and emits the web app manifest of the installable application (ADR-0023).
 *
 * The manifest's name and description are user-facing text, so they come from the Italian catalogue
 * like every other text; its colours come from the design tokens (ADR-0022).
 */
import type { Plugin } from "vite";

export const MANIFEST_FILE = "manifest.webmanifest";

/** What the manifest says and shows, from the catalogue and the tokens. */
export interface ManifestSource {
  readonly name: string;
  readonly description: string;
  /** The colour of the launch screen and of the system bars, as `#rrggbb`. */
  readonly color: string;
}

/** The web app manifest of RailSpot, in Italian. */
export function webAppManifest(source: ManifestSource): Record<string, unknown> {
  return {
    id: "/",
    name: source.name,
    short_name: source.name,
    description: source.description,
    lang: "it",
    dir: "ltr",
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: source.color,
    theme_color: source.color,
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      {
        src: "/icons/icon-maskable-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ],
  };
}

/** Serve the manifest in development and emit it with the build. */
export function webAppManifestPlugin(source: ManifestSource): Plugin {
  const manifest = `${JSON.stringify(webAppManifest(source), null, 2)}\n`;
  return {
    name: "railspot-web-app-manifest",
    configureServer(server) {
      server.middlewares.use(`/${MANIFEST_FILE}`, (_request, response) => {
        response.setHeader("Content-Type", "application/manifest+json");
        response.end(manifest);
      });
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: MANIFEST_FILE, source: manifest });
    },
  };
}
