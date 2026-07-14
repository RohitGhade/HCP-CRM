"""
Tool 3 — next_best_action (Suggest Follow-up)

Uses the stronger reasoning model (llama-3.3-70b-versatile) since this
requires synthesizing HCP history + the current visit outcome into a
ranked set of recommended next steps, not just extraction.
"""
import json
from typing import Any, Dict

from app.agent.llm import call_json
from app.config import settings

NBA_SYSTEM_PROMPT = """You are a pharmaceutical sales strategy assistant helping a field rep \
decide what to do next after an HCP interaction. Given the current interaction and the HCP's \
recent history, propose 1-3 ranked follow-up actions.

Return JSON: {"suggestions": [{"action": string, "rationale": string, "priority": "high"|"medium"|"low"}]}
Keep each action concrete and actionable (e.g. "Schedule a follow-up meeting in 2 weeks to share \
updated Phase III data"). Rationale should reference the actual history/sentiment given.
"""


def run(current_draft: Dict[str, Any], hcp_history: Dict[str, Any]) -> Dict[str, Any]:
    user_prompt = (
        f"CURRENT INTERACTION:\n{json.dumps(current_draft, default=str)}\n\n"
        f"HCP HISTORY:\n{json.dumps(hcp_history, default=str)}"
    )
    result = call_json(
        system_prompt=NBA_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=settings.groq_reasoning_model,
        temperature=0.5,
    )
    return {"suggestions": result.get("suggestions", [])}
