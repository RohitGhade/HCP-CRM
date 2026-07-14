import React from 'react';
import InteractionForm from './InteractionForm';
import AIAssistantPanel from './AIAssistantPanel';

export default function LogInteractionScreen() {
  return (
    <div className="app-shell">
      <div className="form-pane">
        <h1 className="screen-title">Log HCP Interaction</h1>
        <InteractionForm />
      </div>
      <div className="chat-pane">
        <AIAssistantPanel />
      </div>
    </div>
  );
}
