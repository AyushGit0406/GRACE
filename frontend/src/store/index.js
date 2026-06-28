import { create } from 'zustand';
import { persist } from 'zustand/middleware';

// ── Auth Store ── persisted to localStorage so login survives page refresh
export const useAuthStore = create(
  persist(
    (set) => ({
      token: null,
      user: null,

      setAuth: (token, user) => set({ token, user }),
      clearAuth: () => set({ token: null, user: null }),
    }),
    { name: 'grace-auth' }
  )
);

// ── Theme Store ── persisted
export const useThemeStore = create(
  persist(
    (set) => ({
      theme: 'dark',  // 'dark' | 'light'

      toggleTheme: () =>
        set((state) => ({ theme: state.theme === 'dark' ? 'light' : 'dark' })),

      setTheme: (theme) => set({ theme }),
    }),
    { name: 'grace-theme' }
  )
);

// ── Chat Store ── in-memory, loaded fresh from API each session
export const useChatStore = create((set, get) => ({
  // List of all chats for sidebar
  chats: [],
  // Currently open chat ID
  activeChatId: null,
  // Messages for the currently open chat
  messages: [],
  // Documents for the currently open chat
  documents: [],
  // Is the model currently streaming a response?
  isStreaming: false,
  // Is the model in "thinking" state (before first token)?
  isThinking: false,

  setChats: (chats) => set({ chats }),

  addChat: (chat) =>
    set((state) => ({ chats: [chat, ...state.chats] })),

  removeChat: (chatId) =>
    set((state) => ({
      chats: state.chats.filter((c) => c.id !== chatId),
      activeChatId: state.activeChatId === chatId ? null : state.activeChatId,
      messages: state.activeChatId === chatId ? [] : state.messages,
    })),

  updateChatTitle: (chatId, title) =>
    set((state) => ({
      chats: state.chats.map((c) => (c.id === chatId ? { ...c, title } : c)),
    })),

  setActiveChat: (chatId) => set({ activeChatId: chatId }),

  setMessages: (messages) => set({ messages }),

  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),

  // Append a token to the last assistant message (used during streaming)
  appendToken: (token) =>
    set((state) => {
      const messages = [...state.messages];
      const last = messages[messages.length - 1];
      if (last && last.role === 'assistant') {
        messages[messages.length - 1] = {
          ...last,
          content: last.content + token,
        };
      } else {
        // First token — create the assistant message bubble
        messages.push({ id: Date.now(), role: 'assistant', content: token });
      }
      return { messages };
    }),

  setDocuments: (documents) => set({ documents }),

  addDocument: (doc) =>
    set((state) => ({ documents: [doc, ...state.documents] })),

  updateDocumentStatus: (docId, status) =>
    set((state) => ({
      documents: state.documents.map((d) =>
        d.id === docId ? { ...d, status } : d
      ),
    })),

  setStreaming: (isStreaming) => set({ isStreaming }),
  setThinking: (isThinking) => set({ isThinking }),
}));
