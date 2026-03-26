import type { Conversation } from "@/types/api";
import { formatRelativeTime, cn } from "@/lib/utils";

// ── Props ──────────────────────────────────────────────────────

interface ConversationListProps {
  conversations: Conversation[];
  activeId: string | null;
  onSelect: (id: string) => void;
}

// ── Status indicator colors ────────────────────────────────────

const STATUS_COLORS: Record<Conversation["status"], string> = {
  active: "bg-emerald-500",
  takeover: "bg-amber-500",
  closed: "bg-zinc-400",
};

// ── Component ──────────────────────────────────────────────────

export function ConversationList({
  conversations,
  activeId,
  onSelect,
}: ConversationListProps) {
  if (conversations.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 px-4 text-center">
        <div className="w-14 h-14 rounded-full bg-zinc-100 dark:bg-zinc-800 flex items-center justify-center mb-4">
          <svg className="w-7 h-7 text-zinc-400" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="M20.25 8.511c.884.284 1.5 1.128 1.5 2.097v4.286c0 1.136-.847 2.1-1.98 2.193-.34.027-.68.052-1.02.072v3.091l-3-3c-1.354 0-2.694-.055-4.02-.163a2.115 2.115 0 01-.825-.242m9.345-8.334a2.126 2.126 0 00-.476-.095 48.64 48.64 0 00-8.048 0c-1.131.094-1.976 1.057-1.976 2.192v4.286c0 .837.46 1.58 1.155 1.951m9.345-8.334V6.637c0-1.621-1.152-3.026-2.76-3.235A48.455 48.455 0 0011.25 3c-2.115 0-4.198.137-6.24.402-1.608.209-2.76 1.614-2.76 3.235v6.226c0 1.621 1.152 3.026 2.76 3.235.577.075 1.157.14 1.74.194V21l4.155-4.155" />
          </svg>
        </div>
        <p className="text-sm font-medium text-zinc-900 dark:text-white">
          Sin conversaciones
        </p>
        <p className="text-xs text-zinc-500 mt-1">
          Las conversaciones de WhatsApp aparecerán aquí.
        </p>
      </div>
    );
  }

  return (
    <div className="divide-y divide-zinc-100 dark:divide-zinc-800">
      {conversations.map((conv) => (
        <button
          key={conv.id}
          onClick={() => onSelect(conv.id)}
          className={cn(
            "w-full text-left px-4 py-3 hover:bg-zinc-50 dark:hover:bg-zinc-800/60 transition-colors",
            activeId === conv.id &&
              "bg-indigo-50 dark:bg-indigo-950/30 border-l-2 border-indigo-600"
          )}
        >
          <div className="flex items-start gap-3">
            {/* Avatar */}
            <div className="w-10 h-10 rounded-full bg-zinc-200 dark:bg-zinc-700 flex items-center justify-center shrink-0">
              <span className="text-sm font-medium text-zinc-600 dark:text-zinc-300">
                {conv.contact_name
                  .split(" ")
                  .map((w) => w[0])
                  .slice(0, 2)
                  .join("")
                  .toUpperCase()}
              </span>
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between mb-0.5">
                <span className="text-sm font-medium text-zinc-900 dark:text-white truncate">
                  {conv.contact_name}
                </span>
                <span className="text-[11px] text-zinc-400 shrink-0 ml-2">
                  {formatRelativeTime(conv.last_message_at)}
                </span>
              </div>
              <p className="text-xs text-zinc-500 dark:text-zinc-400 truncate">
                {conv.last_message}
              </p>
              <div className="flex items-center gap-2 mt-1.5">
                <span
                  className={cn(
                    "w-1.5 h-1.5 rounded-full",
                    STATUS_COLORS[conv.status]
                  )}
                />
                <span className="text-[10px] text-zinc-400 capitalize">
                  {conv.status === "takeover" ? "Control manual" : conv.status === "active" ? "Activa" : "Cerrada"}
                </span>
                <span className="text-[10px] text-zinc-400">
                  · {conv.message_count} msgs
                </span>
              </div>
            </div>
          </div>
        </button>
      ))}
    </div>
  );
}
