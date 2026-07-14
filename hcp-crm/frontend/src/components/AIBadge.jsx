import React from 'react';

export default function AIBadge({ active }) {
  if (!active) return null;
  return <span className="ai-badge">✨ AI-filled</span>;
}
