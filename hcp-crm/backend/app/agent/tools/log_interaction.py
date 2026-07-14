"""
Tool 1 — log_interaction

Converts free-text rep input into a structured InteractionDraft patch
using the fast Groq model (gemma2-9b-it), resolves the HCP name against
the directory, and tags every AI-derived field with a source + confidence
so the frontend can visually flag it for review.
"""
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.agent.llm import call_json
from app.config import settings
from app.models import HCP

EXTRACTION_SYSTEM_PROMPT = """You are a clinical-field-sales data extraction assistant for a \
pharmaceutical CRM. Extract structured fields from a rep's free-text description of an HCP \
interaction. Never invent facts not present or reasonably implied by tone. Only output valid JSON.

Return a JSON object with these keys (omit a key if not mentioned):
- hcp_name: string
- interaction_type: one of "Meeting", "Call", "Email", "Conference"
- topics_discussed: string
- materials_shared: array of strings
- samples_distributed: array of {"name": string, "quantity": number}
- sentiment: one of "Positive", "Neutral", "Negative" (infer from tone if not explicit)
- sentiment_confidence: number 0-1 (1.0 if explicitly stated, lower if inferred)
- outcomes: string
- attendees: array of strings (besides the HCP themself)
"""


def resolve_hcp(db: Session, name: str) -> Dict[str, Any]:
    if not name:
        return {"hcp_id": None, "candidates": []}
    matches = db.query(HCP).filter(HCP.name.ilike(f"%{name}%")).all()
    if len(matches) == 1:
        return {"hcp_id": matches[0].id, "candidates": []}
    if len(matches) > 1:
        return {
            "hcp_id": None,
            "candidates": [{"id": m.id, "name": m.name, "institution": m.institution} for m in matches],
        }
    return {"hcp_id": None, "candidates": []}


def run(message: str, current_draft: Dict[str, Any], db: Session) -> Dict[str, Any]:
    extracted = call_json(
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
        user_prompt=message,
        model=settings.groq_fast_model,
    )

    patch: Dict[str, Any] = {}
    field_sources: Dict[str, str] = dict(current_draft.get("field_sources", {}))

    hcp_info = {"hcp_id": None, "candidates": []}
    if extracted.get("hcp_name"):
        patch["hcp_name"] = extracted["hcp_name"]
        field_sources["hcp_name"] = "ai"
        hcp_info = resolve_hcp(db, extracted["hcp_name"])
        if hcp_info["hcp_id"]:
            patch["hcp_id"] = hcp_info["hcp_id"]

    for key in ["interaction_type", "topics_discussed", "outcomes"]:
        if extracted.get(key):
            patch[key] = extracted[key]
            field_sources[key] = "ai"

    if extracted.get("materials_shared"):
        patch["materials_shared"] = extracted["materials_shared"]
        field_sources["materials_shared"] = "ai"

    if extracted.get("samples_distributed"):
        patch["samples_distributed"] = extracted["samples_distributed"]
        field_sources["samples_distributed"] = "ai"

    if extracted.get("attendees"):
        patch["attendees"] = extracted["attendees"]
        field_sources["attendees"] = "ai"

    if extracted.get("sentiment"):
        patch["sentiment"] = extracted["sentiment"]
        field_sources["sentiment"] = "ai"
        field_sources["sentiment_confidence"] = str(extracted.get("sentiment_confidence", 0.5))

    patch["field_sources"] = field_sources

    return {
        "patch": patch,
        "hcp_match_candidates": hcp_info["candidates"],
        "extracted_fields": extracted,
    }
