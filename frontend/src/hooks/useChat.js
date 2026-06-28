import { useCallback } from 'react';
import { chatsAPI, docsAPI, streamChat } from '../api';
import { useChatStore, useAuthStore } from '../store';

export function useChat() {
  const {
    activeChatId,
    setActiveChat,
    setMessages,
    addMessage,
    appendToken,
    setDocuments,
    addDocument,
    updateDocumentStatus,
    setStreaming,
    setThinking,
    addChat,
    removeChat,
    setChats,
    updateChatTitle,
  } = useChatStore();

  const token = useAuthStore((s) => s.token);

  // Load all chats for the sidebar
  const loadChats = useCallback(async () => {
    const res = await chatsAPI.list();
    setChats(res.data);
  }, [setChats]);

  // Open a chat — loads its messages and documents
  const openChat = useCallback(
    async (chatId) => {
      setActiveChat(chatId);
      const res = await chatsAPI.get(chatId);
      setMessages(res.data.messages || []);
      setDocuments(res.data.documents || []);
    },
    [setActiveChat, setMessages, setDocuments]
  );

  // Create a new chat and open it
  const createChat = useCallback(async () => {
    const res = await chatsAPI.create('New Chat');
    addChat(res.data);
    setActiveChat(res.data.id);
    setMessages([]);
    setDocuments([]);
    return res.data;
  }, [addChat, setActiveChat, setMessages, setDocuments]);

  // Delete a chat and clear state if it was active
  const deleteChat = useCallback(
    async (chatId) => {
      await chatsAPI.delete(chatId);
      removeChat(chatId);
    },
    [removeChat]
  );

  // Rename a chat
  const renameChat = useCallback(
    async (chatId, title) => {
      await chatsAPI.updateTitle(chatId, title);
      updateChatTitle(chatId, title);
    },
    [updateChatTitle]
  );

  // Send a message and stream the response
  const sendMessage = useCallback(
    async (question) => {
      if (!activeChatId || !question.trim()) return;

      // Optimistically add user message
      addMessage({ id: Date.now(), role: 'user', content: question });
      setStreaming(true);
      setThinking(false);

      await streamChat(activeChatId, question, token, {
        onThinking: () => setThinking(true),
        onToken: (tok) => {
          setThinking(false);
          appendToken(tok);
        },
        onDone: () => {
          setStreaming(false);
          setThinking(false);
        },
        onError: (err) => {
          setStreaming(false);
          setThinking(false);
          addMessage({
            id: Date.now(),
            role: 'assistant',
            content: `Error: ${err}`,
            isError: true,
          });
        },
      });
    },
    [activeChatId, token, addMessage, appendToken, setStreaming, setThinking]
  );

  // Upload a document and poll its status
  const uploadDocument = useCallback(
    async (file, onProgress) => {
      if (!activeChatId) return;
      const res = await docsAPI.upload(activeChatId, file, onProgress);
      addDocument(res.data);

      // Poll every 5 seconds until kg_ready or 5 minutes max
      const docId = res.data.id;
      let attempts = 0;
      const maxAttempts = 60;

      const poll = setInterval(async () => {
        attempts++;
        try {
          const statusRes = await docsAPI.status(activeChatId, docId);
          updateDocumentStatus(docId, statusRes.data.status);
          if (
            statusRes.data.status === 'kg_ready' ||
            attempts >= maxAttempts
          ) {
            clearInterval(poll);
          }
        } catch {
          clearInterval(poll);
        }
      }, 5000);

      return res.data;
    },
    [activeChatId, addDocument, updateDocumentStatus]
  );

  return {
    loadChats,
    openChat,
    createChat,
    deleteChat,
    renameChat,
    sendMessage,
    uploadDocument,
  };
}
