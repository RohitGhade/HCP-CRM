import React from 'react';
import ChatMessageList from './ChatMessageList';
import ChatComposer from './ChatComposer';

export default function AIAssistantPanel() {
  return (
    <>
      <div className="chat-header">
        <h2>🤖 AI Assistant</h2>
        <p>Log Interaction details here via chat</p>
      </div>
      <ChatMessageList />
      <ChatComposer />
    </>
  );
}
