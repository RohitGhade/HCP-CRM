import React from 'react';
import { useSelector } from 'react-redux';
import AIBadge from './AIBadge';

export default function SamplesPicker() {
  const draft = useSelector((state) => state.interaction.draft);

  return (
    <div className="field-group">
      <label className="field-label">
        Samples Distributed
        <AIBadge active={draft.fieldSources.samplesDistributed === 'ai'} />
      </label>
      <div className="samples-box">
        {draft.samplesDistributed.length === 0 ? (
          <p className="empty-state">No samples added.</p>
        ) : (
          draft.samplesDistributed.map((s, i) => (
            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}>
              <span>{s.name}</span>
              <span>{s.quantity}</span>
            </div>
          ))
        )}
        <div style={{ textAlign: 'right', marginTop: 8 }}>
          <button type="button" className="send-button" style={{ padding: '6px 12px', fontSize: 12 }}>
            + Add Sample
          </button>
        </div>
      </div>
    </div>
  );
}
