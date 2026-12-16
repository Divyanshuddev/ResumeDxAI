/** Separated Zustand store for AI Chatbot conversation history, streaming buffer, and errors. */

import { create } from "zustand";
import { ApiError, billingApi, chatApi, resumesApi } from "@/services/api";
import { useResumeStore } from "@/stores/useResumeStore";
import type { ChatMessageOut, PendingConfirmation } from "@/types/resume";

interface ChatStoreState {
  messages: ChatMessageOut[];
  isLoading: boolean;
  isStreaming: boolean;
  streamingText: string;
  error: string | null;
  errorCode: string | null;
  lastFailedPrompt: string | null;
  pendingConfirmations: PendingConfirmation[];
  lastPromptForConfirmation: string | null;

  loadHistory: (resumeId: string) => Promise<void>;
  sendMessage: (resumeId: string, text: string, confirmDestructive?: boolean) => Promise<void>;
  activateTrialAndRetry: (resumeId: string) => Promise<void>;
  revertOperation: (resumeId: string, operationId: string) => Promise<void>;
  clearPendingConfirmations: () => void;
  reset: () => void;
}

let streamAbortController: AbortController | null = null;

export const useChatStore = create<ChatStoreState>((set, get) => ({
  messages: [],
  isLoading: false,
  isStreaming: false,
  streamingText: "",
  error: null,
  errorCode: null,
  lastFailedPrompt: null,
  pendingConfirmations: [],
  lastPromptForConfirmation: null,

  loadHistory: async (resumeId) => {
    set({ isLoading: true, error: null, errorCode: null });
    try {
      const history = await chatApi.history(resumeId);
      set({ messages: history, isLoading: false });
    } catch (err) {
      set({
        isLoading: false,
        error: err instanceof Error ? err.message : "Failed to load chat history",
      });
    }
  },

  sendMessage: async (resumeId, text, confirmDestructive = false) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    if (streamAbortController) streamAbortController.abort();
    streamAbortController = new AbortController();

    const selectedSection = useResumeStore.getState().selectedSection;
    const optimisticUserMsg: ChatMessageOut = {
      id: `temp-${Date.now()}`,
      conversation_id: resumeId,
      role: "user",
      content: trimmed,
      metadata: {},
      created_at: new Date().toISOString(),
    };

    set((state) => ({
      messages: [...state.messages, optimisticUserMsg],
      isStreaming: true,
      streamingText: "",
      error: null,
      errorCode: null,
    }));

    try {
      const result = await chatApi.stream(
        resumeId,
        {
          message: trimmed,
          selected_section: selectedSection,
          confirm_destructive: confirmDestructive,
        },
        (token) => {
          set((state) => ({ streamingText: state.streamingText + token }));
        },
        streamAbortController.signal
      );

      useResumeStore.getState().setResume(result.updated_resume);

      set((state) => ({
        messages: [
          ...state.messages.filter((m) => m.id !== optimisticUserMsg.id),
          result.user_message,
          result.assistant_message,
        ],
        isStreaming: false,
        streamingText: "",
        pendingConfirmations: result.pending_confirmations,
        lastPromptForConfirmation: result.pending_confirmations.length ? trimmed : null,
      }));
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        set({ isStreaming: false, streamingText: "" });
        return;
      }
      const apiErr = err instanceof ApiError ? err : null;
      set((state) => ({
        messages: state.messages.filter((m) => m.id !== optimisticUserMsg.id),
        isStreaming: false,
        streamingText: "",
        error: err instanceof Error ? err.message : "AI request failed",
        errorCode: apiErr?.code ?? null,
        lastFailedPrompt: trimmed,
      }));
    }
  },

  activateTrialAndRetry: async (resumeId) => {
    const prompt = get().lastFailedPrompt;
    set({ error: null, errorCode: null });
    try {
      await billingApi.activateTrial({
        consent_to_terms_and_renewal: true,
        preferred_payment_method: "manual_after_trial",
      });
      if (prompt) {
        set({ lastFailedPrompt: null });
        await get().sendMessage(resumeId, prompt);
      }
    } catch (err) {
      set({
        error: err instanceof Error ? err.message : "Failed to activate free trial",
      });
    }
  },

  revertOperation: async (resumeId, operationId) => {
    set({ error: null });
    try {
      const updated = await resumesApi.revertOperation(resumeId, operationId);
      useResumeStore.getState().setResume(updated);
    } catch (err) {
      set({ error: err instanceof Error ? err.message : "Failed to revert AI operation" });
    }
  },

  clearPendingConfirmations: () =>
    set({ pendingConfirmations: [], lastPromptForConfirmation: null }),

  reset: () =>
    set({
      messages: [],
      isLoading: false,
      isStreaming: false,
      streamingText: "",
      error: null,
      errorCode: null,
      lastFailedPrompt: null,
      pendingConfirmations: [],
      lastPromptForConfirmation: null,
    }),
}));
