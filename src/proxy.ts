import { NextResponse, type NextRequest } from "next/server";

const SESSION_COOKIE = "jobflow_session";

/**
 * Optimistic check only: no session cookie means "not signed in", so send the
 * visitor to /login before rendering. The backend still verifies every request.
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has(SESSION_COOKIE)) return NextResponse.next();
  const login = new URL("/login", request.url);
  login.searchParams.set("next", request.nextUrl.pathname + request.nextUrl.search);
  return NextResponse.redirect(login);
}

export const config = {
  matcher: ["/dashboard/:path*", "/jobs/:path*", "/ai-tools/:path*"],
};
