import React, { useState } from 'react';
import {
  Plus, Trash2, MessageSquare, Sun, Moon,
  LogOut, BrainCircuit, User, Pencil
} from 'lucide-react';
import { useChatStore, useThemeStore, useAuthStore } from '../../store';
import { useChat } from '../../hooks/useChat';
import { useNavigate } from 'react-router-dom';
import './Sidebar.css';

export default function Sidebar() {
  const { chats, activeChatId } = useChatStore();
  const { theme, toggleTheme } = useThemeStore();
  const currentUser = useAuthStore((s) => s.user);
  const clearAuth = useAuthStore((s) => s.clearAuth);
  const { createChat, openChat, deleteChat, renameChat } = useChat();
  const navigate = useNavigate();

  // Which chat is showing the delete confirmation?
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [editingChatId, setEditingChatId] = useState(null);
  const [editingTitle, setEditingTitle] = useState('');

  const handleNew = async () => {
    await createChat();
  };

  const handleOpen = (chatId) => {
    if (editingChatId) return;
    if (chatId !== activeChatId) openChat(chatId);
  };

  const startRename = (e, chat) => {
    e.stopPropagation();
    setConfirmDelete(null);
    setEditingChatId(chat.id);
    setEditingTitle(chat.title || 'Untitled');
  };

  const saveRename = async () => {
    if (!editingChatId) return;
    const title = editingTitle.trim() || 'Untitled';
    await renameChat(editingChatId, title);
    setEditingChatId(null);
    setEditingTitle('');
  };

  const cancelRename = () => {
    setEditingChatId(null);
    setEditingTitle('');
  };

  const handleRenameKeyDown = async (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      await saveRename();
    }
    if (e.key === 'Escape') {
      e.preventDefault();
      cancelRename();
    }
  };

  const handleDelete = async (e, chatId) => {
    e.stopPropagation();
    if (confirmDelete === chatId) {
      await deleteChat(chatId);
      setConfirmDelete(null);
    } else {
      setConfirmDelete(chatId);
      // Auto-cancel confirm after 3 seconds
      setTimeout(() => setConfirmDelete(null), 3000);
    }
  };

  const handleLogout = () => {
    clearAuth();
    navigate('/login');
  };

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div className="sidebar-logo">
        <BrainCircuit size={22} className="logo-icon" />
        <span className="logo-text">GRACE</span>
      </div>

      <div className="sidebar-user">
        <div className="sidebar-user-avatar">
          <User size={14} />
        </div>
        <div className="sidebar-user-info">
          <span className="sidebar-user-name">
            {currentUser?.username || 'GRACE User'}
          </span>
          <span className="sidebar-user-email">
            {currentUser?.email || 'Signed in'}
          </span>
        </div>
      </div>

      {/* New Chat */}
      <button className="new-chat-btn btn btn-primary" onClick={handleNew}>
        <Plus size={16} />
        New Chat
      </button>

      {/* Chat History */}
      <div className="sidebar-section-label">History</div>

      <nav className="chat-list">
        {chats.length === 0 && (
          <div className="empty-chats">
            <MessageSquare size={24} />
            <p>No chats yet</p>
            <p>Start a conversation above</p>
          </div>
        )}

        {chats.map((chat) => (
          <div
            key={chat.id}
            className={`chat-item ${chat.id === activeChatId ? 'active' : ''}`}
            onClick={() => handleOpen(chat.id)}
          >
            <MessageSquare size={14} className="chat-item-icon" />

            {editingChatId === chat.id ? (
              <input
                className="chat-title-input"
                value={editingTitle}
                onChange={(e) => setEditingTitle(e.target.value)}
                onClick={(e) => e.stopPropagation()}
                onBlur={saveRename}
                onKeyDown={handleRenameKeyDown}
                autoFocus
              />
            ) : (
              <span
                className="chat-item-title"
                onDoubleClick={(e) => startRename(e, chat)}
                title="Double-click to rename"
              >
                {chat.title || 'Untitled'}
              </span>
            )}

            {editingChatId !== chat.id && (
              <button
                className="chat-edit-btn"
                onClick={(e) => startRename(e, chat)}
                title="Rename chat"
              >
                <Pencil size={12} />
              </button>
            )}

            {/* Delete button */}
            <button
              className={`chat-delete-btn ${confirmDelete === chat.id ? 'confirming' : ''}`}
              onClick={(e) => handleDelete(e, chat.id)}
              title={confirmDelete === chat.id ? 'Click again to confirm' : 'Delete chat'}
            >
              {confirmDelete === chat.id ? (
                <span className="delete-confirm-text">Delete?</span>
              ) : (
                <Trash2 size={13} />
              )}
            </button>
          </div>
        ))}
      </nav>

      {/* Bottom actions */}
      <div className="sidebar-footer">
        <button className="sidebar-action btn btn-ghost" onClick={toggleTheme}>
          {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
          {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
        </button>

        <button className="sidebar-action btn btn-ghost" onClick={handleLogout}>
          <LogOut size={15} />
          Logout
        </button>
      </div>
    </aside>
  );
}
