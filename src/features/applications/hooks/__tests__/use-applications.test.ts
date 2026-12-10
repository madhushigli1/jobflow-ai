import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Application } from "@/shared/types";

const { list, update } = vi.hoisted(() => ({ list: vi.fn(), update: vi.fn() }));

vi.mock("@/shared/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/shared/lib/api-client")>();
  return { ...actual, api: { applications: { list, update } } };
});

import { ConflictError } from "@/shared/lib/api-client";
import { useApplications } from "../use-applications";

const card = (overrides: Partial<Application> = {}): Application => ({
  id: "a1",
  job: {
    id: "j1",
    title: "Engineer",
    company: { name: "Acme", logo: "A", brand: "", size: "", industry: "" },
    location: "Remote",
    salaryMin: 1,
    salaryMax: 2,
    matchScore: 80,
  },
  stage: "applied",
  appliedAt: "2026-12-01T00:00:00Z",
  timeline: [],
  version: 1,
  ...overrides,
});

beforeEach(() => {
  list.mockResolvedValue({ data: [card()], meta: { total: 1, page: 1, pageSize: 1 } });
  update.mockReset();
});

async function loaded() {
  const hook = renderHook(() => useApplications());
  await waitFor(() => expect(hook.result.current.loading).toBe(false));
  return hook;
}

describe("useApplications", () => {
  it("moves a card and keeps the saved version", async () => {
    update.mockResolvedValue(card({ stage: "interview", version: 2 }));
    const { result } = await loaded();

    await act(() => result.current.move("a1", "interview"));

    expect(update).toHaveBeenCalledWith("a1", { version: 1, stage: "interview" });
    expect(result.current.applications[0]).toMatchObject({ stage: "interview", version: 2 });
    expect(result.current.error).toBeNull();
  });

  it("shows the server copy when the save conflicts", async () => {
    update.mockRejectedValue(new ConflictError(card({ stage: "offer", version: 5 })));
    const { result } = await loaded();

    await act(() => result.current.move("a1", "interview"));

    expect(result.current.applications[0]).toMatchObject({ stage: "offer", version: 5 });
    expect(result.current.error).toMatch(/another tab/);
  });

  it("puts the card back when the save fails", async () => {
    update.mockRejectedValue(new Error("offline"));
    const { result } = await loaded();

    await act(() => result.current.move("a1", "rejected"));

    expect(result.current.applications[0].stage).toBe("applied");
    expect(result.current.error).toBe("Could not save. Please try again.");
  });
});
