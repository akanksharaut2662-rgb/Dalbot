/**
 * Persists chat UI state to localStorage so conversations survive full page refresh.
 */

export const CHAT_STORAGE_KEY = "dalbot-chat-v1";

/**
 * @returns {{ v: number, conversations: unknown[], activeConversationId: string|null, pinnedMessages: unknown[], reactions: Record<string, string> } | null}
 */
export function loadChatState() {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(CHAT_STORAGE_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw);
    if (data?.v !== 1 || !Array.isArray(data.conversations) || data.conversations.length === 0) {
      return null;
    }
    const ok = data.conversations.every(
      (c) => c && typeof c.id === "string" && Array.isArray(c.messages)
    );
    if (!ok) return null;
    return data;
  } catch {
    return null;
  }
}

/**
 * @param {{
 *   conversations: unknown[],
 *   activeConversationId: string|null,
 *   pinnedMessages: unknown[],
 *   reactions: Record<string, string>,
 * }} state
 */
export function saveChatState(state) {
  if (typeof window === "undefined") return;
  try {
    const payload = {
      v: 1,
      conversations: state.conversations,
      activeConversationId: state.activeConversationId,
      pinnedMessages: state.pinnedMessages,
      reactions: state.reactions && typeof state.reactions === "object" ? state.reactions : {},
    };
    const str = JSON.stringify(payload);
    if (str.length > 4_500_000) return;
    localStorage.setItem(CHAT_STORAGE_KEY, str);
  } catch {
    // QuotaExceededError or private mode
  }
}

export function clearChatState() {
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(CHAT_STORAGE_KEY);
  } catch {
    // ignore
  }
}
