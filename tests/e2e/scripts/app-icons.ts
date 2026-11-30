/**
 * Render the icons of the installable application from the mark, `apps/web/public/favicon.svg`,
 * with the Chromium that Playwright installs for the end-to-end tests (ADR-0023).
 *
 * Run `pnpm icons:generate` from the repository root after changing the mark; the PNG files are
 * committed next to it in `apps/web/public/icons/`. Plain icons are the mark itself; the adaptive
 * ones ("maskable") put the mark inside the safe zone on a full giallo segnale square, because
 * the system cuts them to its own shape, and iOS gets one of those for its home screen.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { chromium } from "@playwright/test";

const PUBLIC = new URL("../../../apps/web/public/", import.meta.url);
/** Giallo segnale, the colour of the mark's tile (packages/design-tokens). */
const TILE = "#ffc629";
/** Share of the side the mark takes in an adaptive icon: its whole tile stays in the safe zone. */
const SAFE_SHARE = 0.62;

interface Icon {
  readonly file: string;
  readonly size: number;
  readonly adaptive: boolean;
}

const ICONS: readonly Icon[] = [
  { file: "icon-192.png", size: 192, adaptive: false },
  { file: "icon-512.png", size: 512, adaptive: false },
  { file: "icon-maskable-512.png", size: 512, adaptive: true },
  { file: "apple-touch-icon.png", size: 180, adaptive: true },
];

const mark = `data:image/svg+xml,${encodeURIComponent(readFileSync(new URL("favicon.svg", PUBLIC), "utf8"))}`;

function html(icon: Icon): string {
  const side = icon.adaptive ? `${String(SAFE_SHARE * 100)}%` : "100%";
  const ground = icon.adaptive ? TILE : "transparent";
  return `<!doctype html><html><body style="margin:0;width:${String(icon.size)}px;height:${String(icon.size)}px;display:grid;place-items:center;background:${ground}"><img src="${mark}" alt="" style="width:${side};height:${side}"></body></html>`;
}

const browser = await chromium.launch();
try {
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  for (const icon of ICONS) {
    await page.setViewportSize({ width: icon.size, height: icon.size });
    await page.setContent(html(icon));
    await page.screenshot({
      path: fileURLToPath(new URL(`icons/${icon.file}`, PUBLIC)),
      omitBackground: !icon.adaptive,
    });
  }
} finally {
  await browser.close();
}
