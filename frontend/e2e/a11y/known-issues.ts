/**
 * Accessibility failures that are known, recorded and owned, so the suite
 * still fails on any new violation. Every entry needs a location and a reason;
 * remove the entry as soon as the fix lands (the report flags entries that are
 * no longer found). Document 06 allows no open level A or AA failure on core
 * journeys at go-live, so this list must be empty by G3.
 */
export type KnownIssue = {
  journey: string; // name passed to expectNoViolations
  rule: string; // axe rule id
  location: string; // file to fix
  reason: string;
};

export const KNOWN_ISSUES: KnownIssue[] = [];
