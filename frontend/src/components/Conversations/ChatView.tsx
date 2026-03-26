import type { Conversation, Message } from "@/types/api";
import { cn } from "@/lib/utils";

// ── Props ──────────────────────────────────────────────────────

interface ChatViewProps {
  conversation: Conversation | null;
  messages: Message[];
  isLoading: boolean;
  error: string | null;
  onTakeover: (id: string) => void;
  onRelease: (id: string) => void;
}

// ── Component ──────────────────────────────────────────────────

export function ChatView({
  conversation,
  messages,
  isLoading,
  error,
  onTakeover,
  onRelease,
}: ChatViewProps) {
  // ── No conversation selected ───────────────────────────────

  if (!conversation) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center px-6">
        <div className="w-16 h-16 rounded-full bg-zinc-100 dark:bg-zinc-800 flex items-center justify-center mb-4">
          <svg className="w-8 h-8 text-zinc-400" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="M7.5 8.25h9m-9 3H12m-9.75 1.51c0 1.6 1.123 2.994 2.707 3.227 1.129.166 2.27.293 3.423.379.35.026.67.21.865.501L12 21l2.755-4.133a1.14 1.14 0 01.865-.501 48.172 48.172 0 003.423-.379c1.584-.233 2.707-1.626 2.707-3.228V6.741c0-1.602-1.123-2.995-2.707-3.228A48.394 48.394 0 0012 3c-2.392 0-4.744.175-7.043.513C3.373 3.746 2.25 5.14 2.25 6.741v6.018z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-zinc-900 dark:text-white">
          Selecciona una conversación
        </h3>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1 max-w-xs">
          Elige una conversación del panel izquierdo para ver los mensajes.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* ── Header ─────────────────────────────────────── */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-zinc-200 dark:bg-zinc-700 flex items-center justify-center">
            <span className="text-xs font-medium text-zinc-600 dark:text-zinc-300">
              {conversation.contact_name
                .split(" ")
                .map((w) => w[0])
                .slice(0, 2)
                .join("")
                .toUpperCase()}
            </span>
          </div>
          <div>
            <p className="text-sm font-medium text-zinc-900 dark:text-white">
              {conversation.contact_name}
            </p>
            <p className="text-xs text-zinc-400">
              {conversation.contact_phone}
            </p>
          </div>
        </div>

        {/* Takeover / Release button */}
        <div>
          {conversation.status === "takeover" ? (
            <button
              onClick={() => onRelease(conversation.id)}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-400 hover:bg-emerald-200 dark:hover:bg-emerald-900/50 transition-colors flex items-center gap-1.5"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 15L3 9m0 0l6-6M3 9h12a6 6 0 010 12h-3" />
              </svg>
              Devolver al agente
            </button>
          ) : conversation.status === "active" ? (
            <button
              onClick={() => onTakeover(conversation.id)}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400 hover:bg-amber-200 dark:hover:bg-amber-900/50 transition-colors flex items-center gap-1.5"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 5.25a3 3 0 013 3m3 0a6 6 0 01-7.029 5.912c-.563-.097-1.159.026-1.563.43L10.5 17.25H8.25v2.25H6v2.25H2.25v-2.818c0-.597.237-1.17.659-1.591l6.499-6.499c.404-.404.527-1 .43-1.563A6 6 0 1121.75 8.25z" />
              </svg>
              Tomar control
            </button>
          ) : null}
        </div>
      </div>

      {/* ── Messages area ──────────────────────────────── */}
      <div className="flex-1 overflow-y-auto px-5 py-4 space-y-3 bg-zinc-50 dark:bg-zinc-950">
        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <svg className="w-6 h-6 text-indigo-600 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          </div>
        ) : error ? (
          <div className="text-center py-12">
            <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
          </div>
        ) : messages.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-sm text-zinc-500">Sin mensajes aún.</p>
          </div>
        ) : (
          messages.map((msg) => (
            <MessageBubble key={msg.id} message={msg} />
          ))
        )}
      </div>

      {/* ── Footer info bar ────────────────────────────── */}
      {conversation.status === "takeover" && (
        <div className="px-5 py-2.5 bg-amber-50 dark:bg-amber-950/20 border-t border-amber-200 dark:border-amber-800 text-center">
          <p className="text-xs text-amber-700 dark:text-amber-400">
            ⚡ Estás en control manual — el agente no responderá automáticamente.
          </p>
        </div>
      )}
    </div>
  );
}

// ── Message Bubble ─────────────────────────────────────────────

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === "user";
  const isSystem = message.role === "system";

  if (isSystem) {
    return (
      <div className="flex justify-center">
        <span className="text-[11px] text-zinc-400 bg-zinc-200 dark:bg-zinc-800 px-3 py-1 rounded-full">
          {message.content}
        </span>
      </div>
    );
  }

  return (
    <div
      className={cn(
        "flex",
        isUser ? "justify-start" : "justify-end"
      )}
    >
      <div
        className={cn(
          "max-w-[75%] px-3.5 py-2.5 rounded-2xl text-sm leading-relaxed",
          isUser
            ? "bg-white dark:bg-zinc-800 text-zinc-900 dark:text-white border border-zinc-200 dark:border-zinc-700 rounded-bl-sm"
            : "bg-indigo-600 text-white rounded-br-sm"
        )}
      >
        <p>{message.content}</p>
        <p
          className={cn(
            "text-[10px] mt-1",
            isUser
              ? "text-zinc-400"
              : "text-indigo-200"
          )}
        >
          {new Date(message.timestamp).toLocaleTimeString("es-CL", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </p>
      </div>
    </div>
  );
}
