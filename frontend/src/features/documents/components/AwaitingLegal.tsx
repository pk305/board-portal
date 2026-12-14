import Link from "next/link";

import { StatusBadge } from "@/components/common";
import { Icon } from "@/components/icons/Icon";
import { fmtDateTime } from "@/lib/format";

/** MC6 / MC7: a request awaiting Group Legal, linking to the approval request (MC-R2 "Awaiting approval"). */
export function AwaitingLegal({ approval }: { approval: { id: string; makerName: string; submittedAt: string } }) {
  return (
    <Link href={`/approvals/${approval.id}`} className="inline-flex items-center gap-1 text-xs hover:underline"
      title={`Submitted by ${approval.makerName}, ${fmtDateTime(approval.submittedAt)}`}>
      <Icon name="pending_actions" className="h-4 w-4 text-muted-foreground" />
      <StatusBadge value="PENDING" label="Awaiting Group Legal approval" />
    </Link>
  );
}
