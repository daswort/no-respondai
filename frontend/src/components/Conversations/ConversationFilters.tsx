import type { ConversationStatus } from "@/types/api";
import { cn } from "@/lib/utils";

// ── Types ──────────────────────────────────────────────────────

type FilterValue = ConversationStatus | "all";

interface ConversationFiltersProps {
  current: FilterValue;
  onChange: (filter: FilterValue) => void;
  counts?: Record<FilterValue, number>;
}

// ── Filter config ──────────────────────────────────────────────

const FILTERS: { value: FilterValue; label: string }[] = [
  { value: "all", label: "Todas" },
  { value: "active", label: "Activas" },
  { value: "takeover", label: "Tomadas" },
  { value: "closed", label: "Cerradas" },
];

// ── Component ──────────────────────────────────────────────────

export function ConversationFilters({
  current,
  onChange,
  counts,
}: ConversationFiltersProps) {
  return (
    <div className="flex items-center gap-1 p-1 bg-zinc-100 dark:bg-zinc-800 rounded-lg">
      {FILTERS.map(({ value, label }) => (
        <button
          key={value}
          onClick={() => onChange(value)}
          className={cn(
            "px-3 py-1.5 text-xs font-medium rounded-md transition-all",
            current === value
              ? "bg-white dark:bg-zinc-700 text-zinc-900 dark:text-white shadow-sm"
              : "text-zinc-500 dark:text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-300"
          )}
        >
          {label}
          {counts && counts[value] !== undefined && (
            <span className="ml-1.5 text-[10px] font-normal text-zinc-400">
              {counts[value]}
            </span>
          )}
        </button>
      ))}
    </div>
  );
}
