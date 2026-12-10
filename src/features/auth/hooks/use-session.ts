"use client";

import * as React from "react";
import { usePathname } from "next/navigation";
import { api } from "@/shared/lib/api-client";
import type { UserProfile } from "@/shared/types";

/** The signed-in user for client chrome such as the navbar; null when signed out. */
export function useSession() {
  const pathname = usePathname();
  const [user, setUser] = React.useState<UserProfile | null>(null);
  const [ready, setReady] = React.useState(false);

  React.useEffect(() => {
    let active = true;
    api.auth
      .me()
      .then((me) => active && setUser(me))
      .catch(() => active && setUser(null))
      .finally(() => active && setReady(true));
    return () => {
      active = false;
    };
  }, [pathname]);

  const signOut = React.useCallback(async () => {
    await api.auth.logout().catch(() => undefined);
    setUser(null);
    // A full reload drops the client router cache, so no signed-in page can be shown from memory.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign("/");
  }, []);

  return { user, ready, signOut };
}
