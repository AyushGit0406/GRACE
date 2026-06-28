import React, { useState, useRef, useEffect } from 'react';
import { Send, Paperclip, BrainCircuit } from 'lucide-react';
import MessageBubble from '../MessageBubble/MessageBubble';
import ThinkingIndicator from '../ThinkingIndicator/ThinkingIndicator';
import ProcessingIndicator from '../ProcessingIndicator/ProcessingIndicator';
import DocUploadPanel from '../DocUploadPanel/DocUploadPanel';
import { useChatStore } from '../../store';
import { useChat } from '../../hooks/useChat';
import './ChatWindow.css';

export default function ChatWindow() {
  const { activeChatId, messages, isStreaming, isThinking } = useChatStore();
  const { sendMessage } = useChat();

  const [input, setInput] = useState('');
  const [showUpload, setShowUpload] = useState(false);

  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  // Auto-scroll to bottom when messages update
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  const handleSend = async () => {
    const q = input.trim();
    if (!q || isStreaming) return;
    setInput('');
    await sendMessage(q);
    inputRef.current?.focus();
  };

  const handleKeyDown = (e) => {
    // Send on Enter, newline on Shift+Enter
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Empty state — no chat selected
  if (!activeChatId) {
    return (
      <div className="chat-empty">
        <div className="empty-content">
          <div className="empty-logo">
            <BrainCircuit size={48} />
          </div>
          <h1 className="empty-title gradient-text">GRACE</h1>
          <p className="empty-sub">Grounded Reasoning And Conversation Engine</p>
          <p className="empty-hint">Select a chat or start a new one</p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-window">
      {/* Message list */}
      <div className="message-list">
        {messages.length === 0 && (
          <div className="chat-start-hint">
            <BrainCircuit size={20} />
            <span>Ask GRACE anything. Upload a document to ground the conversation.</span>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {/* Thinking animation */}
        {isThinking && <ThinkingIndicator />}

        {/* Scroll anchor */}
        <div ref={bottomRef} />
      </div>

      {/* Processing indicator (bottom-right corner) */}
      <ProcessingIndicator />

      {/* Input area */}
      <div className="input-area">
        <div className="input-bar">
          {/* Upload button */}
          <button
            className="input-action-btn"
            onClick={() => setShowUpload(true)}
            title="Upload document"
            disabled={isStreaming}
          >
            <Paperclip size={18} />
          </button>

          {/* Text input */}
          <textarea
            ref={inputRef}
            className="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask GRACE… (Enter to send, Shift+Enter for newline)"
            rows={1}
            disabled={isStreaming}
          />

          {/* Send button */}
          <button
            className={`send-btn ${isStreaming ? 'sending' : ''}`}
            onClick={handleSend}
            disabled={!input.trim() || isStreaming}
            title="Send"
          >
            <Send size={16} />
          </button>
        </div>

        <p className="input-hint">
          GRACE reasons over your documents using knowledge graphs + semantic search
        </p>
      </div>

      {/* Upload modal */}
      {showUpload && (
        <DocUploadPanel onClose={() => setShowUpload(false)} />
      )}
    </div>
  );
}
