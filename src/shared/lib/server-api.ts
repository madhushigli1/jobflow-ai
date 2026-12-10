import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { createApi } from "./api-client";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

/**
 * The API client for server components: calls the backend directly and
 * forwards the visitor's cookies so requests run as the signed-in user.
 * An expired session sends the visitor back to /login.
 */
export async function getServerApi() {
  const cookieHeader = (await cookies()).toString();
  return createApi(async (path, init) => {
    const response = await fetch(`${BACKEND_URL}${path}`, {
      ...init,
      cache: "no-store",
      headers: { ...init.headers, cookie: cookieHeader },
    });
    if (response.status === 401) redirect("/login?expired=1");
    return response;
  });
}
