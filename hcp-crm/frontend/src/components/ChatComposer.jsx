import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { userMessageSent, assistantMessageReceived, chatErrored } from '../store/chatSlice';
import { patchApplied } from '../store/interactionSlice';
import { sendChatMessage } from '../api/client';

export default function ChatComposer() {
  const [text, setText] = useState('');
  const dispatch = useDispatch();
  const draft = useSelector((state) => state.interaction.draft);
  const status = useSelector((state) => state.chat.status);

  const handleSend = async () => {
    if (!text.trim() || status === 'sending') return;
    const message = text.trim();
    setText('');
    dispatch(userMessageSent(message));

    try {
      const result = await sendChatMessage(message, draft);
      dispatch(patchApplied({ ...result.patch, field_sources: result.patch.field_sources }));
      dispatch(
        assistantMessageReceived({
          text: result.assistant_message,
          variant: result.compliance_flag ? 'warning' : 'success',
          suggestions: result.suggestions,
        })
      );
    } catch (err) {
      dispatch(chatErrored('Something went wrong reaching the AI assistant. Please try again.'));
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSend();
  };

  return (
    <div className="chat-composer">
      <input
        placeholder="Describe Interaction..."
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
      />
      <button className="send-button" onClick={handleSend} disabled={status === 'sending'}>
        {status === 'sending' ? '...' : 'A Log'}
      </button>
    </div>
  );
}
