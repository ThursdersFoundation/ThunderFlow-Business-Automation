import { act, renderHook } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { useDebounce } from "@/hooks/useDebounce";
import { useLocalStorage } from "@/hooks/useLocalStorage";
import { usePagination } from "@/hooks/usePagination";

describe("useDebounce", () => {
  it("delays value updates", () => {
    vi.useFakeTimers();
    const { result, rerender } = renderHook(({ value }) => useDebounce(value, 200), {
      initialProps: { value: "a" },
    });
    rerender({ value: "ab" });
    expect(result.current).toBe("a");
    act(() => {
      vi.advanceTimersByTime(250);
    });
    expect(result.current).toBe("ab");
    vi.useRealTimers();
  });
});

describe("useLocalStorage", () => {
  it("persists values to localStorage", () => {
    const { result } = renderHook(() => useLocalStorage<string>("tf.test-key", "initial"));
    expect(result.current[0]).toBe("initial");

    act(() => result.current[1]("updated"));
    expect(result.current[0]).toBe("updated");
    expect(window.localStorage.getItem("tf.test-key")).toBe(JSON.stringify("updated"));
  });

  it("accepts updater functions", () => {
    const { result } = renderHook(() => useLocalStorage<number>("tf.counter", 1));
    act(() => result.current[1]((prev) => prev + 5));
    expect(result.current[0]).toBe(6);
  });
});

describe("usePagination", () => {
  it("clamps page changes to the synced page count", () => {
    const { result } = renderHook(() => usePagination(10));
    act(() => result.current.syncMeta({ page: 1, size: 10, total: 25, pages: 3 }));

    act(() => result.current.setPage(99));
    expect(result.current.page).toBe(3);

    act(() => result.current.prev());
    expect(result.current.page).toBe(2);
    expect(result.current.canNext).toBe(true);
    expect(result.current.canPrev).toBe(true);
  });
});
