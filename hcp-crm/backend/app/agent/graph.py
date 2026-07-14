"""
LangGraph agent for the HCP Log Interaction module.

Graph shape:

    START -> classify_intent
        "log_new"       -> log_interaction -> compliance_check -> compose_response -> END
        "edit_existing" -> edit_interaction -> compliance_check -> compose_response -> END
        "query_history" -> hcp_lookup -> compose_response -> END
        "request_nba"   -> hcp_lookup -> next_best_action -> compose_response -> END

Each node reads/writes the shared AgentState dict so the whole
conversation turn threads through one typed object.
"""
from typing import Any, Dict

from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session

from app.agent.state import AgentState
from app.agent.llm import call_json
from app.config import settings
from app.agent.tools import (
    log_interaction,
    edit_interaction,
    next_best_action,
    compliance_check,
    hcp_360_lookup,
)

INTENT_SYSTEM_PROMPT = """Classify the rep's message into exactly one intent for an HCP CRM \
assistant. Return JSON: {"intent": "log_new" | "edit_existing" | "query_history" | "request_nba"}

- "log_new": describing a new HCP interaction that hasn't been logged yet (draft is empty/mostly empty)
- "edit_existing": correcting/adding to a draft that already has content
- "query_history": asking about past interactions ("what did I discuss with Dr. X last time")
- "request_nba": asking what to do next / for a follow-up suggestion
"""


def classify_intent_node(state: AgentState) -> AgentState:
    draft = state.get("draft") or {}
    has_content = bool(draft.get("hcp_name") or draft.get("topics_discussed"))
    result = call_json(
        system_prompt=INTENT_SYSTEM_PROMPT,
        user_prompt=f"Message: {state['message']}\nDraft has existing content: {has_content}",
        model=settings.groq_fast_model,
        temperature=0.0,
    )
    state["intent"] = result.get("intent", "log_new")
    return state


def make_log_interaction_node(db: Session):
    def _node(state: AgentState) -> AgentState:
        result = log_interaction.run(state["message"], state.get("draft") or {}, db)
        state["patch"] = result["patch"]
        state["hcp_match_candidates"] = result["hcp_match_candidates"]
        state["extracted_fields"] = result["extracted_fields"]
        return state

    return _node


def edit_interaction_node(state: AgentState) -> AgentState:
    result = edit_interaction.run(state["message"], state.get("draft") or {})
    state["patch"] = result["patch"]
    return state


def make_hcp_lookup_node(db: Session):
    def _node(state: AgentState) -> AgentState:
        draft = state.get("draft") or {}
        result = hcp_360_lookup.run(
            db, hcp_id=draft.get("hcp_id"), hcp_name=draft.get("hcp_name")
        )
        state["history"] = result["history"]
        state["hcp_match_candidates"] = state.get("hcp_match_candidates", [])
        state.setdefault("extracted_fields", {})["hcp_360"] = result
        return state

    return _node


def next_best_action_node(state: AgentState) -> AgentState:
    draft = {**(state.get("draft") or {}), **(state.get("patch") or {})}
    hcp_history = state.get("extracted_fields", {}).get("hcp_360", {})
    result = next_best_action.run(draft, hcp_history)
    state["suggestions"] = result["suggestions"]
    return state


def compliance_check_node(state: AgentState) -> AgentState:
    draft = {**(state.get("draft") or {}), **(state.get("patch") or {})}
    text = draft.get("topics_discussed", "") + " " + draft.get("outcomes", "")
    result = compliance_check.run(text)
    if result["flagged"]:
        state["compliance_flag"] = result["reason"]
        state.setdefault("patch", {})["status"] = "pending_review"
    return state


def compose_response_node(state: AgentState) -> AgentState:
    intent = state.get("intent")
    if state.get("compliance_flag"):
        state["assistant_message"] = (
            "⚠️ I logged the details, but flagged this for compliance review: "
            f"{state['compliance_flag']}. A reviewer will need to clear it before it's fully submitted."
        )
    elif intent in ("log_new", "edit_existing"):
        patch = state.get("patch", {})
        filled = ", ".join(k for k in patch.keys() if k != "field_sources")
        state["assistant_message"] = (
            f"✅ Interaction logged successfully! The details ({filled}) have been automatically "
            "populated based on your summary. Would you like me to suggest a specific follow-up "
            "action, such as scheduling a meeting?"
        )
    elif intent == "query_history":
        history = state.get("history", [])
        if not history:
            state["assistant_message"] = "I couldn't find any past interactions for that HCP."
        else:
            last = history[0]
            state["assistant_message"] = (
                f"Your last interaction was on {last['date']}: {last['topics']} "
                f"(sentiment: {last['sentiment']})."
            )
    elif intent == "request_nba":
        suggestions = state.get("suggestions", [])
        if suggestions:
            lines = [f"- {s['action']} — {s['rationale']}" for s in suggestions]
            state["assistant_message"] = "Here's what I'd suggest next:\n" + "\n".join(lines)
        else:
            state["assistant_message"] = "I don't have enough history yet to suggest a follow-up."
    else:
        state["assistant_message"] = "Got it."
    return state


def route_intent(state: AgentState) -> str:
    return state.get("intent", "log_new")


def build_graph(db: Session):
    graph = StateGraph(AgentState)

    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("log_interaction", make_log_interaction_node(db))
    graph.add_node("edit_interaction", edit_interaction_node)
    graph.add_node("hcp_lookup", make_hcp_lookup_node(db))
    graph.add_node("next_best_action", next_best_action_node)
    graph.add_node("compliance_check", compliance_check_node)
    graph.add_node("compose_response", compose_response_node)

    graph.set_entry_point("classify_intent")

    graph.add_conditional_edges(
        "classify_intent",
        route_intent,
        {
            "log_new": "log_interaction",
            "edit_existing": "edit_interaction",
            "query_history": "hcp_lookup",
            "request_nba": "hcp_lookup",
        },
    )

    graph.add_edge("log_interaction", "compliance_check")
    graph.add_edge("edit_interaction", "compliance_check")
    graph.add_edge("compliance_check", "compose_response")

    # hcp_lookup fans out depending on whether this was a pure history
    # query or a next-best-action request
    def route_after_lookup(state: AgentState) -> str:
        return "request_nba" if state.get("intent") == "request_nba" else "done"

    graph.add_conditional_edges(
        "hcp_lookup",
        route_after_lookup,
        {"request_nba": "next_best_action", "done": "compose_response"},
    )
    graph.add_edge("next_best_action", "compose_response")

    graph.add_edge("compose_response", END)

    return graph.compile()


def run_agent_turn(db: Session, message: str, draft: Dict[str, Any], consent_voice_note: bool = False) -> AgentState:
    app_graph = build_graph(db)
    initial_state: AgentState = {
        "message": message,
        "draft": draft,
        "consent_voice_note": consent_voice_note,
    }
    final_state = app_graph.invoke(initial_state)
    return final_state
