import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fieldChangedManually } from '../store/interactionSlice';
import AIBadge from './AIBadge';

export default function MaterialsPicker() {
  const dispatch = useDispatch();
  const draft = useSelector((state) => state.interaction.draft);

  const removeMaterial = (name) => {
    dispatch(
      fieldChangedManually({
        field: 'materialsShared',
        value: draft.materialsShared.filter((m) => m !== name),
      })
    );
  };

  return (
    <div className="field-group">
      <label className="field-label">
        Materials Shared / Samples Distributed
        <AIBadge active={draft.fieldSources.materialsShared === 'ai'} />
      </label>
      <div className="materials-box">
        {draft.materialsShared.length === 0 ? (
          <p className="empty-state">No materials added.</p>
        ) : (
          draft.materialsShared.map((m) => (
            <div key={m} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
              <span>{m}</span>
              <a className="link-action" onClick={() => removeMaterial(m)}>
                Remove
              </a>
            </div>
          ))
        )}
        <div style={{ textAlign: 'right', marginTop: 8 }}>
          <button type="button" className="send-button" style={{ padding: '6px 12px', fontSize: 12 }}>
            🔍 Search/Add
          </button>
        </div>
      </div>
    </div>
  );
}
