import { describe, expect, it, vi } from "vitest";
import { ApiError, ConflictError, createApi, toQueryString } from "../api-client";

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

describe("toQueryString", () => {
  it("repeats array filters and drops empty values", () => {
    expect(
      toQueryString({ search: "react", workMode: ["Remote", "Hybrid"], minSalary: 0, sort: "match" }),
    ).toBe("?search=react&workMode=Remote&workMode=Hybrid&sort=match");
    expect(toQueryString({})).toBe("");
  });
});

describe("createApi", () => {
  it("sends JSON and returns the parsed body", async () => {
    const transport = vi.fn().mockResolvedValue(json(200, { data: [], meta: { total: 0 } }));
    const api = createApi(transport);
    await api.jobs.list({ search: "stripe" });
    expect(transport).toHaveBeenCalledWith(
      "/api/jobs?search=stripe",
      expect.objectContaining({ headers: { "Content-Type": "application/json" } }),
    );
  });

  it("turns a 409 into a ConflictError carrying the server copy", async () => {
    const current = { id: "a1", version: 3, stage: "offer" };
    const api = createApi(vi.fn().mockResolvedValue(json(409, { detail: "changed", current })));
    const error = await api.applications.update("a1", { version: 1, stage: "applied" }).catch((e) => e);
    expect(error).toBeInstanceOf(ConflictError);
    expect(error.current).toEqual(current);
  });

  it("surfaces the API's message and status", async () => {
    const api = createApi(vi.fn().mockResolvedValue(json(429, { detail: "Too many requests" })));
    const error = await api.ai.scoreMatch("x".repeat(60)).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(429);
    expect(error.message).toBe("Too many requests");
  });

  it("returns null for a missing job instead of throwing", async () => {
    const api = createApi(vi.fn().mockResolvedValue(json(404, { detail: "Job not found" })));
    await expect(api.jobs.get("nope")).resolves.toBeNull();
  });

  it("handles 204 responses", async () => {
    const api = createApi(vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    await expect(api.applications.remove("a1")).resolves.toBeUndefined();
  });
});
