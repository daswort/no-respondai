"use client";

import { useConversations } from "@/hooks/useConversations";
import { ConversationFilters } from "@/components/Conversations/ConversationFilters";
import { ConversationList } from "@/components/Conversations/ConversationList";
import { ChatView } from "@/components/Conversations/ChatView";

export default function ConversationsPage() {
  const {
    conversations,
    isLoading,
    error,
    filter,
    setFilter,
    refetch,
    messages,
    isLoadingMessages,
    messagesError,
    activeConversationId,
    fetchMessages,
    takeoverConversation,
    releaseConversation,
  } = useConversations();

  // Find the active conversation object
  const activeConversation =
    Array.isArray(conversations)
      ? conversations.find((c) => c.id === activeConversationId) ?? null
      : null;

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      {/* ── Page Header ────────────────────────────────── */}
      <div className="flex items-center justify-between mb-5">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">
            Conversaciones
          </h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            Monitorea y toma control de las conversaciones de tu agente.
          </p>
        </div>
        <ConversationFilters current={filter} onChange={setFilter} />
      </div>

      {/* ── Split Panel ────────────────────────────────── */}
      <div className="flex-1 flex rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 overflow-hidden">
        {/* Left: Conversation list */}
        <div className="w-96 shrink-0 border-r border-zinc-200 dark:border-zinc-800 overflow-y-auto">
          {isLoading ? (
            <div className="flex items-center justify-center py-16">
              <svg className="w-6 h-6 text-indigo-600 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            </div>
          ) : error ? (
            <div className="text-center py-16 px-4">
              <p className="text-sm text-red-600 dark:text-red-400 mb-3">
                {error}
              </p>
              <button
                onClick={() => refetch()}
                className="text-sm font-medium text-indigo-600 hover:text-indigo-700"
              >
                Reintentar
              </button>
            </div>
          ) : (
            <ConversationList
              conversations={conversations}
              activeId={activeConversationId}
              onSelect={fetchMessages}
            />
          )}
        </div>

        {/* Right: Chat view */}
        <div className="flex-1">
          <ChatView
            conversation={activeConversation}
            messages={messages}
            isLoading={isLoadingMessages}
            error={messagesError}
            onTakeover={takeoverConversation}
            onRelease={releaseConversation}
          />
        </div>
      </div>
    </div>
  );
}
