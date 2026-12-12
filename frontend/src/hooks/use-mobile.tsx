"use client";

import * as React from "react";

const MOBILE_BREAKPOINT = 768;
const MOBILE_QUERY = `(max-width: ${MOBILE_BREAKPOINT - 1}px)`;

let mediaQuery: MediaQueryList | undefined;

function getMediaQuery() {
  return (mediaQuery ??= window.matchMedia(MOBILE_QUERY));
}

function subscribe(callback: () => void) {
  const mql = getMediaQuery();
  mql.addEventListener("change", callback);
  return () => mql.removeEventListener("change", callback);
}

function getSnapshot() {
  return getMediaQuery().matches;
}

function getServerSnapshot() {
  return false;
}

export function useIsMobile() {
  return React.useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
