"use client";

import * as React from "react";
import { ApiError, type AiResult, type AiSource } from "@/shared/lib/api-client";
import { track } from "@/shared/lib/analytics";

/** Runs one AI request at a time, cancelling the previous one, and tracks its state. */
export function useAiRequest<T>(
  tool: string,
  run: (signal: AbortSignal) => Promise<AiResult<T>>,
) {
  const [result, setResult] = React.useState<T | null>(null);
  const [source, setSource] = React.useState<AiSource | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(false);
  const controller = React.useRef<AbortController | null>(null);

  React.useEffect(() => () => controller.current?.abort(), []);

  const start = React.useCallback(async () => {
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setLoading(true);
    setError(null);
    setResult(null);
    setSource(null);
    try {
      const response = await run(current.signal);
      setResult(response.result);
      setSource(response.source);
      track("ai_tool_used", { tool, source: response.source });
    } catch (err) {
      if (current.signal.aborted) return;
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      if (controller.current === current) setLoading(false);
    }
  }, [run, tool]);

  return { result, source, error, loading, start };
}
