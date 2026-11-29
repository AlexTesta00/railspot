import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, sep } from "node:path";

import { describe, expect, it } from "vitest";

import { packageRootOf, readPackage, renderNotices } from "./third-party-notices.ts";

const modules = `${sep}repo${sep}node_modules${sep}.pnpm${sep}vue@3.5.46${sep}node_modules${sep}`;

describe("packageRootOf", () => {
  it("finds the package of a bundled module, scoped or not", () => {
    expect(packageRootOf(`${modules}vue${sep}dist${sep}vue.js`)).toBe(`${modules}vue`);
    expect(packageRootOf(`${modules}@vue${sep}shared${sep}dist${sep}shared.js?commonjs`)).toBe(
      `${modules}@vue${sep}shared`,
    );
  });

  it("ignores own code and virtual modules", () => {
    expect(packageRootOf(`${sep}repo${sep}apps${sep}web${sep}src${sep}main.ts`)).toBeNull();
    expect(packageRootOf("\0vite/preload-helper")).toBeNull();
    expect(packageRootOf(`${modules}@vue`)).toBeNull();
  });
});

describe("readPackage", () => {
  const root = mkdtempSync(join(tmpdir(), "notices-"));

  it("reads the identity and the licence text", () => {
    const pkg = join(root, "example");
    mkdirSync(pkg);
    writeFileSync(
      join(pkg, "package.json"),
      JSON.stringify({ name: "example", version: "1.0.0", license: "MIT" }),
    );
    writeFileSync(join(pkg, "LICENSE.md"), "Copyright (c) Example\n");

    expect(readPackage(pkg)).toEqual({
      name: "example",
      version: "1.0.0",
      licence: "MIT",
      text: "Copyright (c) Example",
    });
  });

  it("refuses a package without a licence text", () => {
    const pkg = join(root, "silent");
    mkdirSync(pkg);
    writeFileSync(join(pkg, "package.json"), JSON.stringify({ name: "silent", version: "1.0.0" }));

    expect(() => readPackage(pkg)).toThrow("silent: no licence text found");
  });

  it("refuses a manifest without a name", () => {
    const pkg = join(root, "nameless");
    mkdirSync(pkg);
    writeFileSync(join(pkg, "package.json"), "{}");
    writeFileSync(join(pkg, "LICENSE"), "text");

    expect(() => readPackage(pkg)).toThrow("has no name or version");
  });
});

describe("renderNotices", () => {
  it("lists every package, sorted by name, with its licence text", () => {
    const text = renderNotices([
      { name: "vue", version: "3.5.46", licence: "MIT", text: "Vue licence" },
      { name: "@vue/shared", version: "3.5.46", licence: "MIT", text: "Shared licence" },
    ]);

    expect(text.startsWith("Third-party software")).toBe(true);
    expect(text.indexOf("@vue/shared 3.5.46 (MIT)")).toBeLessThan(text.indexOf("vue 3.5.46 (MIT)"));
    expect(text).toContain("Vue licence");
    expect(text.endsWith("\n")).toBe(true);
  });
});
