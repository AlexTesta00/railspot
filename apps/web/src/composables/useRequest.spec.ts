import { describe, expect, it } from "vitest";

import type { ApiResult } from "@/api/results";
import { useRequest } from "@/composables/useRequest";

function deferred() {
  let resolve: (value: ApiResult<string>) => void = () => undefined;
  const promise = new Promise<ApiResult<string>>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

describe("useRequest", () => {
  it("is idle, then in flight, then holds the outcome", async () => {
    const request = useRequest<string>();
    const answer = deferred();

    expect(request.result.value).toBeUndefined();
    const running = request.run(() => answer.promise);
    expect(request.result.value).toBeNull();
    answer.resolve({ kind: "ok", data: "first" });
    await running;

    expect(request.result.value).toEqual({ kind: "ok", data: "first" });
    request.reset();
    expect(request.result.value).toBeUndefined();
  });

  it("ignores an earlier answer that arrives after a later one", async () => {
    const request = useRequest<string>();
    const slow = deferred();
    const fast = deferred();

    const first = request.run(() => slow.promise);
    const second = request.run(() => fast.promise);
    fast.resolve({ kind: "ok", data: "later question" });
    await second;
    slow.resolve({ kind: "ok", data: "earlier question" });
    await first;

    expect(request.result.value).toEqual({ kind: "ok", data: "later question" });
  });
});
