import { createSlice } from '@reduxjs/toolkit';

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [
      {
        role: 'assistant',
        variant: 'default',
        text: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Prodo-X efficacy, positive sentiment, shared brochure") or ask for help.',
      },
    ],
    status: 'idle', // idle | sending | error
    suggestions: [],
  },
  reducers: {
    userMessageSent(state, action) {
      state.messages.push({ role: 'user', text: action.payload });
      state.status = 'sending';
    },
    assistantMessageReceived(state, action) {
      const { text, variant, suggestions } = action.payload;
      state.messages.push({ role: 'assistant', variant: variant || 'default', text });
      state.suggestions = suggestions || [];
      state.status = 'idle';
    },
    chatErrored(state, action) {
      state.messages.push({ role: 'assistant', variant: 'warning', text: action.payload });
      state.status = 'error';
    },
  },
});

export const { userMessageSent, assistantMessageReceived, chatErrored } = chatSlice.actions;
export default chatSlice.reducer;
