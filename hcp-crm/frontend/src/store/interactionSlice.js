import { createSlice } from '@reduxjs/toolkit';

const initialDraft = {
  id: null,
  hcpId: null,
  hcpName: '',
  interactionType: 'Meeting',
  date: new Date().toISOString().slice(0, 10),
  time: new Date().toTimeString().slice(0, 5),
  attendees: [],
  topicsDiscussed: '',
  materialsShared: [],
  samplesDistributed: [],
  sentiment: null,
  outcomes: '',
  followUpActions: [],
  status: 'draft',
  fieldSources: {}, // fieldName -> 'ai' | 'manual'
};

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    draft: initialDraft,
  },
  reducers: {
    fieldChangedManually(state, action) {
      const { field, value } = action.payload;
      state.draft[field] = value;
      state.draft.fieldSources[field] = 'manual';
    },
    // Applied when the agent returns a patch — same reducer path as
    // manual edits so form + chat always stay in sync.
    patchApplied(state, action) {
      const patch = action.payload;
      Object.entries(patch).forEach(([key, value]) => {
        if (key === 'field_sources') return;
        const camelKey = key.replace(/_([a-z])/g, (_, c) => c.toUpperCase());
        state.draft[camelKey] = value;
      });
      if (patch.field_sources) {
        Object.entries(patch.field_sources).forEach(([field, source]) => {
          const camelField = field.replace(/_([a-z])/g, (_, c) => c.toUpperCase());
          state.draft.fieldSources[camelField] = source;
        });
      }
    },
    draftReset(state) {
      state.draft = { ...initialDraft, fieldSources: {} };
    },
  },
});

export const { fieldChangedManually, patchApplied, draftReset } = interactionSlice.actions;
export default interactionSlice.reducer;
