"use client";

import { useEffect } from "react";

/**
 * Scroll to the `#section` in the URL once `ready` (the page's data has
 * loaded and the section exists). Sidebar sub-items link to such sections,
 * and on arrival from another page they are not rendered yet.
 */
export function useHashScroll(ready: boolean) {
  useEffect(() => {
    if (!ready || !window.location.hash) return;
    document.getElementById(decodeURIComponent(window.location.hash.slice(1)))?.scrollIntoView({ block: "start" });
  }, [ready]);
}
