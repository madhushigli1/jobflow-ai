"use client";

import * as React from "react";
import { api, ApiError, type JobQuery, toQueryString } from "@/shared/lib/api-client";
import type { Job } from "@/shared/types";
import { useDebouncedValue } from "@/shared/hooks/use-debounced-value";
import type { JobFilters } from "../types";

interface Loaded {
  key: string;
  jobs: Job[];
  error: string | null;
}

/**
 * Fetches jobs for the given filters. Search is debounced; every other filter
 * change refetches immediately. A newer request aborts the one in flight, and
 * `loading` is true until the response for the current filters arrives.
 */
export function useJobs(filters: JobFilters) {
  const debouncedSearch = useDebouncedValue(filters.search, 300);
  const query: JobQuery = React.useMemo(
    () => ({
      search: debouncedSearch,
      workMode: filters.workMode,
      type: filters.type,
      level: filters.level,
      minSalary: filters.minSalary,
      sort: filters.sort,
    }),
    [debouncedSearch, filters.workMode, filters.type, filters.level, filters.minSalary, filters.sort],
  );
  const key = toQueryString(query);
  const [loaded, setLoaded] = React.useState<Loaded | null>(null);

  React.useEffect(() => {
    const controller = new AbortController();
    api.jobs
      .list(query, { signal: controller.signal })
      .then((res) => setLoaded({ key, jobs: res.data, error: null }))
      .catch((err) => {
        if (controller.signal.aborted) return;
        const message = err instanceof ApiError ? err.message : "Could not load jobs.";
        setLoaded({ key, jobs: [], error: message });
      });
    return () => controller.abort();
  }, [key, query]);

  const current = loaded?.key === key ? loaded : null;
  return { jobs: current?.jobs ?? loaded?.jobs ?? [], loading: !current, error: current?.error ?? null };
}
