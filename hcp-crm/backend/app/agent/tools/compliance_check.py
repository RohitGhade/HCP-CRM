"""
Tool 4 — compliance_check

Guardrail tool. Fast deterministic keyword/regex pass first; ambiguous
cases escalate to the fast Groq model for a yes/no classification. If
flagged, the interaction is routed to `pending_review` instead of being
silently blocked or silently allowed through.
"""
import re
from typing import Any, Dict, Optional

from app.agent.llm import call_json
from app.config import settings

# Maintained list of terms that should never pass straight through —
# in production this would be a versioned, legally-reviewed list.
PROHIBITED_PATTERNS = [
    r"\bcures?\b",
    r"\bguarantee(s|d)?\b",
    r"\boff[- ]label\b",
    r"\bbetter than\s+\w+\b",  # unapproved comparative claims
    r"\bno side effects\b",
]

CLASSIFY_SYSTEM_PROMPT = """You are a pharmaceutical compliance (MLR) reviewer. Given a short \
excerpt from a rep's interaction notes, decide if it contains an off-label claim, an unapproved \
comparative/superiority claim, or any prohibited promissory language (e.g. "cures", "guaranteed"). \
Return JSON: {"flagged": true|false, "reason": string|null, "excerpt": string|null}
"""


def run(text: str) -> Dict[str, Any]:
    if not text:
        return {"flagged": False, "reason": None}

    for pattern in PROHIBITED_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return {"flagged": True, "reason": f"Matched prohibited term: '{match.group(0)}'"}

    # Ambiguous / no obvious keyword hit — escalate to LLM classification
    # only for reasonably substantial text, to save calls on short notes.
    if len(text.split()) < 6:
        return {"flagged": False, "reason": None}

    result = call_json(
        system_prompt=CLASSIFY_SYSTEM_PROMPT,
        user_prompt=text,
        model=settings.groq_fast_model,
        temperature=0.0,
    )
    if result.get("flagged"):
        return {"flagged": True, "reason": result.get("reason") or "Flagged by compliance classifier"}
    return {"flagged": False, "reason": None}
