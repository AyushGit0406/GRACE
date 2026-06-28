import axios from 'axios';
import { useAuthStore } from '../store';

const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({ baseURL: BASE_URL });

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().clearAuth();
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: (username, email, password) =>
    api.post('/auth/register', { username, email, password }),

  login: (email, password) =>
    api.post('/auth/login', { email, password }),

  me: () => api.get('/auth/me'),
};

export const chatsAPI = {
  list: () => api.get('/chats'),

  create: (title = 'New Chat') => api.post('/chats', { title }),

  get: (chatId) => api.get(`/chats/${chatId}`),

  updateTitle: (chatId, title) =>
    api.patch(`/chats/${chatId}/title`, { title }),

  delete: (chatId) => api.delete(`/chats/${chatId}`),
};

export const docsAPI = {
  upload: (chatId, file, onProgress) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/chats/${chatId}/documents`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (onProgress) onProgress(Math.round((e.loaded * 100) / e.total));
      },
    });
  },

  list: (chatId) => api.get(`/chats/${chatId}/documents`),

  status: (chatId, docId) =>
    api.get(`/chats/${chatId}/documents/${docId}/status`),
};

export const streamChat = async (chatId, question, token, callbacks) => {
  const { onThinking, onToken, onDone, onError } = callbacks;

  try {
    const response = await fetch(`${BASE_URL}/chats/${chatId}/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ question }),
    });

    if (!response.ok) {
      onError?.('Failed to connect to GRACE');
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const text = decoder.decode(value);
      const lines = text.split('\n').filter((l) => l.startsWith('data: '));

      for (const line of lines) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.type === 'thinking') onThinking?.();
          else if (data.type === 'token') onToken?.(data.content);
          else if (data.type === 'done') onDone?.();
          else if (data.type === 'error') onError?.(data.content);
        } catch {
          // Malformed SSE line; skip it.
        }
      }
    }
  } catch {
    onError?.('Network error while contacting GRACE. Please check that the backend is running.');
  }
};

export default api;
