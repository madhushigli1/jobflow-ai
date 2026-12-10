"use client";

import * as React from "react";
import { motion } from "motion/react";
import { Target, Loader2, Check, X } from "lucide-react";
import { Button, Textarea, ScoreRing } from "@/shared/ui";
import { api } from "@/shared/lib/api-client";
import { useAiRequest } from "../lib/use-ai-request";
import { AiStatus } from "./ai-status";

const SAMPLE = `We're hiring a Senior Frontend Engineer to build performant, accessible
interfaces in React, Next.js, and TypeScript. You'll own a design system,
care deeply about performance and Core Web Vitals, and collaborate closely
with design. Tailwind CSS experience is a plus.`;

export function MatchScorer() {
  const [text, setText] = React.useState("");
  const run = React.useCallback((signal: AbortSignal) => api.ai.scoreMatch(text, signal), [text]);
  const { result, source, error, loading, start } = useAiRequest("match_score", run);
  const tooShort = text.trim().length < 50;

  function score() {
    if (!tooShort) void start();
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div>
        <div className="mb-2 flex items-center justify-between">
          <label htmlFor="jd" className="label text-muted-foreground">
            Paste a job description
          </label>
          <button onClick={() => setText(SAMPLE)} className="label text-accent hover:underline">
            Use sample
          </button>
        </div>
        <Textarea
          id="jd"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste the full job description to score your fit…"
          className="min-h-64"
        />
        <Button onClick={score} variant="accent" disabled={tooShort || loading} className="mt-3 w-full">
          {loading ? <Loader2 className="animate-spin" /> : <Target />}
          {loading ? "Scoring…" : "Score my fit"}
        </Button>
        <AiStatus source={source} error={error} />
      </div>

      <div className="grid min-h-64 place-items-center border-2 border-foreground bg-card p-6">
        {loading ? (
          <div className="text-center text-sm text-muted-foreground">
            <Loader2 className="mx-auto size-6 animate-spin text-accent" />
            <p className="mt-3">Comparing against your profile…</p>
          </div>
        ) : result ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            className="w-full text-center"
          >
            <div className="relative mx-auto w-fit">
              <ScoreRing value={result.score} size={120} stroke={9} showLabel={false} />
              <div className="absolute inset-0 grid place-items-center">
                <div>
                  <span className="font-serif text-5xl font-light">{result.score}</span>
                  <span className="text-sm text-muted-foreground">%</span>
                </div>
              </div>
            </div>
            <p className="mx-auto mt-4 max-w-xs text-sm text-muted-foreground">{result.summary}</p>

            <div className="mt-6 grid grid-cols-2 gap-4 border-t border-foreground pt-5 text-left">
              <div>
                <p className="label mb-2 flex items-center gap-1.5 text-accent">
                  <Check className="size-3.5" /> Matched · {result.matched.length}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {result.matched.map((s) => (
                    <span key={s} className="border border-foreground bg-accent px-2 py-0.5 font-mono text-[0.6rem] uppercase text-accent-foreground">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <p className="label mb-2 flex items-center gap-1.5 text-muted-foreground">
                  <X className="size-3.5" /> Gaps · {result.missing.length}
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {result.missing.length ? (
                    result.missing.map((s) => (
                      <span key={s} className="border border-foreground px-2 py-0.5 font-mono text-[0.6rem] uppercase text-muted-foreground">
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="text-[11px] text-muted-foreground">None — full coverage 🎉</span>
                  )}
                </div>
              </div>
            </div>
          </motion.div>
        ) : (
          <div className="text-center text-sm text-muted-foreground">
            <Target className="mx-auto size-6 text-accent" />
            <p className="mt-3">Paste a job description to see your match score.</p>
          </div>
        )}
      </div>
    </div>
  );
}
