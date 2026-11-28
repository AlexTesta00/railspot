import { mkdtemp, readdir, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

import { createClient } from "@hey-api/openapi-ts";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

import { generatorConfig } from "../openapi-ts.config";

const packageRoot = path.resolve(import.meta.dirname, "..");
const committedDirectory = path.join(packageRoot, "src", "generated");

async function listFiles(directory: string): Promise<string[]> {
  const entries = await readdir(directory, { recursive: true, withFileTypes: true });
  return entries
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(directory, path.join(entry.parentPath, entry.name)))
    .map((file) => file.split(path.sep).join("/"))
    .sort();
}

async function readNormalized(file: string): Promise<string> {
  // Line endings are normalised so the comparison is identical on Windows runners.
  return (await readFile(file, "utf8")).replaceAll("\r\n", "\n");
}

describe("generated client", () => {
  let freshDirectory: string;

  beforeAll(async () => {
    freshDirectory = await mkdtemp(path.join(tmpdir(), "railspot-api-client-"));
    await createClient({
      ...generatorConfig,
      input: path.join(packageRoot, generatorConfig.input),
      output: { path: freshDirectory },
      logs: { file: false, level: "silent" },
    });
  });

  afterAll(async () => {
    await rm(freshDirectory, { recursive: true, force: true });
  });

  it("is up to date with apps/api/openapi.json (run `pnpm api:generate` if not)", async () => {
    const committedFiles = await listFiles(committedDirectory);

    expect(await listFiles(freshDirectory)).toEqual(committedFiles);
    for (const file of committedFiles) {
      const fresh = await readNormalized(path.join(freshDirectory, file));
      const committed = await readNormalized(path.join(committedDirectory, file));
      expect(fresh, file).toBe(committed);
    }
  });
});
