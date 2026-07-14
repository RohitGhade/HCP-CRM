# AI-First CRM — HCP Module (Log Interaction Screen)

Full-stack implementation: React + Redux frontend, FastAPI backend, a LangGraph
agent with 6 tools, Groq (`gemma2-9b-it` + `llama-3.3-70b-versatile`) for
inference, and Postgres/MySQL (via SQLAlchemy, sqlite works for local dev
with zero setup) for storage.

See `AI-First-CRM-HCP-Module-Design.md` (in the parent conversation) for the
full architecture write-up. This repo is the working implementation of that
design.

## Project layout

```
hcp-crm/
  backend/
    app/
      agent/
        graph.py           # LangGraph StateGraph wiring all tool nodes
        llm.py              # Groq client wrapper (fast + reasoning models)
        state.py            # shared AgentState TypedDict
        tools/
          log_interaction.py
          edit_interaction.py
          next_best_action.py
          compliance_check.py
          hcp_360_lookup.py
          voice_note_transcriber.py
      routers/
        agent.py             # POST /api/agent/chat
        interactions.py      # CRUD for logged interactions
        hcp.py                # HCP search + 360 history
        materials.py
      models.py               # SQLAlchemy ORM
      schemas.py               # Pydantic request/response models
      main.py                   # FastAPI app entrypoint
    requirements.txt
    .env.example
  frontend/
    src/
      components/               # LogInteractionScreen, InteractionForm, AIAssistantPanel, ...
      store/                     # Redux Toolkit slices (interaction, chat)
      api/client.js               # axios client -> backend
      styles/index.css             # Inter font, layout matching the mock
    package.json
    vite.config.js
  database/
    schema.sql
    seed.sql
```

## Running it

### 1. Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: paste a Groq API key from https://console.groq.com
uvicorn app.main:app --reload --port 8000
```

By default `DATABASE_URL` in `.env.example` points at Postgres. For a
zero-setup local run, switch it to the sqlite line already commented in
`.env.example` — tables are auto-created on startup via
`Base.metadata.create_all`.

To use real Postgres/MySQL instead, run `database/schema.sql` and
`database/seed.sql` against your instance first, then point `DATABASE_URL`
at it.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api/*` to `http://localhost:8000` (see `vite.config.js`), so
the two dev servers talk to each other out of the box. Open
`http://localhost:5173`.

## Notes / what's stubbed

- `voice_note_transcriber` is scaffolded but not wired to a live speech
  endpoint — Groq also hosts Whisper models; swap in
  `client.audio.transcriptions.create(...)` there when needed.
- The compliance keyword list in `compliance_check.py` is illustrative —
  swap in your organization's legally-reviewed prohibited-claims list.
- `rep_id` on `Interaction` is a placeholder column; wire it to your auth
  layer's current-user id once SSO/OAuth is added.
- The frontend's HCP search/materials search buttons are UI stubs — the
  `/api/hcp/search` and `/api/materials` endpoints exist and are ready to
  be wired to a debounced autocomplete component.
