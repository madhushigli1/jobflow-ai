import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

const { create } = vi.hoisted(() => ({ create: vi.fn() }));

vi.mock("@/shared/lib/api-client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/shared/lib/api-client")>();
  return { ...actual, api: { applications: { create } } };
});

import { ApplyButton } from "../apply-button";

describe("ApplyButton", () => {
  it("tracks the application and links to the tracker", async () => {
    create.mockResolvedValue({ id: "a1", stage: "applied", version: 1 });
    render(<ApplyButton jobId="j1" initial={null} />);

    await userEvent.click(screen.getByRole("button", { name: /one-click apply/i }));

    expect(create).toHaveBeenCalledWith("j1", "applied");
    expect(await screen.findByText(/application tracked/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /view in tracker/i })).toHaveAttribute("href", "/dashboard");
  });

  it("shows an error when saving fails", async () => {
    create.mockRejectedValue(new Error("offline"));
    render(<ApplyButton jobId="j1" initial={null} />);

    await userEvent.click(screen.getByRole("button", { name: /save for later/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Could not save");
  });
});
