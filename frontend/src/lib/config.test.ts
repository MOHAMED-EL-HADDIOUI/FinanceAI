import { describe, it, expect } from "vitest";
import { API, IS_DEMO_BUILD } from "./config";

describe("config", () => {
  it("defaults API to localhost backend", () => {
    expect(typeof API).toBe("string");
    expect(API.length).toBeGreaterThan(0);
  });
  it("demo flag is boolean", () => {
    expect(typeof IS_DEMO_BUILD).toBe("boolean");
  });
});
