import type { PriorityLevel } from "@/types";

const config: Record<PriorityLevel, { label: string; classes: string; pulse?: boolean }> = {
  low: {
    label: "Low",
    classes: "bg-gray-100 text-gray-600 ring-gray-300",
  },
  medium: {
    label: "Medium",
    classes: "bg-blue-50 text-blue-600 ring-blue-300",
  },
  high: {
    label: "High",
    classes: "bg-orange-50 text-orange-600 ring-orange-300",
  },
  critical: {
    label: "Critical",
    classes: "bg-red-50 text-red-600 ring-red-300",
    pulse: true,
  },
};

interface PriorityBadgeProps {
  priority: PriorityLevel | null;
  className?: string;
}

export function PriorityBadge({ priority, className = "" }: PriorityBadgeProps) {
  if (!priority) return null;
  const cfg = config[priority] ?? config.low;
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${cfg.classes} ${cfg.pulse ? "animate-pulse" : ""} ${className}`}
    >
      {cfg.label}
    </span>
  );
}
