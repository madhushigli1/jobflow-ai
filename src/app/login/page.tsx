import type { Metadata } from "next";
import { Container, Eyebrow } from "@/shared/ui";
import { AuthPanel } from "@/features/auth";

export const metadata: Metadata = {
  title: "Sign in",
  description: "Sign in to JobFlow AI, or try the demo with a private sample account.",
};

type SearchParams = { searchParams: Promise<{ next?: string; expired?: string }> };

export default async function LoginPage({ searchParams }: SearchParams) {
  const { next, expired } = await searchParams;
  return (
    <Container className="grid gap-12 py-16 lg:grid-cols-2 lg:items-center">
      <div className="max-w-lg">
        <Eyebrow>Welcome</Eyebrow>
        <h1 className="mt-5 font-serif text-5xl font-light tracking-tight sm:text-6xl">
          Your job search, <span className="italic text-accent">organised</span>
        </h1>
        <p className="mt-4 text-muted-foreground">
          Track every application, see what is working, and let AI tailor your resume and cover
          letters. Try the demo to explore a ready-made account in one click.
        </p>
      </div>
      <AuthPanel next={next} expired={expired === "1"} />
    </Container>
  );
}
