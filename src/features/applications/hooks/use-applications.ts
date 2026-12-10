"use client";

import * as React from "react";
import { api, ApiError, ConflictError } from "@/shared/lib/api-client";
import { track } from "@/shared/lib/analytics";
import type { Application, ApplicationStage } from "@/shared/types";

export function replaceApplication(list: Application[], next: Application): Application[] {
  return list.map((item) => (item.id === next.id ? next : item));
}

export function withStage(list: Application[], id: string, stage: ApplicationStage): Application[] {
  return list.map((item) => (item.id === id ? { ...item, stage } : item));
}

/**
 * Loads the signed-in user's applications and moves cards between stages.
 * A move updates the board at once, then saves with the card's version; if
 * the save fails the card goes back, and a 409 replaces it with the server copy.
 */
export function useApplications() {
  const [applications, setApplications] = React.useState<Application[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const latest = React.useRef<Application[]>([]);

  React.useEffect(() => {
    latest.current = applications;
  }, [applications]);

  React.useEffect(() => {
    let active = true;
    api.applications
      .list()
      .then((res) => active && setApplications(res.data))
      .catch(() => active && setError("Could not load your applications. Refresh to try again."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const move = React.useCallback(async (id: string, stage: ApplicationStage) => {
    const before = latest.current.find((item) => item.id === id);
    if (!before || before.stage === stage) return;
    setError(null);
    setApplications((prev) => withStage(prev, id, stage));
    try {
      const saved = await api.applications.update(id, { version: before.version, stage });
      setApplications((prev) => replaceApplication(prev, saved));
      track("application_moved", { from: before.stage, to: stage });
    } catch (err) {
      if (err instanceof ConflictError) {
        setApplications((prev) => replaceApplication(prev, err.current));
        setError("That card was changed in another tab, so it now shows the latest version.");
      } else {
        setApplications((prev) => replaceApplication(prev, before));
        setError(err instanceof ApiError ? err.message : "Could not save. Please try again.");
      }
    }
  }, []);

  return { applications, loading, error, move };
}
