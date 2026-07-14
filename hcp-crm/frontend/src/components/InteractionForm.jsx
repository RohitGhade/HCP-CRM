import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { fieldChangedManually } from '../store/interactionSlice';
import AIBadge from './AIBadge';
import MaterialsPicker from './MaterialsPicker';
import SamplesPicker from './SamplesPicker';
import FollowUpActions from './FollowUpActions';

const SENTIMENTS = [
  { value: 'Positive', emoji: '🙂' },
  { value: 'Neutral', emoji: '😐' },
  { value: 'Negative', emoji: '🙁' },
];

export default function InteractionForm() {
  const dispatch = useDispatch();
  const draft = useSelector((state) => state.interaction.draft);

  const setField = (field, value) => dispatch(fieldChangedManually({ field, value }));

  return (
    <form onSubmit={(e) => e.preventDefault()}>
      <h3>Interaction Details</h3>

      <div className="field-row">
        <div className="field-group">
          <label className="field-label">
            HCP Name
            <AIBadge active={draft.fieldSources.hcpName === 'ai'} />
          </label>
          <input
            placeholder="Search or select HCP..."
            value={draft.hcpName}
            onChange={(e) => setField('hcpName', e.target.value)}
          />
        </div>
        <div className="field-group">
          <label className="field-label">Interaction Type</label>
          <select
            value={draft.interactionType}
            onChange={(e) => setField('interactionType', e.target.value)}
          >
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field-group">
          <label className="field-label">Date</label>
          <input type="date" value={draft.date} onChange={(e) => setField('date', e.target.value)} />
        </div>
        <div className="field-group">
          <label className="field-label">Time</label>
          <input type="time" value={draft.time} onChange={(e) => setField('time', e.target.value)} />
        </div>
      </div>

      <div className="field-group">
        <label className="field-label">
          Attendees
          <AIBadge active={draft.fieldSources.attendees === 'ai'} />
        </label>
        <input
          placeholder="Enter names or search..."
          value={draft.attendees.join(', ')}
          onChange={(e) => setField('attendees', e.target.value.split(',').map((s) => s.trim()).filter(Boolean))}
        />
      </div>

      <div className="field-group">
        <label className="field-label">
          Topics Discussed
          <AIBadge active={draft.fieldSources.topicsDiscussed === 'ai'} />
        </label>
        <textarea
          placeholder="Enter key discussion points..."
          value={draft.topicsDiscussed}
          onChange={(e) => setField('topicsDiscussed', e.target.value)}
        />
        <a className="link-action">🎙 Summarize from Voice Note (Requires Consent)</a>
      </div>

      <MaterialsPicker />
      <SamplesPicker />

      <div className="field-group">
        <label className="field-label">
          Observed/Inferred HCP Sentiment
          <AIBadge active={draft.fieldSources.sentiment === 'ai'} />
        </label>
        <div className="sentiment-group">
          {SENTIMENTS.map((s) => (
            <label className="sentiment-option" key={s.value}>
              <input
                type="radio"
                name="sentiment"
                checked={draft.sentiment === s.value}
                onChange={() => setField('sentiment', s.value)}
              />
              {s.emoji} {s.value}
            </label>
          ))}
        </div>
      </div>

      <div className="field-group">
        <label className="field-label">
          Outcomes
          <AIBadge active={draft.fieldSources.outcomes === 'ai'} />
        </label>
        <textarea
          placeholder="Key outcomes or agreements..."
          value={draft.outcomes}
          onChange={(e) => setField('outcomes', e.target.value)}
        />
      </div>

      <FollowUpActions />
    </form>
  );
}
