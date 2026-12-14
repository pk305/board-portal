import type { IconName } from "@/components/icons/Icon";


/**
 * The sidebar: titled groups of links, where a link may open into sub-items
 * (a filtered view `?…` or a section of the page `#…`). `roles` limits who
 * sees an entry; a sub-item inherits its parent's unless it sets its own.
 */
export type NavLink = { title: string; url: string; roles?: string[] };
export type NavItem = { title: string; icon: IconName; roles?: string[] } & ({ url: string; items?: never } | { items: NavLink[]; url?: never });
export type NavGroup = { title: string; items: NavItem[] };

const OVERSIGHT = ["SUPER_ADMIN", "COMPANY_SECRETARY", "CHAIR", "DIRECTOR", "EXECUTIVE", "AUDITOR"];
const SECRETARIAT = ["SUPER_ADMIN", "COMPANY_SECRETARY"];

export const NAV_GROUPS: NavGroup[] = [
  {
    title: "Overview",
    items: [
      { title: "Home", url: "/dashboard", icon: "dashboard" },
      // Maker-checker inbox (W8): anyone may be a maker or a checker (designations, board chairs).
      { title: "Approvals", url: "/approvals", icon: "approval" },
    ],
  },
  {
    title: "Board work",
    items: [
      {
        title: "Meetings",
        icon: "calendar_month",
        items: [
          { title: "Upcoming", url: "/meetings" },
          { title: "Past meetings", url: "/meetings?view=past" },
        ],
      },
      { title: "Resolutions & votes", url: "/resolutions", icon: "how_to_vote" },
      { title: "Action items", url: "/actions", icon: "checklist" },
      {
        title: "Library",
        icon: "description",
        items: [
          { title: "All documents", url: "/documents" },
          { title: "Board packs", url: "/documents?type=BOARD_PACK" },
          { title: "Minutes", url: "/documents?type=MINUTES" },
          { title: "Policies", url: "/documents?type=POLICY" },
          { title: "Charters", url: "/documents?type=CHARTER" },
          { title: "Financial statements", url: "/documents?type=FINANCIAL_STATEMENT" },
          // M10 / MC6: records past retention, submitted to Group Legal for disposal approval.
          { title: "Due for disposal", url: "/documents#disposal", roles: SECRETARIAT },
        ],
      },
    ],
  },
  {
    title: "Oversight",
    items: [
      {
        title: "Risk & capital",
        icon: "speed",
        roles: OVERSIGHT,
        items: [
          { title: "Capital position", url: "/risk#capital" },
          { title: "Risk register", url: "/risk#register" },
          { title: "Reinsurance placements", url: "/risk#reinsurance" },
        ],
      },
      {
        title: "Compliance",
        icon: "assignment_turned_in",
        items: [
          { title: "Regulatory obligations", url: "/compliance#obligations" },
          { title: "Policy attestations", url: "/compliance#policies" },
          { title: "Conflicts of interest", url: "/compliance#conflicts" },
          { title: "Training & CPD", url: "/compliance#training" },
          { title: "Fit and proper", url: "/compliance#fit-and-proper" },
          { title: "Gifts & hospitality", url: "/compliance#gifts" },
        ],
      },
      { title: "Evaluations", url: "/evaluations", icon: "star", roles: ["SUPER_ADMIN", "COMPANY_SECRETARY", "CHAIR", "DIRECTOR"] },
    ],
  },
  {
    title: "Administration",
    items: [
      { title: "Users", url: "/admin/users", icon: "group", roles: SECRETARIAT },
      // M02: entities, boards and seats (MC3). Auditors read every board.
      { title: "Boards & committees", url: "/admin/boards", icon: "verified_user", roles: [...SECRETARIAT, "AUDITOR"] },
      { title: "Audit trail", url: "/audit", icon: "receipt_long", roles: ["SUPER_ADMIN", "COMPANY_SECRETARY", "AUDITOR"] },
      { title: "System settings", url: "/admin/settings", icon: "settings", roles: SECRETARIAT },
    ],
  },
];

/** The groups and items `role` may see; empty groups and parents drop out. */
export function navFor(role: string | undefined): NavGroup[] {
  const allowed = (roles?: string[]) => !roles || (!!role && roles.includes(role));
  return NAV_GROUPS.map((group) => ({
    ...group,
    items: group.items.flatMap((item): NavItem[] => {
      if (!allowed(item.roles)) return [];
      if (!item.items) return [item];
      const items = item.items.filter((child) => allowed(child.roles));
      return items.length ? [{ ...item, items }] : [];
    }),
  })).filter((group) => group.items.length > 0);
}
