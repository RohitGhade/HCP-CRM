# AI-First CRM — HCP Module: Log Interaction Screen
### Technical Design Document

---

## 1. Objective & Design Philosophy

The "Log Interaction Screen" is the core workflow a pharmaceutical field representative touches after nearly every HCP (Healthcare Professional) visit or call. The current generation of CRMs (Veeva, Salesforce Health Cloud) treat this as a rigid data-entry form. The AI-first redesign treats it as a **dual-mode interface**: a structured form and a conversational agent that write to the *same underlying state*, so a rep can dictate a visit in plain language ("Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochures") and watch the form populate itself — or edit the form directly and have the chat acknowledge the change. This mirrors the two screenshots: a left-hand structured form (HCP Name, Interaction Type, Date/Time, Attendees, Topics Discussed, Materials Shared, Samples, Sentiment, Outcomes, Follow-up Actions) and a right-hand "AI Assistant" chat panel that logs, confirms, and offers next-best-action suggestions.

Design principles for a life-sciences field tool:
- **Compliance first**: every AI-populated field must remain human-reviewable/editable before submission (21 CFR Part 11 / GxP-style audit trail expectations), and no PHI/PII of patients is ever captured — only HCP-level and product-discussion data.
- **Low friction in the field**: reps are often typing one-handed in a parking lot after a visit; conversational entry should dominate, structured form is the fallback/verification layer.
- **Traceability**: every field the agent fills must be tagged with `source: "ai" | "manual"` and a confidence score, so compliance reviewers can spot AI-generated entries.

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          React Frontend (Redux)                      │
│  ┌───────────────────┐        ┌───────────────────────────────────┐ │
│  │ Structured Form    │◄──────►│ AI Assistant Chat Panel           │ │
│  │ (controlled inputs)│  Redux │ (message list + composer)         │ │
│  └───────────────────┘  store  └───────────────────────────────────┘ │
└──────────────────────────────┬────────────────────────────────────┘
                                │ REST / WebSocket (FastAPI)
┌──────────────────────────────▼────────────────────────────────────┐
│                        FastAPI Backend                              │
│  /api/hcp/interactions   /api/agent/chat   /api/hcp/search  ...     │
│                                │                                     │
│                     ┌──────────▼───────────┐                        │
│                     │   LangGraph Agent      │                       │
│                     │  (StateGraph runtime)  │                       │
│                     └──────────┬───────────┘                        │
│        ┌───────────┬───────────┼───────────┬────────────┐          │
│        ▼           ▼           ▼           ▼            ▼          │
│   LogInteraction EditInteraction NBA/Suggest ComplianceCheck HCP360  │
│      Tool           Tool         Tool         Tool          Tool    │
└──────────────────────────────┬────────────────────────────────────┘
                                │
                     ┌──────────▼───────────┐
                     │  Groq LPU Inference    │
                     │  gemma2-9b-it (fast,   │
                     │  extraction/summary)   │
                     │  llama-3.3-70b-versatile│
                     │  (reasoning/NBA)        │
                     └────────────────────────┘
                                │
                     ┌──────────▼───────────┐
                     │  Postgres/MySQL DB     │
                     │  (interactions, HCPs,  │
                     │  materials, audit log) │
                     └────────────────────────┘
```

---

## 3. Frontend — React + Redux

### 3.1 Component tree
- `LogInteractionScreen` — layout shell, split pane
  - `InteractionForm` — controlled form, one Redux slice field per input
    - `HCPSearchSelect`, `InteractionTypeDropdown`, `DateTimePicker`, `AttendeesInput`, `TopicsTextArea`, `MaterialsPicker`, `SamplesPicker`, `SentimentRadioGroup`, `OutcomesTextArea`, `FollowUpActionsList`
  - `AIAssistantPanel`
    - `ChatMessageList` (renders user/assistant/system bubbles, including the green "confirmation" card shown in screenshot 2)
    - `ChatComposer` (text input + mic icon for voice note, "Log" send button)

### 3.2 Redux state shape

```ts
interface InteractionState {
  draft: {
    id: string | null;
    hcpId: string | null;
    hcpName: string;
    interactionType: 'Meeting' | 'Call' | 'Email' | 'Conference';
    date: string;
    time: string;
    attendees: string[];
    topicsDiscussed: string;
    materialsShared: string[];
    samplesDistributed: SampleEntry[];
    sentiment: 'Positive' | 'Neutral' | 'Negative' | null;
    outcomes: string;
    followUpActions: FollowUpAction[];
    fieldSources: Record<string, 'ai' | 'manual'>; // audit trail
  };
  chat: {
    messages: ChatMessage[];
    status: 'idle' | 'sending' | 'streaming' | 'error';
  };
  suggestions: NextBestAction[];
}
```

Key behavior: a `agent/interactionPatched` action is dispatched whenever the backend agent returns structured field updates, and the same reducer path is used whether the update came from a manual `<input onChange>` or the agent — so the two modes are always in sync, and `fieldSources` lets the UI badge AI-filled fields (e.g., a small sparkle icon) for the rep to review before submit.

### 3.3 API interaction pattern
- Chat composer POSTs to `/api/agent/chat` (or a WebSocket for streaming) with `{ message, draftState }`.
- Response contains: `{ assistantMessage, patch: Partial<InteractionDraft>, suggestions?: NextBestAction[] }`.
- Frontend applies `patch` via Redux, appends `assistantMessage` to the chat log, and renders `suggestions` as actionable chips (e.g., "Schedule follow-up meeting").

---

## 4. Backend — FastAPI

### 4.1 Key endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/agent/chat` | POST | Main conversational entry point; invokes the LangGraph agent |
| `/api/hcp/interactions` | POST | Direct structured-form submission (bypasses chat) |
| `/api/hcp/interactions/{id}` | PATCH | Edit an existing logged interaction |
| `/api/hcp/search` | GET | Autocomplete HCP directory lookup |
| `/api/hcp/{id}/history` | GET | HCP 360 view — past interactions, sentiment trend |
| `/api/materials` | GET | Approved (MLR-cleared) brochures/samples catalog |
| `/api/agent/voice-note` | POST | Accepts audio, requires explicit consent flag, transcribes then routes to chat pipeline |

FastAPI handles auth (JWT/OAuth against the CRM's identity provider), request validation via Pydantic models mirroring the Redux draft shape, and streams agent responses back over Server-Sent Events/WebSocket for the "typing" experience in the chat panel.

---

## 5. LangGraph AI Agent

### 5.1 Role of the agent
The LangGraph agent is the **orchestration brain** sitting between the free-text rep input (typed or transcribed voice) and the structured CRM data model. Its responsibilities:

1. **Intent routing** — classify whether the incoming message is a new interaction log, an edit to the current draft, a question ("what did I discuss with Dr. Smith last time?"), or a request for a suggestion.
2. **Entity extraction & field mapping** — pull HCP name, product, sentiment, materials, and outcomes out of unstructured text and map them onto the exact CRM schema fields, resolving fuzzy references (e.g., "Dr. Smith" → matching HCP record via the `HCPSearch` tool, disambiguating if multiple matches).
3. **Tool orchestration** — decide which tool(s) to call, in what order, and reconcile tool outputs into a single patch object returned to the frontend.
4. **Compliance gate** — before persisting, route the draft through a compliance/MLR-check tool so off-label or non-approved claims are flagged, never silently written to the database.
5. **Conversational memory** — maintain short-term state of the current draft across turns (LangGraph's persisted `StateGraph` checkpointing) so a rep can say "actually make that neutral, not positive" and only that field updates.
6. **Proactive assistance** — after a successful log, propose next-best-actions (as seen in the screenshot's green confirmation card offering to "suggest a specific follow-up action").

### 5.2 Graph structure (conceptual)

```
START → IntentClassifier(gemma2-9b-it)
   ├── "log_new"      → EntityExtractor → LogInteractionTool → ComplianceCheckTool → END
   ├── "edit_existing" → EntityExtractor → EditInteractionTool → ComplianceCheckTool → END
   ├── "query_history" → HCP360Tool → ResponseComposer → END
   └── "request_nba"   → NextBestActionTool(llama-3.3-70b) → ResponseComposer → END
```

LangGraph's conditional edges implement the routing; each tool node is a plain Python function/async call wrapped as a LangGraph `ToolNode`, with the state object (`InteractionDraftState`) threaded through the whole graph so every node reads/writes the same typed dict.

### 5.3 Tools (five required, defined below)

#### Tool 1 — `log_interaction`
**Purpose**: Convert free-text (or the current form draft) into a persisted `Interaction` row.
**How it works**:
- Input: raw rep message + any existing partial draft state.
- Uses **gemma2-9b-it** (fast, cheap, good at structured extraction) via Groq with a JSON-mode/function-calling prompt to extract: `hcp_name, interaction_type, topics, materials_shared, sentiment, outcomes, date/time (default = now)`.
- Resolves `hcp_name` against the HCP directory (calls a lightweight internal search function); if ambiguous, returns a clarifying question instead of guessing.
- Normalizes sentiment into the fixed enum (Positive/Neutral/Negative) — if the text doesn't state it explicitly, the LLM infers it from tone, and the field is tagged `source: "ai"` with a confidence score so the UI can visually flag it (matches the screenshot where "Positive" gets auto-selected).
- Writes a draft row (`status = "draft"`) to Postgres/MySQL and returns the patch + a natural-language confirmation ("Interaction logged successfully! ...") to the chat.

#### Tool 2 — `edit_interaction`
**Purpose**: Apply a targeted correction to an already-logged or in-progress interaction without re-extracting the whole message.
**How it works**:
- Input: interaction ID (or "current draft"), plus the rep's correction phrase ("actually the sentiment was neutral", "add Dr. Patel as an attendee").
- Uses gemma2-9b-it with a diff-style prompt: "given the current JSON draft and this instruction, output only the fields that change."
- Validates the patch against the Pydantic schema (type/enum checks) before merging.
- Appends an audit-log entry (`who/when/what changed/ai-or-manual`) — critical for pharma compliance review.

#### Tool 3 — `next_best_action` (Suggest Follow-up)
**Purpose**: Recommend a follow-up action after logging (matches the chat's offer to "suggest a specific follow-up action, such as scheduling a meeting").
**How it works**:
- Uses **llama-3.3-70b-versatile** (stronger reasoning) since this requires synthesizing HCP interaction history + product priorities, not just extraction.
- Pulls the HCP's last N interactions via `hcp_360_lookup`, the rep's current call plan/targets, and the outcome/sentiment of the current visit.
- Produces ranked suggestions (e.g., schedule follow-up meeting in 2 weeks, send updated clinical data, loop in MSL) each with a rationale string, rendered as clickable chips in the UI.

#### Tool 4 — `compliance_check`
**Purpose**: Guardrail tool — scans the draft's `topics_discussed`/`outcomes` text for off-label claims, unapproved comparative statements, or PHI leakage before allowing submission.
**How it works**:
- Rule-based keyword/regex pass first (fast, deterministic) against a maintained "prohibited claims" list.
- Escalates ambiguous cases to gemma2-9b-it with a classification prompt ("does this text contain an off-label or unapproved claim? yes/no + excerpt").
- If flagged, the interaction is saved with `status = "pending_review"` instead of `"submitted"`, and the chat tells the rep why, rather than silently blocking them.

#### Tool 5 — `hcp_360_lookup`
**Purpose**: Retrieve an HCP's interaction history, sentiment trend, and prescribing-relevant context so the agent (and rep) has grounding before logging or suggesting next steps.
**How it works**:
- Direct parameterized SQL query (no LLM needed) against `interactions` and `hcp` tables: last 5 interactions, sentiment trend line, materials previously shared (to avoid duplicate sample drops), open follow-up actions.
- Powers both the "query_history" chat intent ("what did I last discuss with Dr. Smith?") and gives context to Tool 3.

*(Optional 6th tool worth noting: `voice_note_transcriber`, invoked by the "Summarize from Voice Note (Requires Consent)" link in the form — gates on a `consent=true` flag, transcribes via a speech model, then re-enters the graph at the IntentClassifier node as if it were typed text.)*

---

## 6. LLM Usage Strategy (Groq)

| Model | Used for | Why |
|---|---|---|
| `gemma2-9b-it` | Entity extraction, field-level diffs, compliance keyword escalation, intent classification | Groq's LPU inference makes this near-instant, which matters for a chat UX where the rep expects sub-second turnaround after each message; 9B is sufficient for structured extraction against a constrained schema |
| `llama-3.3-70b-versatile` | Next-best-action reasoning, multi-turn context synthesis, ambiguous clarifying questions | Needs stronger reasoning over historical context and business priorities; used more sparingly (lower call volume) so latency/cost trade-off is acceptable |

Both are called through Groq's OpenAI-compatible `/chat/completions` endpoint with `response_format: json_object` (or tool/function-calling schema) enforced so LangGraph tool nodes get parseable output every time, with a Pydantic-validation retry loop (re-prompt on schema failure, max 2 retries) before falling back to asking the rep to clarify.

---

## 7. Data Model (simplified)

```sql
CREATE TABLE hcp (
  id UUID PRIMARY KEY,
  name VARCHAR(255),
  specialty VARCHAR(255),
  institution VARCHAR(255)
);

CREATE TABLE interaction (
  id UUID PRIMARY KEY,
  hcp_id UUID REFERENCES hcp(id),
  rep_id UUID,
  interaction_type VARCHAR(50),
  occurred_at TIMESTAMP,
  attendees TEXT[],
  topics_discussed TEXT,
  sentiment VARCHAR(20),
  outcomes TEXT,
  status VARCHAR(20), -- draft | submitted | pending_review
  created_via VARCHAR(10), -- form | chat
  created_at TIMESTAMP DEFAULT now()
);

CREATE TABLE interaction_field_audit (
  id UUID PRIMARY KEY,
  interaction_id UUID REFERENCES interaction(id),
  field_name VARCHAR(100),
  old_value TEXT,
  new_value TEXT,
  source VARCHAR(10), -- ai | manual
  confidence FLOAT,
  changed_at TIMESTAMP DEFAULT now()
);

CREATE TABLE materials_shared (
  interaction_id UUID REFERENCES interaction(id),
  material_id UUID,
  material_name VARCHAR(255)
);

CREATE TABLE samples_distributed (
  interaction_id UUID REFERENCES interaction(id),
  sample_id UUID,
  quantity INT,
  lot_number VARCHAR(100)
);
```

---

## 8. End-to-End Flow (matches the screenshots)

1. Rep opens Log HCP Interaction screen; form is empty, chat shows the greeting prompt.
2. Rep types: *"Today I met with Dr. Smith and discussed product X efficacy. The sentiment was positive, and I shared the brochures."*
3. Frontend POSTs message + current (empty) draft to `/api/agent/chat`.
4. LangGraph: `IntentClassifier` → `log_new` → `EntityExtractor` (gemma2-9b-it) extracts `{hcp_name: "Dr. Smith", topics: "Product X efficacy", sentiment: "Positive", materials: ["Brochures"]}` → HCP name resolved against directory → `log_interaction` tool persists draft → `compliance_check` passes clean.
5. Response patch is applied to Redux; the form's Topics Discussed, Sentiment, and Materials Shared fields populate automatically (visible in screenshot 2), each tagged `source: "ai"`.
6. Chat shows the green confirmation card and offers to suggest a follow-up action.
7. If the rep clicks "yes," `next_best_action` (llama-3.3-70b) runs using `hcp_360_lookup` context and returns a ranked suggestion, e.g., "Schedule a follow-up in 2 weeks to share updated clinical trial data — Dr. Smith's last 3 interactions trended positive on efficacy discussions."
8. Rep reviews the AI-filled fields, edits anything needed directly in the form (or via chat: "actually make it neutral"), and submits — status flips from `draft` to `submitted`, with the full audit trail preserved.

---

## 9. Compliance & Governance Notes
- No patient-identifiable data is ever a field in this schema — only HCP + product-discussion content, consistent with pharma commercial compliance norms.
- Voice note summarization is explicitly gated behind a consent checkbox in the UI, and the backend refuses to invoke `voice_note_transcriber` without `consent=true` in the request payload.
- All AI-populated fields are visually distinguishable and remain editable pre-submission — the agent assists, the rep remains accountable for what's submitted.
- Every field mutation (AI or manual) is captured in `interaction_field_audit` for MLR/compliance review and inspection readiness.
