"use client";

import * as React from "react";
import { Loader2, Sparkles } from "lucide-react";
import { Button, Input } from "@/shared/ui";
import { cn } from "@/shared/utils/cn";
import { api, ApiError } from "@/shared/lib/api-client";
import { track } from "@/shared/lib/analytics";

type Mode = "login" | "signup";

/** Only allow same-site relative paths as the post-login destination. */
export function safeNext(next: string | null | undefined): string {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";
}

export function AuthPanel({ next, expired }: { next?: string; expired?: boolean }) {
  const [mode, setMode] = React.useState<Mode>("login");
  const [name, setName] = React.useState("");
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [pending, setPending] = React.useState<"form" | "demo" | null>(null);
  const [error, setError] = React.useState<string | null>(
    expired ? "Your session ended. Please sign in again." : null,
  );

  async function run(kind: "form" | "demo", task: () => Promise<unknown>) {
    setPending(kind);
    setError(null);
    try {
      await task();
      if (kind === "demo") track("demo_started");
      else if (mode === "signup") track("signed_up");
      // A full load drops any client-cached "signed out" redirects.
      window.location.assign(safeNext(next));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
      setPending(null);
    }
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    void run("form", () =>
      mode === "login" ? api.auth.login(email, password) : api.auth.signup(name, email, password),
    );
  }

  return (
    <div className="w-full max-w-md border-2 border-foreground bg-card p-7 shadow-[6px_6px_0_0_hsl(var(--foreground))]">
      <Button
        type="button"
        variant="accent"
        className="w-full"
        disabled={pending !== null}
        onClick={() => void run("demo", api.auth.demo)}
      >
        {pending === "demo" ? <Loader2 className="animate-spin" /> : <Sparkles />}
        Try the demo, no sign-up
      </Button>
      <p className="label mt-2 text-center text-muted-foreground">
        A private sample account, deleted after 24 hours
      </p>

      <div className="my-6 flex items-center gap-3">
        <span className="h-0.5 flex-1 bg-foreground/20" />
        <span className="label text-muted-foreground">or</span>
        <span className="h-0.5 flex-1 bg-foreground/20" />
      </div>

      <div className="mb-5 flex" role="tablist">
        {(["login", "signup"] as const).map((item, i) => (
          <button
            key={item}
            type="button"
            role="tab"
            aria-selected={mode === item}
            onClick={() => setMode(item)}
            className={cn(
              "flex-1 border-2 border-foreground py-2 text-xs font-semibold uppercase tracking-wide",
              i > 0 && "border-l-0",
              mode === item ? "bg-foreground text-background" : "bg-card text-muted-foreground",
            )}
          >
            {item === "login" ? "Sign in" : "Create account"}
          </button>
        ))}
      </div>

      <form onSubmit={submit} className="space-y-4">
        {mode === "signup" && (
          <div>
            <label htmlFor="name" className="label mb-2 block text-muted-foreground">
              Name
            </label>
            <Input
              id="name"
              required
              autoComplete="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
        )}
        <div>
          <label htmlFor="email" className="label mb-2 block text-muted-foreground">
            Email
          </label>
          <Input
            id="email"
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div>
          <label htmlFor="password" className="label mb-2 block text-muted-foreground">
            Password
          </label>
          <Input
            id="password"
            type="password"
            required
            minLength={mode === "signup" ? 8 : 1}
            autoComplete={mode === "signup" ? "new-password" : "current-password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        {error && (
          <p role="alert" className="label text-accent">
            {error}
          </p>
        )}

        <Button type="submit" className="w-full" disabled={pending !== null}>
          {pending === "form" && <Loader2 className="animate-spin" />}
          {mode === "login" ? "Sign in" : "Create account"}
        </Button>
      </form>
    </div>
  );
}
