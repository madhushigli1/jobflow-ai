import type { NextConfig } from "next";
import { withSentryConfig } from "@sentry/nextjs/config";

const backendUrl = process.env.BACKEND_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  // Hide the floating Next.js dev indicator — it clashes with the editorial UI.
  devIndicators: false,
  // Browser calls go to same-origin /api/*, so the session cookie stays first-party.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }];
  },
};

export default withSentryConfig(nextConfig, {
  org: process.env.SENTRY_ORG,
  project: process.env.SENTRY_PROJECT,
  authToken: process.env.SENTRY_AUTH_TOKEN,
  silent: !process.env.CI,
  telemetry: false,
});
