"""
Tool 2 — edit_interaction

Applies a targeted correction to the current draft (or a previously
submitted interaction) without re-extracting the whole message. Uses a
diff-style prompt: given the current draft JSON + the rep's instruction,
output ONLY the fields that change.
"""
import json
from typing import Any, Dict

from app.agent.llm import call_json
from app.config import settings

DIFF_SYSTEM_PROMPT = """You are editing a structured HCP interaction record for a pharma CRM. \
You will be given the CURRENT draft as JSON and a rep's correction instruction in plain English. \
Output ONLY a JSON object containing the fields that should CHANGE (a diff/patch), using the same \
field names as the current draft. Do not repeat unchanged fields. Do not invent new facts.

Valid field names: hcp_name, interaction_type, topics_discussed, materials_shared, \
samples_distributed, sentiment, outcomes, attendees, follow_up_actions.
"""


def run(message: str, current_draft: Dict[str, Any]) -> Dict[str, Any]:
    user_prompt = (
        f"CURRENT DRAFT:\n{json.dumps(current_draft, default=str)}\n\n"
        f"REP INSTRUCTION:\n{message}"
    )
    diff = call_json(
        system_prompt=DIFF_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=settings.groq_fast_model,
    )

    field_sources = dict(current_draft.get("field_sources", {}))
    for key in diff.keys():
        field_sources[key] = "ai"
    diff["field_sources"] = field_sources

    return {"patch": diff}
