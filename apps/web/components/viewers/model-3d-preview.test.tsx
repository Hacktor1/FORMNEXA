import { describe, expect, it, vi } from "vitest";
import { attachViewerEvents } from "./model-3d-preview";

// The real @google/model-viewer web component is not exercised in this unit
// test; only the listener registration/cleanup contract is covered.
vi.mock("@google/model-viewer", () => ({}));

class FakeElement {
  private listeners = new Map<string, Set<(event: Event) => void>>();

  addEventListener(type: string, listener: (event: Event) => void): void {
    const set = this.listeners.get(type) ?? new Set<(event: Event) => void>();
    set.add(listener);
    this.listeners.set(type, set);
  }

  removeEventListener(type: string, listener: (event: Event) => void): void {
    this.listeners.get(type)?.delete(listener);
  }

  listenerCount(type: string): number {
    return this.listeners.get(type)?.size ?? 0;
  }

  dispatch(type: "load" | "error"): void {
    for (const listener of this.listeners.get(type) ?? []) {
      listener(new Event(type));
    }
  }
}

describe("attachViewerEvents", () => {
  it("attaches load/error listeners and removes the same ones on cleanup", () => {
    const element = new FakeElement();
    const onLoad = vi.fn();
    const onError = vi.fn();

    const cleanup = attachViewerEvents(element, onLoad, onError);

    expect(element.listenerCount("load")).toBe(1);
    expect(element.listenerCount("error")).toBe(1);

    element.dispatch("load");
    element.dispatch("error");
    expect(onLoad).toHaveBeenCalledTimes(1);
    expect(onError).toHaveBeenCalledTimes(1);

    cleanup();

    expect(element.listenerCount("load")).toBe(0);
    expect(element.listenerCount("error")).toBe(0);

    // After cleanup the old element must not touch the stale handlers.
    element.dispatch("load");
    element.dispatch("error");
    expect(onLoad).toHaveBeenCalledTimes(1);
    expect(onError).toHaveBeenCalledTimes(1);
  });
});
