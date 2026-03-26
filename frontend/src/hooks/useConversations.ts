"use client";

import { useCallback, useEffect, useState } from "react";
import { api, ApiClientError } from "@/lib/api";
import type { Conversation, ConversationStatus, Message } from "@/types/api";

// ── State shapes ───────────────────────────────────────────────

interface ConversationsListState {
  conversations: Conversation[];
  isLoading: boolean;
  error: string | null;
  filter: ConversationStatus | "all";
}

interface ChatState {
  messages: Message[];
  isLoadingMessages: boolean;
  messagesError: string | null;
  activeConversationId: string | null;
}

// ── Hook ───────────────────────────────────────────────────────

export function useConversations() {
  const [list, setList] = useState<ConversationsListState>({
    conversations: [],
    isLoading: true,
    error: null,
    filter: "all",
  });

  const [chat, setChat] = useState<ChatState>({
    messages: [],
    isLoadingMessages: false,
    messagesError: null,
    activeConversationId: null,
  });

  // ── Fetch conversations (with optional filter) ─────────────

  const fetchConversations = useCallback(
    async (filter: ConversationStatus | "all" = list.filter) => {
      setList((prev) => ({ ...prev, isLoading: true, error: null, filter }));
      try {
        const query = filter !== "all" ? `?status=${filter}` : "";
        const data = await api.get<Conversation[]>(
          `/api/conversations${query}`
        );
        setList((prev) => ({
          ...prev,
          conversations: Array.isArray(data) ? data : [],
          isLoading: false,
        }));
      } catch (err) {
        const message =
          err instanceof ApiClientError
            ? err.message
            : "Error al cargar las conversaciones";
        setList((prev) => ({ ...prev, isLoading: false, error: message }));
      }
    },
    [list.filter]
  );

  // ── Fetch messages for a conversation ──────────────────────

  const fetchMessages = useCallback(async (conversationId: string) => {
    setChat({
      messages: [],
      isLoadingMessages: true,
      messagesError: null,
      activeConversationId: conversationId,
    });
    try {
      const data = await api.get<Message[]>(
        `/api/conversations/${conversationId}/messages`
      );
      setChat((prev) => ({
        ...prev,
        messages: data,
        isLoadingMessages: false,
      }));
    } catch (err) {
      const message =
        err instanceof ApiClientError
          ? err.message
          : "Error al cargar los mensajes";
      setChat((prev) => ({
        ...prev,
        isLoadingMessages: false,
        messagesError: message,
      }));
    }
  }, []);

  // ── Takeover / Release ─────────────────────────────────────

  const takeoverConversation = useCallback(
    async (conversationId: string) => {
      try {
        await api.post(`/api/conversations/${conversationId}/takeover`);
        await fetchConversations();
      } catch (err) {
        const message =
          err instanceof ApiClientError
            ? err.message
            : "Error al tomar control de la conversación";
        setList((prev) => ({ ...prev, error: message }));
      }
    },
    [fetchConversations]
  );

  const releaseConversation = useCallback(
    async (conversationId: string) => {
      try {
        await api.post(`/api/conversations/${conversationId}/release`);
        await fetchConversations();
      } catch (err) {
        const message =
          err instanceof ApiClientError
            ? err.message
            : "Error al devolver la conversación al agente";
        setList((prev) => ({ ...prev, error: message }));
      }
    },
    [fetchConversations]
  );

  // ── Change filter ──────────────────────────────────────────

  const setFilter = useCallback(
    (filter: ConversationStatus | "all") => {
      fetchConversations(filter);
    },
    [fetchConversations]
  );

  // ── Initial fetch ──────────────────────────────────────────

  useEffect(() => {
    fetchConversations();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return {
    // List
    conversations: list.conversations,
    isLoading: list.isLoading,
    error: list.error,
    filter: list.filter,
    setFilter,
    refetch: fetchConversations,

    // Chat
    messages: chat.messages,
    isLoadingMessages: chat.isLoadingMessages,
    messagesError: chat.messagesError,
    activeConversationId: chat.activeConversationId,
    fetchMessages,

    // Actions
    takeoverConversation,
    releaseConversation,
  };
}
