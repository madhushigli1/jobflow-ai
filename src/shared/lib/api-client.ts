/**
 * Typed client for the JobFlow API. UI components and feature hooks call
 * `api.*`; server components use `getServerApi()` from `server-api.ts`,
 * which builds the same client with the visitor's session cookie.
 *
 * In the browser every call goes to same-origin `/api/*`, which Next.js
 * rewrites to the FastAPI backend, so the session cookie stays first-party.
 */
import type {
  Application,
  ApplicationStage,
  Company,
  Job,
  JobDetail,
  UserProfile,
} from "@/shared/types";
import { readSse } from "./sse";

export interface ApiResponse<T> {
  data: T;
  meta: { total: number; page: number; pageSize: number };
}

export interface JobQuery {
  search?: string;
  workMode?: string[];
  type?: string[];
  level?: string[];
  minSalary?: number;
  sort?: "match" | "recent" | "salary";
  page?: number;
  pageSize?: number;
}

export interface AnalyticsSummary {
  totals: { applications: number; interviews: number; offers: number; rejected: number };
  responseRate: number;
  interviewRate: number;
  offerRate: number;
  weekly: { week: string; applications: number; interviews: number }[];
  funnel: { stage: string; value: number }[];
  byWorkMode: { label: string; value: number }[];
  topMatches: { id: string; title: string; company: Company; matchScore: number }[];
}

export interface ResumeAnalysis {
  score: number;
  categories: { label: string; score: number }[];
  suggestions: { severity: "high" | "medium" | "low"; text: string }[];
  keywords: { matched: string[]; missing: string[] };
}

export interface MatchResult {
  score: number;
  matched: string[];
  missing: string[];
  summary: string;
}

export type AiSource = "claude" | "fallback";
export type Tone = "Professional" | "Friendly" | "Bold";

export interface AiResult<T> {
  result: T;
  source: AiSource;
}

export interface ApplicationPatch {
  version: number;
  stage?: ApplicationStage;
  notes?: string;
  nextStep?: string;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly body: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export class ConflictError extends ApiError {
  constructor(readonly current: Application) {
    super(409, "This application changed since you loaded it", { current });
    this.name = "ConflictError";
  }
}

export type Transport = (path: string, init: RequestInit) => Promise<Response>;

export function toQueryString(params: JobQuery): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === "" || value === 0) continue;
    if (Array.isArray(value)) value.forEach((v) => search.append(key, String(v)));
    else search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

function errorMessage(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  }
  return `Request failed (${status})`;
}

export function createApi(transport: Transport) {
  async function send(path: string, init: RequestInit = {}): Promise<Response> {
    const response = await transport(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init.headers },
    });
    if (response.ok) return response;
    const body = await response.json().catch(() => null);
    if (response.status === 409 && body && typeof body === "object" && "current" in body) {
      throw new ConflictError((body as { current: Application }).current);
    }
    throw new ApiError(response.status, errorMessage(body, response.status), body);
  }

  async function json<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await send(path, init);
    return (response.status === 204 ? undefined : await response.json()) as T;
  }

  const post = <T>(path: string, body?: unknown, init?: RequestInit) =>
    json<T>(path, {
      ...init,
      method: "POST",
      body: body === undefined ? undefined : JSON.stringify(body),
    });

  return {
    auth: {
      me: () => json<UserProfile>("/api/auth/me"),
      login: (email: string, password: string) =>
        post<UserProfile>("/api/auth/login", { email, password }),
      signup: (name: string, email: string, password: string) =>
        post<UserProfile>("/api/auth/signup", { name, email, password }),
      demo: () => post<UserProfile>("/api/auth/demo"),
      logout: () => post<void>("/api/auth/logout"),
    },
    jobs: {
      list: (params: JobQuery = {}, init?: RequestInit) =>
        json<ApiResponse<Job[]>>(`/api/jobs${toQueryString(params)}`, init),
      get: async (id: string): Promise<JobDetail | null> => {
        try {
          return await json<JobDetail>(`/api/jobs/${encodeURIComponent(id)}`);
        } catch (error) {
          if (error instanceof ApiError && error.status === 404) return null;
          throw error;
        }
      },
      related: (id: string) => json<Job[]>(`/api/jobs/${encodeURIComponent(id)}/related`),
    },
    applications: {
      list: () => json<ApiResponse<Application[]>>("/api/applications"),
      create: (jobId: string, stage: Extract<ApplicationStage, "saved" | "applied">) =>
        post<Application>("/api/applications", { jobId, stage }),
      update: (id: string, patch: ApplicationPatch) =>
        json<Application>(`/api/applications/${id}`, {
          method: "PATCH",
          body: JSON.stringify(patch),
        }),
      remove: (id: string) => json<void>(`/api/applications/${id}`, { method: "DELETE" }),
    },
    user: {
      get: () => json<UserProfile>("/api/users/me"),
    },
    analytics: {
      summary: () => json<AnalyticsSummary>("/api/analytics/summary"),
    },
    ai: {
      analyzeResume: (text: string, signal?: AbortSignal) =>
        post<AiResult<ResumeAnalysis>>("/api/ai/resume-analysis", { text }, { signal }),
      scoreMatch: (jobDescription: string, signal?: AbortSignal) =>
        post<AiResult<MatchResult>>("/api/ai/match", { jobDescription }, { signal }),
      async coverLetter(
        input: { jobId: string; tone: Tone; highlight: string },
        onText: (text: string) => void,
        signal?: AbortSignal,
      ): Promise<AiSource> {
        const response = await send("/api/ai/cover-letter", {
          method: "POST",
          body: JSON.stringify(input),
          signal,
        });
        let source: AiSource | null = null;
        for await (const frame of readSse(response)) {
          if (frame.type === "delta") onText(frame.text);
          else if (frame.type === "done") source = frame.source;
          else if (frame.type === "error") throw new ApiError(502, frame.message, frame);
        }
        if (!source) throw new ApiError(502, "The stream ended early. Please try again.", null);
        return source;
      },
    },
  };
}

export type Api = ReturnType<typeof createApi>;

export const api = createApi((path, init) => fetch(path, { ...init, credentials: "same-origin" }));
