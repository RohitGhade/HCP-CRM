import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fieldChangedManually } from '../store/interactionSlice';

export default function FollowUpActions() {
  const dispatch = useDispatch();
  const draft = useSelector((state) => state.interaction.draft);
  const suggestions = useSelector((state) => state.chat.suggestions);

  const addFromSuggestion = (suggestion) => {
    dispatch(
      fieldChangedManually({
        field: 'followUpActions',
        value: [...draft.followUpActions, { description: suggestion.action, status: 'open' }],
      })
    );
  };

  return (
    <div className="field-group">
      <label className="field-label">Follow-up Actions</label>
      {draft.followUpActions.length === 0 ? (
        <p className="empty-state">No follow-up actions yet.</p>
      ) : (
        draft.followUpActions.map((a, i) => (
          <div key={i} style={{ padding: '4px 0', fontSize: 14 }}>
            • {a.description}
          </div>
        ))
      )}

      {suggestions.length > 0 && (
        <div style={{ marginTop: 10 }}>
          <p className="empty-state">AI suggestions:</p>
          {suggestions.map((s, i) => (
            <span key={i} className="suggestion-chip" onClick={() => addFromSuggestion(s)}>
              + {s.action}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
