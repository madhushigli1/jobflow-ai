"use client";

import * as React from "react";
import { RefreshCw } from "lucide-react";
import { Container, Button } from "@/shared/ui";

export default function ErrorPage({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  React.useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <Container className="grid min-h-[60vh] place-items-center py-20 text-center">
      <div>
        <h1 className="font-serif text-4xl font-light">Something went wrong</h1>
        <p className="mx-auto mt-2 max-w-sm text-muted-foreground">
          We could not load this page. The service may be waking up; try again in a moment.
        </p>
        <Button onClick={reset} variant="accent" className="mt-6">
          <RefreshCw /> Try again
        </Button>
      </div>
    </Container>
  );
}
