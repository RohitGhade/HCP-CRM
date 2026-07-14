import React, { useEffect, useRef } from 'react';
import { useSelector } from 'react-redux';

function variantClass(msg) {
  if (msg.role === 'user') return 'user';
  if (msg.variant === 'success') return 'success';
  if (msg.variant === 'warning') return 'warning';
  return 'assistant';
}

export default function ChatMessageList() {
  const messages = useSelector((state) => state.chat.messages);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length]);

  return (
    <div className="chat-messages">
      {messages.map((m, i) => (
        <div key={i} className={`chat-bubble ${variantClass(m)}`}>
          {m.text}
        </div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
