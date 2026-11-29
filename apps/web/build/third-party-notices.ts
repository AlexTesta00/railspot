/**
 * Vite plugin that ships the licence notices of every third-party package in the bundle.
 *
 * The MIT-style licences of the bundled packages require their copyright and permission notices to
 * accompany the code. The plugin reads the modules Rollup put into the bundle, finds the package
 * of each one, and emits `third-party-notices.txt` with every package's name, version, licence and
 * licence text. A bundled package without a licence text fails the build: an incomplete notice is
 * worse than none.
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, sep } from "node:path";

import type { Plugin } from "vite";

export const NOTICES_FILE = "third-party-notices.txt";
const NODE_MODULES = `${sep}node_modules${sep}`;
const LICENCE_FILE = /^(licen[cs]e|copying)(\.(md|txt))?$/iu;

export interface BundledPackage {
  name: string;
  version: string;
  licence: string;
  text: string;
}

/** The directory of the installed package a bundled module belongs to, or null for own code. */
export function packageRootOf(moduleId: string): string | null {
  if (moduleId.startsWith("\0")) {
    return null;
  }
  const path = moduleId.split("?")[0] ?? moduleId;
  const index = path.lastIndexOf(NODE_MODULES);
  if (index < 0) {
    return null;
  }
  const rest = path.slice(index + NODE_MODULES.length).split(sep);
  const depth = rest[0]?.startsWith("@") === true ? 2 : 1;
  if (rest.length <= depth) {
    return null;
  }
  return path.slice(0, index + NODE_MODULES.length) + rest.slice(0, depth).join(sep);
}

/** Read a package's identity and licence text from its directory. */
export function readPackage(root: string): BundledPackage {
  const manifest = JSON.parse(readFileSync(join(root, "package.json"), "utf8")) as {
    name?: string;
    version?: string;
    license?: string;
  };
  const licenceFile = readdirSync(root).find((file) => LICENCE_FILE.test(file));
  if (manifest.name === undefined || manifest.version === undefined) {
    throw new Error(`${root}: package.json has no name or version`);
  }
  if (licenceFile === undefined) {
    throw new Error(`${manifest.name}: no licence text found in ${root}`);
  }
  return {
    name: manifest.name,
    version: manifest.version,
    licence: manifest.license ?? "see the licence text",
    text: readFileSync(join(root, licenceFile), "utf8").trim(),
  };
}

/** The notices document, packages sorted by name. */
export function renderNotices(packages: readonly BundledPackage[]): string {
  const sections = [...packages]
    .sort((left, right) => left.name.localeCompare(right.name))
    .map((item) => `${item.name} ${item.version} (${item.licence})\n\n${item.text}`);
  return (
    ["Third-party software included in the RailSpot web application", ...sections].join(
      `\n\n${"-".repeat(80)}\n\n`,
    ) + "\n"
  );
}

/**
 * @param generatedFrom Directories of packages whose code a generator copied into RailSpot's own
 * sources (the API client runtime written by `@hey-api/openapi-ts`): their notices are due too.
 */
export function thirdPartyNotices(generatedFrom: readonly string[] = []): Plugin {
  return {
    name: "railspot-third-party-notices",
    apply: "build",
    generateBundle(_options, bundle) {
      const roots = new Set<string>(generatedFrom);
      for (const output of Object.values(bundle)) {
        if (output.type !== "chunk") {
          continue;
        }
        for (const moduleId of Object.keys(output.modules)) {
          const root = packageRootOf(moduleId);
          if (root !== null && existsSync(join(root, "package.json"))) {
            roots.add(root);
          }
        }
      }
      this.emitFile({
        type: "asset",
        fileName: NOTICES_FILE,
        source: renderNotices([...roots].map(readPackage)),
      });
    },
  };
}
