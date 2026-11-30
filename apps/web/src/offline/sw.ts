/**
 * RailSpot's service worker (ADR-0023): the application opens without a network, and the last
 * answers of the API are shown, marked with their age, when the network fails (D-0078).
 *
 * Event wiring only: what is kept and for how long is decided by `rules.ts`, tested on its own;
 * the end-to-end tests exercise this file in Chromium.
 */
import {
  expired,
  handlingOf,
  RESULTS_CACHE,
  SAVED_AT_HEADER,
  SHELL_CACHE,
  stamped,
  toForget,
} from "./rules";

declare const self: ServiceWorkerGlobalScope;

/** The key the application's page is kept under: every route serves the same page. */
const PAGE_KEY = "/";

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(activate());
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const handling = handlingOf(
    request.method,
    new URL(request.url),
    request.mode,
    self.location.origin,
  );
  switch (handling) {
    case "result":
      event.respondWith(result(request));
      return;
    case "asset":
      event.respondWith(asset(request));
      return;
    case "page":
      event.respondWith(page(request));
      return;
    case "pass":
      return;
  }
});

/** Drop the caches of earlier versions and the answers past their time; serve open pages. */
async function activate(): Promise<void> {
  const names = await caches.keys();
  await Promise.all(
    names
      .filter((name) => name !== SHELL_CACHE && name !== RESULTS_CACHE)
      .map((name) => caches.delete(name)),
  );
  await forget();
  await self.clients.claim();
}

/** An answer of the API: from the network and kept; the kept one if the network fails. */
async function result(request: Request): Promise<Response> {
  const cache = await caches.open(RESULTS_CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) {
      await cache.put(request, await stamped(response.clone(), new Date()));
      await forget();
    }
    return response;
  } catch (error) {
    const kept = await cache.match(request);
    if (kept !== undefined && !expired(kept.headers.get(SAVED_AT_HEADER), Date.now())) {
      return kept;
    }
    throw error;
  }
}

/** A file of the application: hashed names never change, so a kept copy is always right. */
async function asset(request: Request): Promise<Response> {
  const cache = await caches.open(SHELL_CACHE);
  const kept = await cache.match(request);
  if (kept !== undefined) {
    return kept;
  }
  const response = await fetch(request);
  if (response.ok) {
    await cache.put(request, response.clone());
  }
  return response;
}

/** A page: from the network and kept; the kept page if the network fails. */
async function page(request: Request): Promise<Response> {
  const cache = await caches.open(SHELL_CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) {
      await cache.put(PAGE_KEY, response.clone());
    }
    return response;
  } catch (error) {
    const kept = await cache.match(PAGE_KEY);
    if (kept !== undefined) {
      return kept;
    }
    throw error;
  }
}

/** Delete the kept answers past their time and the oldest beyond the bound. */
async function forget(): Promise<void> {
  const cache = await caches.open(RESULTS_CACHE);
  const requests = await cache.keys();
  const kept = await Promise.all(
    requests.map(async (request) => ({
      key: request.url,
      savedAt: (await cache.match(request))?.headers.get(SAVED_AT_HEADER) ?? null,
    })),
  );
  await Promise.all(toForget(kept, Date.now()).map((key) => cache.delete(key)));
}
