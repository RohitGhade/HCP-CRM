import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

function toSnakeDraft(draft) {
  return {
    id: draft.id,
    hcp_id: draft.hcpId,
    hcp_name: draft.hcpName,
    interaction_type: draft.interactionType,
    occurred_at: `${draft.date}T${draft.time}:00`,
    attendees: draft.attendees,
    topics_discussed: draft.topicsDiscussed,
    materials_shared: draft.materialsShared,
    samples_distributed: draft.samplesDistributed,
    sentiment: draft.sentiment,
    outcomes: draft.outcomes,
    follow_up_actions: draft.followUpActions,
    status: draft.status,
    field_sources: draft.fieldSources,
  };
}

export async function sendChatMessage(message, draft, consentVoiceNote = false) {
  const { data } = await api.post('/agent/chat', {
    message,
    draft: toSnakeDraft(draft),
    consent_voice_note: consentVoiceNote,
  });
  return data;
}

export async function searchHcp(query) {
  const { data } = await api.get('/hcp/search', { params: { q: query } });
  return data;
}

export async function submitInteraction(draft) {
  const { data } = await api.post('/hcp/interactions', {
    draft: toSnakeDraft(draft),
    created_via: 'form',
  });
  return data;
}

export async function fetchMaterials() {
  const { data } = await api.get('/materials');
  return data;
}
