"use client";

import { AlertTriangle, Info } from "lucide-react";
import { useApplications } from "../hooks/use-applications";
import { StatCards } from "./stat-cards";
import { KanbanBoard } from "./kanban-board";

export function Tracker() {
  const { applications, loading, error, move } = useApplications();

  return (
    <div className="space-y-6">
      <StatCards applications={applications} />

      <div className="label flex items-center gap-2 border border-foreground bg-card px-4 py-2.5 text-muted-foreground">
        <Info className="size-4 shrink-0 text-accent" />
        Drag a card between columns, or use its menu, to update its stage.
      </div>

      {error && (
        <p role="alert" className="label flex items-center gap-2 border-2 border-accent bg-card px-4 py-2.5 text-accent">
          <AlertTriangle className="size-4 shrink-0" />
          {error}
        </p>
      )}

      <KanbanBoard applications={applications} loading={loading} onMove={move} />
    </div>
  );
}
