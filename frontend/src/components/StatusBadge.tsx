import type { ComplaintStatus } from "@/types";

const config: Record<ComplaintStatus, { label: string; classes: string }> = {
  submitted: {
    label: "Submitted",
    classes: "bg-gray-100 text-gray-700 ring-gray-300",
  },
  assigned: {
    label: "Assigned",
    classes: "bg-blue-50 text-blue-700 ring-blue-300",
  },
  under_review: {
    label: "Under Review",
    classes: "bg-yellow-50 text-yellow-700 ring-yellow-300",
  },
  in_progress: {
    label: "In Progress",
    classes: "bg-orange-50 text-orange-700 ring-orange-300",
  },
  resolved: {
    label: "Resolved",
    classes: "bg-emerald-50 text-emerald-700 ring-emerald-300",
  },
  rejected: {
    label: "Rejected",
    classes: "bg-red-50 text-red-700 ring-red-300",
  },
  reopened: {
    label: "Reopened",
    classes: "bg-purple-50 text-purple-700 ring-purple-300",
  },
};

interface StatusBadgeProps {
  status: ComplaintStatus;
  className?: string;
}

export function StatusBadge({ status, className = "" }: StatusBadgeProps) {
  const cfg = config[status] ?? config.submitted;
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${cfg.classes} ${className}`}
    >
      {cfg.label}
    </span>
  );
}
