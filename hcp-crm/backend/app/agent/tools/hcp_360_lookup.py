"""
Tool 5 — hcp_360_lookup

Pure-SQL tool (no LLM needed) that retrieves an HCP's interaction
history, sentiment trend, and previously shared materials. Powers the
"query_history" chat intent and grounds Tool 3 (next_best_action).
"""
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import HCP, Interaction


def run(db: Session, hcp_id: Optional[str] = None, hcp_name: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
    hcp = None
    if hcp_id:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    elif hcp_name:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()

    if not hcp:
        return {"hcp": None, "history": [], "sentiment_trend": [], "materials_previously_shared": []}

    interactions: List[Interaction] = (
        db.query(Interaction)
        .filter(Interaction.hcp_id == hcp.id)
        .order_by(Interaction.occurred_at.desc())
        .limit(limit)
        .all()
    )

    history = [
        {
            "id": i.id,
            "date": i.occurred_at.isoformat() if i.occurred_at else None,
            "type": i.interaction_type,
            "topics": i.topics_discussed,
            "sentiment": i.sentiment,
            "outcomes": i.outcomes,
        }
        for i in interactions
    ]

    materials = sorted({m for i in interactions for m in (i.materials_shared or [])})

    return {
        "hcp": {"id": hcp.id, "name": hcp.name, "specialty": hcp.specialty, "institution": hcp.institution},
        "history": history,
        "sentiment_trend": [h["sentiment"] for h in reversed(history)],
        "materials_previously_shared": materials,
    }
