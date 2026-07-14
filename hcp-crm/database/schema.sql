-- AI-First HCP CRM — schema (Postgres syntax; MySQL notes inline)
-- For MySQL: replace UUID type with CHAR(36), JSONB with JSON, and
-- use CURRENT_TIMESTAMP instead of now() where noted.

CREATE TABLE hcp (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- MySQL: CHAR(36) DEFAULT (UUID())
  name VARCHAR(255) NOT NULL,
  specialty VARCHAR(255),
  institution VARCHAR(255)
);

CREATE INDEX idx_hcp_name ON hcp (name);

CREATE TABLE interaction (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  hcp_id UUID REFERENCES hcp(id),
  rep_id UUID,
  interaction_type VARCHAR(50) DEFAULT 'Meeting',
  occurred_at TIMESTAMP,
  attendees JSONB DEFAULT '[]',            -- MySQL: JSON
  topics_discussed TEXT,
  materials_shared JSONB DEFAULT '[]',
  samples_distributed JSONB DEFAULT '[]',
  sentiment VARCHAR(20),                   -- Positive | Neutral | Negative
  outcomes TEXT,
  follow_up_actions JSONB DEFAULT '[]',
  status VARCHAR(20) DEFAULT 'draft',      -- draft | submitted | pending_review
  created_via VARCHAR(10) DEFAULT 'chat',  -- form | chat
  created_at TIMESTAMP DEFAULT now()       -- MySQL: CURRENT_TIMESTAMP
);

CREATE INDEX idx_interaction_hcp ON interaction (hcp_id);
CREATE INDEX idx_interaction_status ON interaction (status);

CREATE TABLE interaction_field_audit (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  interaction_id UUID REFERENCES interaction(id),
  field_name VARCHAR(100),
  old_value TEXT,
  new_value TEXT,
  source VARCHAR(10),      -- ai | manual
  confidence FLOAT,
  changed_at TIMESTAMP DEFAULT now()
);

CREATE INDEX idx_audit_interaction ON interaction_field_audit (interaction_id);

CREATE TABLE material (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(255) NOT NULL,
  mlr_approved BOOLEAN DEFAULT TRUE        -- MySQL: TINYINT(1) DEFAULT 1
);
