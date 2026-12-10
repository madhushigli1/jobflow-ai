import posthog from "posthog-js";

type EventName =
  | "demo_started"
  | "signed_up"
  | "application_created"
  | "application_moved"
  | "ai_tool_used";

/** Product analytics; a no-op until NEXT_PUBLIC_POSTHOG_KEY is set. */
export function track(event: EventName, properties?: Record<string, string | number | boolean>) {
  if (process.env.NEXT_PUBLIC_POSTHOG_KEY) posthog.capture(event, properties);
}
