import { shallowRef, type ShallowRef } from "vue";

import type { ApiResult } from "@/api/results";

/** The outcome of the latest request of a view, and how to start one. */
export interface Request<T> {
  /** `undefined` before any request, `null` while one is in flight. */
  readonly result: ShallowRef<ApiResult<T> | null | undefined>;
  /** Start a request; the outcome of an earlier one that ends later is ignored. */
  run(load: () => Promise<ApiResult<T>>): Promise<void>;
  /** Forget the outcome, as before any request. */
  reset(): void;
}

/** Track the latest request of a view, so that a slow earlier answer never overwrites it. */
export function useRequest<T>(): Request<T> {
  const result = shallowRef<ApiResult<T> | null | undefined>(undefined);
  let latest = 0;

  async function run(load: () => Promise<ApiResult<T>>): Promise<void> {
    latest += 1;
    const ticket = latest;
    result.value = null;
    const outcome = await load();
    if (ticket === latest) {
      result.value = outcome;
    }
  }

  function reset(): void {
    latest += 1;
    result.value = undefined;
  }

  return { result, run, reset };
}
