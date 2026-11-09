import { describe, it, expect } from "vitest";
import { API, IS_DEMO_BUILD } from "./config";

describe("config", () => {
  it("defaults API to relative base for reverse proxy", () => {
    expect(typeof API).toBe("string");
    expect(API).toBe("");
  });
  it("demo flag is boolean", () => {
    expect(typeof IS_DEMO_BUILD).toBe("boolean");
  });
});
