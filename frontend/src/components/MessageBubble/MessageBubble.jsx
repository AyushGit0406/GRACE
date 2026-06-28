import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import './MessageBubble.css';

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user';

  return (
    <div className={`message-wrap ${isUser ? 'user' : 'grace'}`}>
      {/* Avatar */}
      {!isUser && (
        <div className="message-avatar grace-avatar">G</div>
      )}

      {/* Bubble */}
      <div className={`message-bubble ${isUser ? 'bubble-user' : 'bubble-grace'} ${message.isError ? 'bubble-error' : ''}`}>
        {isUser ? (
          <p>{message.content}</p>
        ) : (
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              // Syntax highlighted code blocks
              code({ inline, className, children }) {
                const lang = /language-(\w+)/.exec(className || '')?.[1];
                return !inline && lang ? (
                  <SyntaxHighlighter
                    style={oneDark}
                    language={lang}
                    PreTag="div"
                    customStyle={{
                      borderRadius: '8px',
                      fontSize: '13px',
                      margin: '8px 0',
                    }}
                  >
                    {String(children).replace(/\n$/, '')}
                  </SyntaxHighlighter>
                ) : (
                  <code className="inline-code">{children}</code>
                );
              },
              // Styled table
              table: ({ children }) => (
                <div className="table-wrap"><table>{children}</table></div>
              ),
            }}
          >
            {message.content}
          </ReactMarkdown>
        )}
      </div>

      {isUser && (
        <div className="message-avatar user-avatar">U</div>
      )}
    </div>
  );
}
