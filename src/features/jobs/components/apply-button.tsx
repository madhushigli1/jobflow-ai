"use client";

import * as React from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "motion/react";
import { Check, Zap, Bookmark, Loader2 } from "lucide-react";
import { cn } from "@/shared/utils/cn";
import { api, ApiError } from "@/shared/lib/api-client";
import { track } from "@/shared/lib/analytics";
import type { ApplicationRef } from "@/shared/types";

export function ApplyButton({
  jobId,
  initial,
  className,
}: {
  jobId: string;
  initial: ApplicationRef | null;
  className?: string;
}) {
  const [application, setApplication] = React.useState<ApplicationRef | null>(initial);
  const [pending, setPending] = React.useState<"apply" | "save" | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  const applied = application !== null && application.stage !== "saved";
  const saved = application?.stage === "saved";

  async function run(action: "apply" | "save", task: () => Promise<ApplicationRef | null>) {
    setPending(action);
    setError(null);
    try {
      const next = await task();
      setApplication(next);
      if (next) track("application_created", { stage: next.stage });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save. Please try again.");
    } finally {
      setPending(null);
    }
  }

  function apply() {
    void run("apply", async () => {
      if (saved && application) {
        return api.applications.update(application.id, {
          version: application.version,
          stage: "applied",
        });
      }
      return api.applications.create(jobId, "applied");
    });
  }

  function toggleSave() {
    void run("save", async () => {
      if (saved && application) {
        await api.applications.remove(application.id);
        return null;
      }
      return api.applications.create(jobId, "saved");
    });
  }

  return (
    <div className={cn("space-y-2.5", className)}>
      <button
        onClick={apply}
        disabled={applied || pending !== null}
        className={cn(
          "relative flex h-12 w-full items-center justify-center gap-2 overflow-hidden border-2 border-foreground text-xs font-semibold uppercase tracking-[0.06em] transition-all duration-150 enabled:hover:translate-x-[2px] enabled:hover:translate-y-[2px] enabled:active:translate-x-[4px] enabled:active:translate-y-[4px]",
          applied
            ? "bg-foreground text-background shadow-[4px_4px_0_0_hsl(var(--accent))]"
            : "bg-accent text-accent-foreground shadow-[4px_4px_0_0_hsl(var(--foreground))] hover:shadow-[2px_2px_0_0_hsl(var(--foreground))] active:shadow-none",
        )}
      >
        <AnimatePresence mode="wait" initial={false}>
          <motion.span
            key={applied ? "applied" : "apply"}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="flex items-center gap-2"
          >
            {pending === "apply" ? (
              <Loader2 className="size-4 animate-spin" />
            ) : applied ? (
              <Check className="size-4" />
            ) : (
              <Zap className="size-4" />
            )}
            {applied ? "Application tracked" : "One-click apply"}
          </motion.span>
        </AnimatePresence>
      </button>

      {applied ? (
        <Link
          href="/dashboard"
          className="label flex h-11 w-full items-center justify-center border-2 border-foreground bg-card text-foreground transition-colors hover:bg-muted"
        >
          View in tracker
        </Link>
      ) : (
        <button
          onClick={toggleSave}
          disabled={pending !== null}
          className={cn(
            "flex h-11 w-full items-center justify-center gap-2 border-2 border-foreground text-xs font-semibold uppercase tracking-[0.06em] transition-colors",
            saved ? "bg-foreground text-background" : "bg-card text-foreground hover:bg-muted",
          )}
        >
          {pending === "save" ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <Bookmark className={cn("size-4", saved && "fill-background")} />
          )}
          {saved ? "Saved to board" : "Save for later"}
        </button>
      )}

      {error && (
        <p role="alert" className="label text-accent">
          {error}
        </p>
      )}
    </div>
  );
}
