import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Login, Register } from './components/AuthPages/AuthPages';
import Sidebar from './components/Sidebar/Sidebar';
import ChatWindow from './components/ChatWindow/ChatWindow';
import { useAuthStore, useThemeStore, useChatStore } from './store';
import { useChat } from './hooks/useChat';
import { authAPI } from './api';
import './styles/globals.css';

// ── Protected main layout ──
function AppLayout() {
  const { loadChats } = useChat();
  const token = useAuthStore((s) => s.token);
  const user = useAuthStore((s) => s.user);
  const setAuth = useAuthStore((s) => s.setAuth);

  // Load sidebar chats on mount
  useEffect(() => {
    loadChats();
  }, [loadChats]);

  useEffect(() => {
    if (!token || user) return;
    authAPI.me()
      .then((res) => setAuth(token, res.data))
      .catch(() => {});
  }, [token, user, setAuth]);

  return (
    <div style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      <Sidebar />
      <ChatWindow />
    </div>
  );
}

// ── Auth guard — redirect to /login if not authenticated ──
function ProtectedRoute({ children }) {
  const token = useAuthStore((s) => s.token);
  return token ? children : <Navigate to="/login" replace />;
}

// ── Theme applier — syncs [data-theme] attribute on <html> ──
function ThemeProvider({ children }) {
  const theme = useThemeStore((s) => s.theme);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  return children;
}

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login"    element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
