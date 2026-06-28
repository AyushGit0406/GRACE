import React from 'react';
import './ThinkingIndicator.css';

// GRACE's signature "thinking" state — a constellation of dots pulsing
// like neurons firing. This is the one memorable visual element.
export default function ThinkingIndicator() {
  return (
    <div className="thinking-wrap">
      <div className="thinking-avatar">G</div>
      <div className="thinking-bubble">
        <div className="constellation">
          {[0, 1, 2, 3, 4].map((i) => (
            <span key={i} className="dot" style={{ animationDelay: `${i * 0.15}s` }} />
          ))}
        </div>
        <span className="thinking-label">GRACE is reasoning…</span>
      </div>
    </div>
  );
}
